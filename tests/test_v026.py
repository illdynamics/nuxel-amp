import ast, os, sys, tempfile, unittest
from pathlib import Path
from nuxelamp.model import path_value, local_path, uri, playlist_read, playlist_write
from nuxelamp.platforms import desktop_platform, data_directory, assets_directory
from nuxelamp import __version__

class PortabilityTests(unittest.TestCase):
    def test_windows_drive_and_unicode(self):
        self.assertEqual(path_value(r'C:\Music\é song.wav',True),r'C:\Music\é song.wav')
        self.assertEqual(path_value('file:///D:/Music/%C3%A9%20song.wav',True),'D:/Music/é song.wav')
        self.assertEqual(path_value('file://localhost/C:/Music/a.wav',True),'C:/Music/a.wav')
        self.assertEqual(path_value('a relative.mp3',True),'a relative.mp3')
    def test_reject_remote_and_ambiguous_paths(self):
        for path in ('https://example.com/a.mp3','file://server/share/a.mp3',r'\\server\share\a.mp3',r'\\?\C:\a.mp3','C:relative.wav','file:///etc/a.mp3','file:///C:/a.wav?x=1'):
            with self.subTest(path=path),self.assertRaises(ValueError):path_value(path,True)
    def test_posix_path_unchanged(self):
        self.assertEqual(path_value('file:///home/user/Music/%C3%A9%20song.mp3'),'/home/user/Music/é song.mp3')
        self.assertEqual(path_value('/home/user/music.mp3'),'/home/user/music.mp3')
    def test_data_directories(self):
        home=Path('home'); base=Path('data')
        self.assertEqual(data_directory(base,'linux',{},home),base/'nuxel-amp')
        self.assertEqual(data_directory(base,'win32',{'LOCALAPPDATA':'local'},home),Path('local')/'Nuxel Amp')
        self.assertEqual(data_directory(base,'darwin',{},home),home/'Library'/'Application Support'/'Nuxel Amp')
        self.assertEqual(data_directory(base,'darwin',{'NUXEL_AMP_DATA_DIR':'isolated'},home),Path('isolated'))
    def test_platform_detection(self):
        self.assertEqual([desktop_platform(p) for p in ('linux','win32','darwin')],['linux','windows','macos'])
    def test_local_playlist_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'é # test.wav';f.touch();p=Path(tmp)/'test.m3u8';u=uri(f)
            self.assertEqual(local_path(u),f.resolve());playlist_write(p,[u]);self.assertEqual(playlist_read(p),[u])
    def test_assets_and_version(self):
        self.assertEqual(__version__,'0.3.0')
        self.assertTrue((assets_directory()/'classic.css').is_file())
    def test_linux_integrations_are_guarded(self):
        src=(Path(__file__).resolve().parents[1]/'nuxelamp/app.py').read_text(encoding='utf-8')
        tree=ast.parse(src)
        guards=[ast.unparse(n) for n in ast.walk(tree) if isinstance(n,ast.If) and ast.unparse(n.test)=='LINUX']
        self.assertTrue(any('Mpris(self)' in n and 'SessionLock(self.on_session_lock)' in n for n in guards))
