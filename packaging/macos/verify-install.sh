#!/bin/bash
# Install probe. On no-sudo hosts set AMP_SKIP_SYSTEM_INSTALL=1: the DMG is
# mounted, the app copied to a throw-away dir and the PKG is expanded and
# probed, so both payloads are still verified without touching /Applications.
set -euo pipefail
cd "$(dirname "$0")/../.."
. packaging/macos/env.sh
version=$(python -c 'from nuxelamp import __version__;print(__version__)')
arch=$(python -c 'import platform;print(platform.machine())')
out="$PWD/artifacts"
stage=$(mktemp -d)
app='/Applications/Nuxel Amp.app'
cleanup(){ [ -d "$stage/mount" ] && hdiutil detach "$stage/mount" >/dev/null 2>&1 || true
  if [ "${AMP_SKIP_SYSTEM_INSTALL:-0}" != 1 ]; then sudo rm -rf "$app"; fi
  rm -rf "$stage"; }
trap cleanup EXIT
mkdir "$stage/mount"
probe(){
  local name="$1" target="$2" report="$out/$1-smoke.txt"
  rm -f "$report"
  codesign --verify --deep --strict "$target"
  python - "$target/Contents/MacOS/Nuxel Amp" "$report" <<'PY' || { echo "--- $report ---"; cat "$report" 2>/dev/null || true; exit 1; }
import os,subprocess,sys
from pathlib import Path
env={k:v for k,v in os.environ.items() if not k.startswith(('CONDA','DYLD_','GST_','PYTHON','GI_','GTK_','GIO_','GSETTINGS_','XDG_'))}
env['PATH']='/usr/bin:/bin:/usr/sbin:/sbin'
subprocess.run([sys.argv[1],'--self-test',sys.argv[2]],env=env,check=True,timeout=180)
assert Path(sys.argv[2]).read_text().startswith('PASS:')
PY
  python - "$target/Contents/MacOS/Nuxel Amp" "$out/$name-codecs.txt" <<'PY' || { echo "--- $out/$name-codecs.txt ---"; cat "$out/$name-codecs.txt" 2>/dev/null || true; exit 1; }
import os,subprocess,sys
# The app itself is proven self-contained by the stripped --self-test above.
# The fixture encoders (flac/gst-launch) are packager tools, not shipped to end
# users, so allow them to find the conda libraries used to build them.
env={k:v for k,v in os.environ.items() if not k.startswith(('GST_','PYTHON','GI_','GTK_','GIO_','GSETTINGS_','XDG_'))}
env['PATH']='/usr/bin:/bin:/usr/sbin:/sbin'
prefix=os.environ.get('CONDA_PREFIX')
if prefix:
    lib=os.path.join(prefix,'lib')
    env['DYLD_LIBRARY_PATH']=lib + (':' + env['DYLD_LIBRARY_PATH'] if env.get('DYLD_LIBRARY_PATH') else '')
    env['DYLD_FALLBACK_LIBRARY_PATH']=lib
subprocess.run([sys.argv[1],'--codec-test','wav,flac,ogg,mp3',sys.argv[2]],env=env,check=True,timeout=600)
PY
}
hdiutil verify "$out/nuxel-amp-$version-macos-$arch.dmg"
hdiutil attach -nobrowse -readonly -mountpoint "$stage/mount" "$out/nuxel-amp-$version-macos-$arch.dmg"
if [ "${AMP_SKIP_SYSTEM_INSTALL:-0}" = 1 ]; then
  mkdir -p "$stage/dmg"; ditto "$stage/mount/Nuxel Amp.app" "$stage/dmg/Nuxel Amp.app"
  probe "macos-$arch-dmg" "$stage/dmg/Nuxel Amp.app"
  hdiutil detach "$stage/mount"
  pkgutil --expand-full "$out/nuxel-amp-$version-macos-$arch.pkg" "$stage/pkg"
  pkg_app=$(find "$stage/pkg" -type d -name 'Nuxel Amp.app' | head -1)
  [ -n "$pkg_app" ] || { echo "PKG payload app not found under $stage/pkg"; find "$stage/pkg" -maxdepth 4 -print; exit 1; }
  probe "macos-$arch-pkg" "$pkg_app"
else
  test ! -e "$app"
  ditto "$stage/mount/Nuxel Amp.app" "$app"
  probe "macos-$arch-dmg-installed" "$app"
  hdiutil detach "$stage/mount"
  sudo rm -rf "$app"
  sudo installer -pkg "$out/nuxel-amp-$version-macos-$arch.pkg" -target /
  probe "macos-$arch-pkg-installed" "$app"
fi
