import unittest, tempfile
from pathlib import Path
from nuxelamp.model import *
class ModelTests(unittest.TestCase):
    def test_queue(self):
        q=Queue();q.items=["a","b","c"];self.assertEqual(q.next(),"a");self.assertEqual(q.next(),"b")
        q.repeat="Track";self.assertEqual(q.next(True),"b");self.assertEqual(q.next(),"c")
        self.assertIsNone(q.next());q.repeat="Playlist";self.assertEqual(q.next(),"a")
        q.remove(0);self.assertIsNone(q.current);self.assertEqual(q.next(),"b")
    def test_shuffle(self):
        q=Queue();q.items=["a","b"];q.choose(0);q.shuffle=True
        self.assertEqual(q.next(),"b");self.assertEqual(q.previous(),"a")
    def test_local_only(self):
        for u in ["https://example.com/a.mp3","file://remote/a.mp3","ftp://x/a"]:
            with self.assertRaises(ValueError):local_path(u)
    def test_playlist_library_scan(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); a=p/"é song.wav"; a.touch(); (p/"other.txt").touch()
            tracks=list(scan(p));self.assertEqual(tracks,[a.resolve().as_uri()])  # /private on macOS
            m=p/"a.m3u8";playlist_write(m,tracks);self.assertEqual(playlist_read(m),tracks)
            m.write_text("#EXTM3U\né song.wav\nhttps://example.com/a\n",encoding="utf-8");self.assertEqual(playlist_read(m),tracks)
            db=Library(p/"library.sqlite");db.add(tracks);db.add(tracks)
            self.assertEqual(len(db.search()),1);db.metadata(tracks[0],"Hello","Artist","Album",12)
            self.assertEqual(db.search("artist")[0][1:5],("Hello","Artist","Album",12))
if __name__=="__main__":unittest.main()
