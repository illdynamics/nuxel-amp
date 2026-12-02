#!/bin/bash
# Run inside the target architecture's activated conda env on macOS.
set -euo pipefail
cd "$(dirname "$0")/../.."
. packaging/macos/env.sh
version=$(python -c 'from nuxelamp import __version__; print(__version__)')
arch=$(python -c 'import platform; print(platform.machine())')
case "$arch" in arm64|x86_64) ;; *) echo "Unsupported architecture: $arch"; exit 1;; esac
mkdir -p native
clang++ -std=c++17 -fobjc-arc -dynamiclib -O2 packaging/desktop/native/macos.mm \
  -framework Foundation -framework MediaPlayer -framework IOKit -o native/libamp-media.dylib
python -m unittest discover -s tests -v
# PyInstaller 6.22 resolves GI shared libraries via DYLD_LIBRARY_PATH on macOS
# and otherwise only checks system paths, so point it at the conda env.
DYLD_LIBRARY_PATH="$CONDA_PREFIX/lib${DYLD_LIBRARY_PATH:+:$DYLD_LIBRARY_PATH}" \
  python -m PyInstaller --noconfirm --clean packaging/desktop/nuxel-amp.spec
app="$PWD/dist/Nuxel Amp.app"
# Relocate GStreamer and generate the registry, then re-sign the modified app.
python packaging/desktop/pyi_gstreamer.py "$app" "$CONDA_PREFIX"
# Normalize bundle permissions before signing and staging. The root-owned
# installed app must remain readable/traversable by the graphical user.
chmod -RN "$app"
chmod -R a+rX,go-w "$app"
# Re-seal the bundle after relocation. PyInstaller ad-hoc signs the original
# code, but the GStreamer scanner and helper tools we just copied are unsigned;
# re-sign every Mach-O object then the outer bundle. Default CI is ad-hoc;
# the optional owner-configured main release path uses Developer ID.
python - "$app" <<'PY'
import os,subprocess,sys
from pathlib import Path
app=Path(sys.argv[1]).resolve()
main=(app/'Contents/MacOS/Nuxel Amp').resolve()
# Inspect Mach-O magic directly, not the human-readable file(1) result.
# Walk every real file, including the versioned targets of dylib aliases.
magic={bytes.fromhex(v) for v in ('feedface','cefaedfe','feedfacf','cffaedfe','cafebabe','bebafeca','cafebabf','bfbafeca')}
leaves=set()
containers=set()
for folder,dirs,files in os.walk(app,followlinks=False):
    for name in dirs:
        p=Path(folder)/name
        if not p.is_symlink() and p.suffix in ('.framework','.app','.xpc','.appex'):
            containers.add(p)
    for name in files:
        p=Path(folder)/name
        if not p.is_file():continue
        target=p.resolve()
        if not target.is_relative_to(app):
            raise RuntimeError(f'File escapes application bundle: {p}')
        with target.open('rb') as f:
            is_macho=f.read(4) in magic
        if is_macho and target!=main:leaves.add(target)
def sign(p):
    signed=os.environ.get('AMP_MACOS_SIGNING')=='1'
    identity=os.environ['AMP_MACOS_APP_IDENTITY'] if signed else '-'
    args=['codesign','--force','--sign',identity]
    if signed:
        args+=['--keychain',os.environ['AMP_MACOS_KEYCHAIN'],'--timestamp','--options','runtime']
    else:args+=['--timestamp=none']
    subprocess.run([*args,str(p)],check=True)
def verify(p):
    subprocess.run(['codesign','--verify','--strict',str(p)],check=True)
for p in sorted(leaves,key=lambda p:(-len(p.parts),str(p))):
    sign(p)
    verify(p)
for p in sorted(containers,key=lambda p:(-len(p.parts),str(p))):
    sign(p)
    verify(p)
# Explicitly verify the aliases too, before sealing the application.
for p in sorted((app/'Contents/Frameworks').rglob('*.dylib')):
    if p.is_file():verify(p)
# codesign on the main executable implicitly signs the outer application;
# do that only once, after all nested Mach-O files have been sealed.
sign(app)
subprocess.run(['codesign','--verify','--deep','--strict',str(app)],check=True)
print(f'Verified {len(leaves)} Mach-O objects and {len(containers)} nested bundles')

PY
mkdir -p artifacts
out="$PWD/artifacts"
notarize() {
  local archive="$1" target="$2" name="$3" report="$out/macos-$arch-$3-notary.json"
  # Preserve Apple's response on rejection; never continue with an unnotarized
  # artifact when the owner requested notarization.
  if ! xcrun notarytool submit "$archive" --keychain-profile "$AMP_MACOS_NOTARY_PROFILE" \
      --keychain "$AMP_MACOS_KEYCHAIN" --wait --output-format json > "$report"; then
    cat "$report" >&2
    return 1
  fi
  if ! python - "$report" <<'PY'
import json,sys
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_text())
if r.get('status')!='Accepted':raise SystemExit('Notarization not accepted: '+str(r.get('status')))
PY
  then
    local submission
    submission=$(python - "$report" <<'PY'
import json,sys
print(json.load(open(sys.argv[1])).get('id',''))
PY
)
    if [ -n "$submission" ]; then
      xcrun notarytool log "$submission" --keychain-profile "$AMP_MACOS_NOTARY_PROFILE" --keychain "$AMP_MACOS_KEYCHAIN" "$out/macos-$arch-$name-notary-log.json" || true
    fi
    return 1
  fi
  xcrun stapler staple "$target"
  xcrun stapler validate "$target"
}
if [ "${AMP_MACOS_SIGNING:-0}" = 1 ]; then
  # Notarize and staple the actual application before either installer is made.
  appzip="$AMP_MACOS_SIGN_DIR/Nuxel-Amp-$arch.zip"
  ditto -c -k --keepParent "$app" "$appzip"
  notarize "$appzip" "$app" app
  rm -f "$appzip"
  spctl --assess --type execute --verbose=4 "$app" 2>&1 | tee "$out/macos-$arch-app-gatekeeper.txt"
