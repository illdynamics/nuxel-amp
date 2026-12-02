import tempfile,unittest,sqlite3
from contextlib import closing
from pathlib import Path
from nuxelamp.model import Library
from nuxelamp.interruption import Interruption

class CallTests(unittest.TestCase):
    def test_opt_in_resume(self):
        c=Interruption(True)
        self.assertEqual(c.transition(True,True),"pause")
        self.assertIsNone(c.transition(True,True))
        self.assertEqual(c.transition(False,False),"resume")
        self.assertIsNone(c.transition(False,False))
    def test_default_no_resume(self):
        c=Interruption()
        self.assertEqual(c.transition(True,True),"pause")
        self.assertIsNone(c.transition(False,False))
    def test_prepaused(self):
        c=Interruption(True)
        self.assertIsNone(c.transition(True,False))
        self.assertIsNone(c.transition(False,False))
    def test_manual(self):
        c=Interruption(True);c.transition(True,True);c.manual()
        self.assertIsNone(c.transition(False,False))
    def test_service_lost(self):
        c=Interruption(True);c.transition(True,True);c.transition(None,False)
        self.assertIsNone(c.transition(False,False))
class FtsTests(unittest.TestCase):
    def test_migration(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"old.sqlite"
            with closing(sqlite3.connect(p)) as db, db:
                db.execute("CREATE TABLE track(uri TEXT PRIMARY KEY,title TEXT NOT NULL,artist TEXT DEFAULT '',album TEXT DEFAULT '',duration INTEGER DEFAULT 0)")
                db.execute("INSERT INTO track VALUES('file:///old.mp3','Old title','Old artist','Old album',40)")
            lib=Library(p);self.assertTrue(lib.fts)
            self.assertEqual(lib.search("old art")[0][0],"file:///old.mp3")
            lib.metadata("file:///old.mp3","New title","New artist","New album",50)
            self.assertEqual(lib.search("old"),[])
            self.assertEqual(lib.search("new art")[0][4],50)
            self.assertEqual(Library(p).search("new")[0][1],"New title")
    def test_20k(self):
        with tempfile.TemporaryDirectory() as d:
            lib=Library(Path(d)/"library.sqlite"); tracks=[(Path(d)/f"track{i:05}.mp3").as_uri() for i in range(20000)]
            lib.add(tracks);self.assertEqual(len(lib.details(tracks)),20000)
            self.assertEqual(lib.search("track19999")[0][0],tracks[-1])
            lib.add(tracks)
            with closing(sqlite3.connect(lib.path)) as db, db:self.assertEqual(db.execute("SELECT COUNT(*) FROM track").fetchone()[0],20000)
if __name__=="__main__":unittest.main()
