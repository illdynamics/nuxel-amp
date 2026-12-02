#!/bin/bash
# Disposable native CI machine only; installation uses /Applications.
set -euo pipefail
cd "$(dirname "$0")/../.."
version=$(python -c 'from nuxelamp import __version__;print(__version__)')
arch=$(python -c 'import platform;print(platform.machine())')
out="$PWD/artifacts"
stage=$(mktemp -d)
app='/Applications/Nuxel Amp.app'
test ! -e "$app"
cleanup(){ hdiutil detach "$stage/mount" >/dev/null 2>&1 || true; sudo rm -rf "$app"; rm -rf "$stage"; }
trap cleanup EXIT
mkdir "$stage/mount"
probe(){
  local report="$out/$1-smoke.txt"
  rm -f "$report"
  codesign --verify --deep --strict "$app"
  python - "$app/Contents/MacOS/Nuxel Amp" "$report" <<'PY'
import os,subprocess,sys
from pathlib import Path
env={k:v for k,v in os.environ.items() if not k.startswith(('CONDA','DYLD_','GST_','PYTHON','GI_','GTK_','GIO_','GSETTINGS_','XDG_'))}
env['PATH']='/usr/bin:/bin:/usr/sbin:/sbin'
subprocess.run([sys.argv[1],'--self-test',sys.argv[2]],env=env,check=True,timeout=90)
assert Path(sys.argv[2]).read_text().startswith('PASS:')
PY
}
hdiutil verify "$out/nuxel-amp-$version-macos-$arch.dmg"
hdiutil attach -nobrowse -readonly -mountpoint "$stage/mount" "$out/nuxel-amp-$version-macos-$arch.dmg"
ditto "$stage/mount/Nuxel Amp.app" "$app"
probe "macos-$arch-dmg-installed"
hdiutil detach "$stage/mount"
sudo rm -rf "$app"
sudo installer -pkg "$out/nuxel-amp-$version-macos-$arch.pkg" -target /
probe "macos-$arch-pkg-installed"