fi
python - "$app/Contents/MacOS/Nuxel Amp" "$out/macos-$arch-smoke.txt" <<'PY' || { echo "--- $out/macos-$arch-smoke.txt ---"; cat "$out/macos-$arch-smoke.txt" 2>/dev/null || true; exit 1; }
import subprocess,sys
from pathlib import Path
subprocess.run([sys.argv[1],'--self-test',sys.argv[2]],check=True,timeout=600)
assert Path(sys.argv[2]).read_text().startswith('PASS:')
PY
# Recheck the application seal after the real frozen-runtime smoke test.
codesign --verify --deep --strict "$app"
# Record what was actually built: architecture, dependencies, exports, codecs.
python packaging/macos/report.py "$app" "$out" "$arch"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/dmg" "$stage/pkg"
ditto "$app" "$stage/dmg/Nuxel Amp.app"
ln -s /Applications "$stage/dmg/Applications"
ditto "$app" "$stage/pkg/Nuxel Amp.app"
chmod 755 "$stage/pkg" "$stage/pkg/Nuxel Amp.app"
chmod -R a+rX,go-w "$stage/pkg/Nuxel Amp.app"
hdiutil create -ov -format UDZO -volname 'Nuxel Amp' -srcfolder "$stage/dmg" "$out/nuxel-amp-$version-macos-$arch.dmg"
# Disable Installer bundle relocation. A copy registered by the DMG/build
# smoke test can otherwise redirect an apparently successful PKG install.
pkgbuild --analyze --root "$stage/pkg" "$stage/components.plist"
python - "$stage/components.plist" <<'PY'
import plistlib,sys
from pathlib import Path
p=Path(sys.argv[1])
components=plistlib.loads(p.read_bytes())
apps=[c for c in components if c.get('RootRelativeBundlePath')=='Nuxel Amp.app']
if len(apps)!=1:
    raise SystemExit(f'Expected exactly one top-level Nuxel Amp component: {components!r}')
apps[0].update(BundleIsRelocatable=False, BundleIsVersionChecked=True,
               BundleHasStrictIdentifier=True, BundleOverwriteAction='upgrade')
p.write_bytes(plistlib.dumps(components))
PY
cp "$stage/components.plist" "$out/macos-$arch-pkg-components.plist"
build_pkg() {
  pkgbuild "$@" --root "$stage/pkg" --ownership recommended --component-plist "$stage/components.plist" \
    --install-location /Applications --identifier org.nuxel.Amp --version "$version" \
    "$out/nuxel-amp-$version-macos-$arch.pkg"
}
if [ "${AMP_MACOS_SIGNING:-0}" = 1 ]; then
  build_pkg --sign "$AMP_MACOS_INSTALLER_IDENTITY" --keychain "$AMP_MACOS_KEYCHAIN"
  dmg="$out/nuxel-amp-$version-macos-$arch.dmg"
  pkg="$out/nuxel-amp-$version-macos-$arch.pkg"
  codesign --force --sign "$AMP_MACOS_APP_IDENTITY" --keychain "$AMP_MACOS_KEYCHAIN" --timestamp "$dmg"
  notarize "$dmg" "$dmg" dmg
  notarize "$pkg" "$pkg" pkg
  pkgutil --check-signature "$pkg" | tee "$out/macos-$arch-pkg-signature.txt"
  spctl --assess --type install --verbose=4 "$pkg" 2>&1 | tee "$out/macos-$arch-pkg-gatekeeper.txt"
  printf '%s\n' 'Developer ID signed; app, DMG and PKG notarized and stapled; Gatekeeper assessments passed.' > "$out/macos-$arch-signing-status.txt"
else
  build_pkg
  printf '%s\n' 'AD-HOC developer preview: no Apple Developer ID or notarization; owner credentials required.' > "$out/macos-$arch-signing-status.txt"
fi
# Prove the packaged payload contains the real application before install.
pkgutil --payload-files "$out/nuxel-amp-$version-macos-$arch.pkg" > "$out/macos-$arch-pkg-payload.txt"
grep -Fq 'Nuxel Amp.app/Contents/MacOS/Nuxel Amp' "$out/macos-$arch-pkg-payload.txt"
(cd "$out"; shasum -a 256 "nuxel-amp-$version-macos-$arch.dmg" "nuxel-amp-$version-macos-$arch.pkg" > "SHA256SUMS-macos-$arch.txt")
