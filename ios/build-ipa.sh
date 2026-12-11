#!/usr/bin/env bash
# Build and package the Nuxel Amp iOS app as a real unsigned device IPA.
#
# The GTK4/GStreamer desktop player cannot run on iOS, so this target is the
# native SwiftUI/AVFoundation shell under ios/. This script builds it for a
# generic iOS device (arm64) without code signing and packages the standard
# Payload/<App>.app layout into an installable .ipa container.
#
# An unsigned IPA is a genuine device artifact, but a stock iPhone will only
# install it through a signing/sideloading toolchain; an Apple Developer
# signing identity is required for normal distribution. To sign, remove the
# CODE_SIGNING_* overrides below and provide the usual Xcode signing inputs.
set -euo pipefail

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
root=$(cd "$here/.." && pwd)
cd "$root"

version=$(python3 -c 'from nuxelamp import __version__; print(__version__)')

for tool in xcodegen xcodebuild; do
  command -v "$tool" >/dev/null 2>&1 || { echo "$tool is required" >&2; exit 1; }
done

xcodegen generate --spec ios/project.yml --project ios

xcodebuild -project ios/NuxelAmp.xcodeproj \
  -scheme NuxelAmp \
  -configuration Release \
  -destination 'generic/platform=iOS' \
  -derivedDataPath ios/build \
  CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY="" \
  build

app=$(find ios/build/Build/Products -type d -name 'Nuxel Amp.app' | head -1)
test -n "$app" || { echo 'Built iOS .app bundle not found' >&2; exit 1; }

plist="$app/Info.plist"
test -f "$plist" || { echo 'iOS Info.plist missing' >&2; exit 1; }
actual_version=$(plutil -extract CFBundleShortVersionString raw -o - "$plist")
test "$actual_version" = "$version" || {
  echo "iOS Info.plist version mismatch: expected $version, got $actual_version" >&2
  exit 1
}

exe=""
while IFS= read -r -d '' candidate; do
  if file "$candidate" | grep -q 'Mach-O'; then
    exe="$candidate"
    break
  fi
done < <(find "$app" -maxdepth 1 -type f -print0)
test -n "$exe" || { echo 'iOS Mach-O executable not found in .app bundle' >&2; exit 1; }
lipo -info "$exe" | grep -q 'arm64' || {
  echo "iOS executable is not arm64: $exe" >&2
  exit 1
}

mkdir -p artifacts
payload=$(mktemp -d)
trap 'rm -rf "$payload"' EXIT
mkdir -p "$payload/Payload"
cp -R "$app" "$payload/Payload/"

out="$root/artifacts/nuxel-amp-v$version-ios.ipa"
rm -f "$out"
(cd "$payload" && ditto -c -k --keepParent Payload "$out")

python3 - "$root" "$version" <<'PY'
import hashlib
import json
import sys
import zipfile
from pathlib import Path

root = Path(sys.argv[1])
version = sys.argv[2]
ipa = root / 'artifacts' / f'nuxel-amp-v{version}-ios.ipa'
assert ipa.is_file() and ipa.stat().st_size > 1024, ipa

macho_magic = {
    b'\xcf\xfa\xed\xfe',  # 64-bit little-endian
    b'\xfe\xed\xfa\xcf',  # 64-bit big-endian
    b'\xce\xfa\xed\xfe',  # 32-bit little-endian
    b'\xfe\xed\xfa\xce',  # 32-bit big-endian
}

with zipfile.ZipFile(ipa) as z:
    names = z.namelist()
    plists = [n for n in names if n.startswith('Payload/') and n.endswith('.app/Info.plist')]
    assert len(plists) == 1, names
    app_dir = plists[0][: plists[0].rindex('/Info.plist')]
    assert app_dir == 'Payload/Nuxel Amp.app', app_dir
    assert version.encode('utf-8') in z.read(plists[0]), 'CFBundleShortVersionString missing'
    executables = []
    for name in names:
        if name.startswith(app_dir + '/') and name.count('/') == 2 and not name.endswith('/'):
            data = z.read(name)
            if data[:4] in macho_magic:
                executables.append(name)
    assert len(executables) == 1, executables

sha = hashlib.sha256(ipa.read_bytes()).hexdigest()
report = {
    'Version': version,
    'Platform': 'ios',
    'PackageName': 'org.nuxel.Amp',
    'Signed': False,
    'Signing': 'unsigned-device-build',
    'Format': 'unsigned-device-ipa',
    'Hashes': {'ipa': sha},
}
(root / 'artifacts' / 'ios-release-trust.json').write_text(
    json.dumps(report, indent=2) + '\n', encoding='utf-8'
)
(root / 'artifacts' / 'SHA256SUMS-ios.txt').write_text(
    f'{sha}  {ipa.name}\n', encoding='utf-8'
)
print(f'Built and verified {ipa.name} ({version}, arm64 device IPA)')
PY
