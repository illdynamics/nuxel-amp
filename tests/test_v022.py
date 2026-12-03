import math
import unittest
from pathlib import Path
from nuxelamp.visuals import BANDS, HISTORY, MODES, VisualState, draw

class FakeCanvas:
    def __init__(self): self.calls=[]
    def __getattr__(self,name):
        def op(*args):
            assert all(math.isfinite(a) for a in args)
            self.calls.append((name,args))
        return op

class VisualTests(unittest.TestCase):
    def test_real_magnitude_normalization(self):
        s=VisualState();self.assertTrue(s.update([-90,-60,-30,0,10]+[-60]*19))
        self.assertEqual(s.levels[:5],[0,0,.5,1,1])
    def test_peak_hold_and_decay(self):
        s=VisualState();s.update([0]*BANDS)
        for _ in range(5):s.update([-60]*BANDS)
        self.assertEqual(s.peaks[0],1)
        for _ in range(12):s.update([-60]*BANDS)
        self.assertLess(s.peaks[0],1);self.assertGreaterEqual(s.peaks[0],0)
    def test_bounded_history_and_reset(self):
        s=VisualState()
        for _ in range(200):s.update([-30]*BANDS)
        self.assertEqual(len(s.history),HISTORY)
        s.reset();self.assertFalse(s.history);self.assertEqual(sum(s.levels),0)
    def test_invalid_input_is_ignored(self):
        s=VisualState();self.assertFalse(s.update([0]));self.assertFalse(s.update([float('nan')]*BANDS));self.assertFalse(s.update(['bad']*BANDS));self.assertFalse(s.history)
    def test_all_modes_draw_at_mobile_and_large_sizes(self):
        s=VisualState();s.update([-30]*BANDS)
        for mode in MODES:
            for w,h in [(90,43),(320,180),(550,220),(1,1)]:
                c=FakeCanvas();draw(c,w,h,s,mode);self.assertIn(('paint',()),c.calls)
                if mode=='Off' or w==1:self.assertEqual(len(c.calls),2)
    def test_version_consistency(self):
        from nuxelamp import __version__
        root=Path(__file__).resolve().parents[1]
        self.assertEqual(__version__,'0.3.0')
        self.assertIn('Version: '+__version__,(root/'packaging/nuxel-amp.spec').read_text(encoding="utf-8"))
    def test_lockscreen_patch_excludes_unlock_and_metadata(self):
        root=Path(__file__).resolve().parents[1]/'packaging/nuxel/lockscreen'
        patch=(root/'nuxel-amp-lockscreen.patch').read_text(encoding="utf-8")
        additions='\n'.join(l[1:] for l in patch.splitlines() if l.startswith('+') and not l.startswith('+++'))
        self.assertIn('G_DBUS_CALL_FLAGS_NO_AUTO_START',additions)
        self.assertIn('"PlaybackStatus"',additions)
        self.assertNotIn('"OpenUri"',additions);self.assertNotIn('"Quit"',additions)
        self.assertIn('e.isTrusted',(root/'amp-lockscreen.js').read_text(encoding="utf-8"))
