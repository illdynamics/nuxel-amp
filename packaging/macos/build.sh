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
# re-sign every Mach-O object then the outer bundle. Ad-hoc: not a public
# release signature; public releases require Developer ID + notarization.
python - "$app" <<'PY'
import subprocess,sys
from pathlib import Path
app=Path(sys.argv[1])
# Sign every Mach-O object (dylibs, .so bundles, GStreamer scanner and bare
# helper executables such as ffmpeg/flac/gst-inspect/gst-launch) deepest-first,
# then seal the outer bundle. Ad-hoc only; Developer ID needs owner credentials.
macho=[]
seen=set()
app_resolved=app.resolve()
for p in app.rglob('*'):
    if not p.is_file():
        continue
    target=p.resolve()
    # Never sign files that resolve outside the bundle.
    if not target.is_relative_to(app_resolved):
        continue
    if target in seen:
        continue
    try:
        kind=subprocess.run(['file','-b',str(target)],capture_output=True,text=True).stdout
    except Exception:
        kind=''
    # Conda's ffmpeg/flac/gst-launch/gst-inspect may be symlinks or be reported
    # inconsistently by file(1), so include the fixture tool names explicitly.
    if 'Mach-O' in kind or target.name in {'ffmpeg','flac','gst-launch-1.0','gst-inspect-1.0','gst-plugin-scanner'}:
        seen.add(target)
        macho.append(target)
# Ensure the fixture tools are sealed even if file(1) misclassifies them on
# this host (ffmpeg has been observed unreported on Intel runners).
for tool in ('ffmpeg','flac','gst-launch-1.0','gst-inspect-1.0','gst-plugin-scanner'):
    tool_path = app/'Contents'/'Frameworks'/tool
    if tool_path.is_symlink():
        tool_path = tool_path.resolve()
    if tool_path.is_file() and tool_path.is_relative_to(app_resolved):
        subprocess.run(['codesign','--force','--sign','-','--timestamp=none',str(tool_path)],check=True)
# Sign deepest-first, but ensure the Frameworks sub-tree (which contains the
# copied GStreamer fixture tools such as ffmpeg) is sealed before the main
# executable. Otherwise signing the main executable can fail on an unsigned
# nested Mach-O inside Frameworks.
for p in sorted(macho,key=lambda p:(-len(p.parts), 0 if 'Contents/Frameworks' in p.parts else 1)):
    subprocess.run(['codesign','--force','--sign','-','--timestamp=none',str(p)],check=True)
subprocess.run(['codesign','--force','--sign','-','--timestamp=none',str(app)],check=True)
PY
mkdir -p artifacts
out="$PWD/artifacts"
python - "$app/Contents/MacOS/Nuxel Amp" "$out/macos-$arch-smoke.txt" <<'PY' || { echo "--- $out/macos-$arch-smoke.txt ---"; cat "$out/macos-$arch-smoke.txt" 2>/dev/null || true; exit 1; }
import subprocess,sys
from pathlib import Path
subprocess.run([sys.argv[1],'--self-test',sys.argv[2]],check=True,timeout=600)
assert Path(sys.argv[2]).read_text().startswith('PASS:')
PY
# Ad-hoc signing only; Developer ID and notarization need owner credentials.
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
pkgbuild --root "$stage/pkg" --ownership recommended --component-plist "$stage/components.plist" \
  --install-location /Applications --identifier org.nuxel.Amp --version "$version" \
  "$out/nuxel-amp-$version-macos-$arch.pkg"
# Prove the packaged payload contains the real application before install.
pkgutil --payload-files "$out/nuxel-amp-$version-macos-$arch.pkg" > "$out/macos-$arch-pkg-payload.txt"
grep -Fq 'Nuxel Amp.app/Contents/MacOS/Nuxel Amp' "$out/macos-$arch-pkg-payload.txt"
(cd "$out"; shasum -a 256 "nuxel-amp-$version-macos-$arch.dmg" "nuxel-amp-$version-macos-$arch.pkg" > "SHA256SUMS-macos-$arch.txt")
