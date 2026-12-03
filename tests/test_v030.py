import tempfile,unittest
from pathlib import Path
from nuxelamp.model import dropped_tracks,local_path

class DropTests(unittest.TestCase):
    def test_recursive_sorted_compatible_only(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/'sub').mkdir()
            for f in ('z.wav','A.FLAC','skip.txt','sub/b.mp3','sub/no.png'):(p/f).touch()
            self.assertEqual([local_path(u).name for u in dropped_tracks([p])],['A.FLAC','z.wav','b.mp3'])
            self.assertEqual(len(dropped_tracks([p],2)),2)
            self.assertEqual(dropped_tracks([p],0),[])
    def test_explicit_mixed_order(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/'a.wav').touch();(p/'b.mp3').touch();(p/'skip.txt').touch()
            self.assertEqual([local_path(u).name for u in dropped_tracks([p/'b.mp3',p/'skip.txt',p/'a.wav'])],['b.mp3','a.wav'])
