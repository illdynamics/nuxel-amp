#!/usr/bin/env bash
# Called only by the validated main release job. Recover interrupted draft
# uploads; never move a different commit's tag or overwrite public assets.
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
  gh release create "$tag" --verify-tag --draft --prerelease --title "Nuxel Amp $tag" --notes-file "$stage/RELEASE-NOTES.md"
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
  gh release edit "$tag" --draft=false --prerelease
fi
gh release view "$tag" --json tagName,isDraft,isPrerelease,assets,url
