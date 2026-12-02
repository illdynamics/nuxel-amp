# PyInstaller spec; run on the target OS/architecture, from the repository root.
import sys
from pathlib import Path
root=Path(SPECPATH).resolve().parents[1]
sys.path.insert(0,str(root))
from nuxelamp import __version__
assets=[(str(root/'assets'/n),'assets') for n in ('classic.css','mascot.png','org.nuxel.Amp.png')]
assets += [(str(root/'LICENSE'),'licenses'),(str(root/'ASSET-NOTICE.md'),'licenses')]
a=Analysis([str(root/'packaging/desktop/entry.py')],pathex=[str(root)],binaries=[(str(root/'native'/('amp-media.dll' if sys.platform=='win32' else 'libamp-media.dylib')),'native')],datas=assets,
    hiddenimports=['gi.repository.Gtk','gi.repository.Gdk','gi.repository.Gio','gi.repository.GLib','gi.repository.Pango','gi.repository.Gst','gi.repository.GstPbutils','gi.repository.GstApp','gi.repository.GstAudio','cairo','gi._gi_cairo'],
    hooksconfig={'gi':{'module-versions':{'Gtk':'4.0','Gdk':'4.0','Gst':'1.0','GstPbutils':'1.0','GstApp':'1.0','GstAudio':'1.0'},'languages':['en'] }},
    excludes=[],noarchive=False)
pyz=PYZ(a.pure)
exe=EXE(pyz,a.scripts,[],exclude_binaries=True,name='Nuxel Amp',console=False,debug=False,strip=False,upx=False,
    icon=str(root/'packaging/windows/nuxel-amp.ico') if sys.platform=='win32' else None)
coll=COLLECT(exe,a.binaries,a.datas,strip=False,upx=False,name='Nuxel Amp')
if sys.platform=='darwin':
    app=BUNDLE(coll,name='Nuxel Amp.app',icon=str(root/'packaging/macos/nuxel-amp.icns'),bundle_identifier='org.nuxel.Amp',version=__version__,info_plist={'CFBundleShortVersionString':__version__,'CFBundleVersion':__version__,'LSApplicationCategoryType':'public.app-category.music','NSHighResolutionCapable':True})
