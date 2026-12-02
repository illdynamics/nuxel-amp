#!/bin/bash
# Run inside the target architecture's activated conda env on macOS.
set -euo pipefail
cd "$(dirname "$0")/../.."
version=$(python -c 'from nuxelamp import __version__; print(__version__)')
arch=$(python -c 'import platform; print(platform.machine())')
case "$arch" in arm64|x86_64) ;; *) echo "Unsupported architecture: $arch"; exit 1;; esac
mkdir -p native
clang++ -std=c++17 -fobjc-arc -dynamiclib -O2 packaging/desktop/native/macos.mm -framework Foundation -framework MediaPlayer -framework IOKit -o native/libamp-media.dylib
python -m unittest discover -s tests -v
python -m PyInstaller --noconfirm --clean packaging/desktop/nuxel-amp.spec
app="$PWD/dist/Nuxel Amp.app"
mkdir -p artifacts
out="$PWD/artifacts"
report="$out/macos-$arch-smoke.txt"
rm -f "$report"
# GUI runtime needs a logged-in WindowServer session. Fail if the probe fails.
python - "$app/Contents/MacOS/Nuxel Amp" "$report" <<'PY'
import subprocess,sys
from pathlib import Path
subprocess.run([sys.argv[1], '--self-test',sys.argv[2]],check=True,timeout=90)
assert Path(sys.argv[2]).read_text().startswith('PASS:')
PY
# PyInstaller ad-hoc signing is not Developer ID distribution signing.
codesign --verify --deep --strict "$app"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/dmg" "$stage/pkg"
ditto "$app" "$stage/dmg/Nuxel Amp.app"
ln -s /Applications "$stage/dmg/Applications"
ditto "$app" "$stage/pkg/Nuxel Amp.app"
hdiutil create -ov -format UDZO -volname 'Nuxel Amp' -srcfolder "$stage/dmg" "$out/nuxel-amp-$version-macos-$arch.dmg"
pkgbuild --root "$stage/pkg" --install-location /Applications --identifier org.nuxel.Amp --version "$version" "$out/nuxel-amp-$version-macos-$arch.pkg"
(cd "$out"; shasum -a 256 "nuxel-amp-$version-macos-$arch.dmg" "nuxel-amp-$version-macos-$arch.pkg" > "SHA256SUMS-macos-$arch.txt")
