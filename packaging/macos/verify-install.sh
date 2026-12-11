#!/bin/bash
# DMG install probe. On no-sudo hosts set AMP_SKIP_SYSTEM_INSTALL=1: the DMG is
# mounted and the app copied to a throw-away dir and probed, so the payload is
# still verified without touching /Applications.
set -euo pipefail
cd "$(dirname "$0")/../.."
. packaging/macos/env.sh
version=$(python -c 'from nuxelamp import __version__;print(__version__)')
arch=$(python -c 'import platform;print(platform.machine())')
out="$PWD/artifacts"
stage=$(mktemp -d)
app='/Applications/Nuxel Amp.app'
system_install=0
# Never remove a pre-existing owner's app, even if a probe fails.
if [ "${AMP_SKIP_SYSTEM_INSTALL:-0}" != 1 ]; then
  test ! -e "$app" || { echo "Refusing to overwrite an existing application: $app"; exit 1; }
  system_install=1
fi
cleanup(){ [ -d "$stage/mount" ] && hdiutil detach "$stage/mount" >/dev/null 2>&1 || true
  if [ "$system_install" = 1 ]; then sudo -n /bin/rm -rf "$app"; fi
  rm -rf "$stage"; }
trap cleanup EXIT
mkdir "$stage/mount"
probe(){
  local name="$1" target="$2" report="$out/$1-smoke.txt"
  rm -f "$report"
  test -x "$target/Contents/MacOS/Nuxel Amp" || { echo "Missing installed executable: $target"; exit 1; }
  codesign --verify --deep --strict "$target"
  if [ "${AMP_MACOS_SIGNING:-0}" = 1 ]; then
    xcrun stapler validate "$target"
    spctl --assess --type execute --verbose=4 "$target" 2>&1 | tee "$out/$name-gatekeeper.txt"
  fi
  python - "$target/Contents/MacOS/Nuxel Amp" "$report" <<'PY' || { echo "--- $report ---"; cat "$report" 2>/dev/null || true; exit 1; }
import os,subprocess,sys
from pathlib import Path
env={k:v for k,v in os.environ.items() if not k.startswith(('CONDA','DYLD_','GST_','PYTHON','GI_','GTK_','GIO_','GSETTINGS_','XDG_'))}
env['PATH']='/usr/bin:/bin:/usr/sbin:/sbin'
subprocess.run([sys.argv[1],'--self-test',sys.argv[2]],env=env,check=True,timeout=600)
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
hdiutil verify "$out/nuxel-amp-v$version-macos-$arch.dmg"
hdiutil attach -nobrowse -readonly -mountpoint "$stage/mount" "$out/nuxel-amp-v$version-macos-$arch.dmg"
if [ "${AMP_SKIP_SYSTEM_INSTALL:-0}" = 1 ]; then
  mkdir -p "$stage/dmg"; ditto "$stage/mount/Nuxel Amp.app" "$stage/dmg/Nuxel Amp.app"
  probe "macos-$arch-dmg" "$stage/dmg/Nuxel Amp.app"
  hdiutil detach "$stage/mount"
else
  test ! -e "$app"
  ditto "$stage/mount/Nuxel Amp.app" "$app"
  probe "macos-$arch-dmg-installed" "$app"
  hdiutil detach "$stage/mount"
fi

# Trust evidence is emitted only after the native DMG install probe finishes.
python - "$out" "$version" "$arch" "${AMP_MACOS_SIGNING:-0}" "$system_install" <<'PY'
import hashlib,json,sys
from pathlib import Path
out=Path(sys.argv[1]);version,arch,mode,installed=sys.argv[2:]
hashes={'dmg':hashlib.sha256((out/f'nuxel-amp-v{version}-macos-{arch}.dmg').read_bytes()).hexdigest()}
signed=mode=='1'
if signed:
    for target in ('app','dmg'):
        assert json.loads((out/f'macos-{arch}-{target}-notary.json').read_text()).get('status')=='Accepted'
(out/f'macos-{arch}-release-trust.json').write_text(json.dumps({'Version':version,'Arch':arch,'Signed':signed,'VerifiedInstalls':['dmg'] if installed=='1' else [],'Hashes':hashes},indent=2)+'\n')
PY
