#!/usr/bin/env bash
# Called only by the validated main release job. Recover interrupted draft
# uploads and publish the validated tag as the Latest (non-prerelease)
# release; never move a different commit's tag or overwrite public assets.
set -euo pipefail
tag="$1"; stage="$2"; sha="$3"
test "$GITHUB_REF" = refs/heads/main
test "$(git rev-parse HEAD)" = "$sha"
test "$(git ls-remote origin refs/heads/main | cut -f1)" = "$sha" || {
  echo "main advanced; not publishing a stale candidate" >&2; exit 1;
}
existing=$(git ls-remote --tags origin "refs/tags/$tag")
if [ -n "$existing" ]; then
  git fetch --no-tags origin "refs/tags/$tag:refs/tags/$tag"
  if [ "$(git rev-parse "$tag^{commit}")" != "$sha" ]; then
    echo "Tag $tag points to a different commit; explicit owner removal required." >&2
    exit 1
  fi
else
  gh api "repos/$GITHUB_REPOSITORY/git/refs" -f ref="refs/tags/$tag" -f sha="$sha"
fi
# Creating a draft first ensures a partly uploaded release is never published.
if ! gh release view "$tag" --json isDraft,assets,tagName > "$RUNNER_TEMP/amp-release.json"; then
  gh release create "$tag" --verify-tag --draft --latest --title "Nuxel Amp $tag" --notes-file "$stage/RELEASE-NOTES.md"
  gh release view "$tag" --json isDraft,assets,tagName > "$RUNNER_TEMP/amp-release.json"
fi
if [ "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["isDraft"])' "$RUNNER_TEMP/amp-release.json")" = True ]; then
  # Only an unpublished draft on this exact commit can be resumed/replaced.
  gh release upload "$tag" "$stage"/* --clobber
fi
gh release view "$tag" --json tagName,isDraft,assets > "$RUNNER_TEMP/amp-release.json"
python3 - "$stage" "$RUNNER_TEMP/amp-release.json" "$tag" <<'PY'
import json,sys
from pathlib import Path
stage=Path(sys.argv[1])
expected={p.name:p.stat().st_size for p in stage.iterdir() if p.is_file()}
release=json.loads(Path(sys.argv[2]).read_text())
assert release['tagName']==sys.argv[3]
assets=release['assets']
actual={a['name']:a['size'] for a in assets}
if len(actual)!=len(assets) or actual!=expected:
    raise SystemExit(f'Release asset manifest mismatch: expected {expected}, found {actual}')
print(f'Verified {len(actual)} uploaded release assets')
PY
if [ "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["isDraft"])' "$RUNNER_TEMP/amp-release.json")" = True ]; then
  gh release edit "$tag" --draft=false --prerelease=false --latest
else
  # Promote an already-published prerelease to the Latest release without
  # touching its assets or tag.
  gh release edit "$tag" --prerelease=false --latest
fi
gh release view "$tag" --json tagName,isDraft,isPrerelease,assets,url > "$RUNNER_TEMP/amp-release.json"
python3 - "$RUNNER_TEMP/amp-release.json" <<'PY'
import json,sys
release=json.load(open(sys.argv[1]))
if release["isDraft"] or release["isPrerelease"]:
    raise SystemExit("Release must be published as a non-prerelease Latest release")
print(f"Verified {release['tagName']} is non-draft and non-prerelease")
PY
latest=$(gh api "repos/$GITHUB_REPOSITORY/releases/latest" --jq .tag_name)
if [ "$latest" != "$tag" ]; then
  echo "Release $tag is not Latest; GitHub reports $latest" >&2
  exit 1
fi
echo "Verified $tag is the Latest release"
cat "$RUNNER_TEMP/amp-release.json"
