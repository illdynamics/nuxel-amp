import math, unittest
from pathlib import Path
from nuxelamp.studio import StudioState, PRESETS, draw
from nuxelamp.lockvisual import LockVisual, encode
from test_v022 import FakeCanvas
class StudioTests(unittest.TestCase):
    def test_all_presets_draw(self):
        s=StudioState(); levels=[i/24 for i in range(24)];wave=[math.sin(i/8) for i in range(128)]
        for _ in range(40):self.assertTrue(s.update(levels,wave))
        self.assertEqual(len(s.history),32)
        for preset in PRESETS:
            for w,h in [(320,640),(1280,720),(1,1)]:
                c=FakeCanvas();draw(c,w,h,s,levels,preset);self.assertIn(('paint',()),c.calls)
                if w>1:self.assertGreater(len(c.calls),2)
    def test_invalid_frames_and_reset(self):
        s=StudioState();self.assertFalse(s.update([0]*24,[float('nan')]*128));self.assertFalse(s.update([],[]))
        self.assertTrue(s.update([.5]*24,[.2]*128));s.reset();self.assertEqual(sum(s.wave),0);self.assertEqual(len(s.history),0)
    def test_frame_lease_is_opt_in_and_expires(self):
        t=[0];lease=LockVisual(lambda:t[0]);self.assertFalse(lease.request(False,True));self.assertFalse(lease.active(True,True))
        self.assertTrue(lease.request(True,True));t[0]=1;self.assertTrue(lease.active(True,True));t[0]=1.3;self.assertFalse(lease.active(True,True))
        self.assertFalse(lease.request(True,False));self.assertFalse(lease.active(True,True));self.assertTrue(lease.request(True,True));lease.clear();self.assertFalse(lease.active(True,True))
    def test_frame_quantization(self):
        a,b=encode([0,.5,1],[-1,0,1]);self.assertEqual(a,[0,128,255]);self.assertEqual(b,[0,128,255])
    def test_preset_ids_match_shell(self):
        p=Path(__file__).resolve().parents[1]/'packaging/nuxel/lockscreen/nuxel-amp-lockscreen.patch'
        self.assertIn(', '.join('"'+v+'"' for v in PRESETS),p.read_text(encoding="utf-8"))
    def test_version(self):
        from nuxelamp import __version__
        self.assertEqual(__version__,'0.2.7')
