# PyInstaller onedir/PyInstaller-app spec; run from the repo root in the target
# OS/arch environment. GStreamer relocation happens afterwards via
# packaging/desktop/pyi_gstreamer.py (see the per-OS build scripts).
import sys
from pathlib import Path
root = Path(SPECPATH).resolve().parents[1]
sys.path.insert(0, str(root))
from nuxelamp import __version__
assets = [(str(root/'assets'/n), 'assets') for n in ('classic.css', 'mascot.png', 'org.nuxel.Amp.png')]
assets += [(str(root/'LICENSE'), 'licenses'), (str(root/'ASSET-NOTICE.md'), 'licenses')]
a = Analysis(
    [str(root/'packaging/desktop/entry.py')], pathex=[str(root)],
    binaries=[(str(root/'native'/('amp-media.dll' if sys.platform == 'win32' else 'libamp-media.dylib')), 'native')],
    datas=assets,
    hiddenimports=['gi.repository.Gtk', 'gi.repository.Gdk', 'gi.repository.Gio', 'gi.repository.GLib',
                   'gi.repository.Pango', 'gi.repository.Gst', 'gi.repository.GstPbutils',
                   'gi.repository.GstApp', 'gi.repository.GstAudio', 'gi.repository.GstVideo',
                   'cairo', 'gi._gi_cairo', 'nuxelamp.desktop_probe', 'nuxelamp.codec_probe'],
    hooksconfig={'gi': {'module-versions': {'Gtk': '4.0', 'Gdk': '4.0', 'Gst': '1.0', 'GstPbutils': '1.0',
                                            'GstApp': '1.0', 'GstAudio': '1.0', 'GstVideo': '1.0'},
                        'languages': ['en']}},
    excludes=['tkinter', 'PyQt5', 'PyQt6', 'PySide2', 'PySide6'], noarchive=False)
pyz = PYZ(a.pure)
# Ad-hoc sign during the build so PyInstaller seals the bundle correctly; CI and
# this self-hosted Mac have no Developer ID. Public release needs owner certs.
sign_identity = '-' if sys.platform == 'darwin' else None
exe = EXE(pyz, a.scripts, exclude_binaries=True, name='Nuxel Amp', console=False, windowed=True,
          debug=False, strip=False, upx=False, codesign_identity=sign_identity,
          icon=str(root/'packaging/windows/nuxel-amp.ico') if sys.platform == 'win32' else None)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='Nuxel Amp', codesign_identity=sign_identity)
if sys.platform == 'darwin':
    app = BUNDLE(coll, name='Nuxel Amp.app', icon=str(root/'packaging/macos/nuxel-amp.icns'),
                 bundle_identifier='org.nuxel.Amp', version=__version__,
                 info_plist={'CFBundleShortVersionString': __version__, 'CFBundleVersion': __version__,
                             'LSApplicationCategoryType': 'public.app-category.music',
                             'LSMinimumSystemVersion': '12.0', 'NSHighResolutionCapable': True})
