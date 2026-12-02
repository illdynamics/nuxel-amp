import math, unittest
from pathlib import Path
from nuxelamp.studio import PRESETS, StudioState, draw
from nuxelamp.studio_extra import EXTRA_PRESETS, geometry
from test_v022 import FakeCanvas
class ExtendedStudioTests(unittest.TestCase):
    def test_existing_ids_stable(self):
        self.assertEqual(PRESETS[:8],('Neon Vortex','Plasma Tunnel','Electric Oscilloscope','Spectrum City','Bass Reactor','Laser Lissajous','Aurora Trails','Retro Waterfall'))
        self.assertEqual(PRESETS[8:],EXTRA_PRESETS);self.assertEqual(len(set(PRESETS)),14)
    def test_bounded_and_audio_reactive(self):
        for preset in EXTRA_PRESETS:
            def frame(lv,wave):return list(geometry(420,760,1,.5,.5,lv,wave,preset))
            silent=frame([0]*24,[0]*128);active=frame([.8]*24,[math.sin(i/3) for i in range(128)])
            self.assertNotEqual(silent,active,preset)
            self.assertLessEqual(sum(len(x[0]) for x in active),3500,preset)
            self.assertTrue(all(0<=a<=1 and w>0 and 0<=k<6 and all(math.isfinite(v) for p in points for v in p) for points,k,a,w in active))
    def test_lock_companion_uses_new_ids(self):
        root=Path(__file__).resolve().parents[1]/'packaging/nuxel/lockscreen'
        self.assertIn('frame.preset>13',(root/'amp-lockscreen.js').read_text(encoding="utf-8"))
        for name in EXTRA_PRESETS:self.assertIn('"'+name+'"',(root/'upgrade-024-to-025.patch').read_text(encoding="utf-8"))
    def test_silence_and_maximum_frames(self):
        for preset in EXTRA_PRESETS:
            for lv,wv in (([0]*24,[0]*128),([1]*24,[(-1)**i for i in range(128)])):
                state=StudioState();state.update(lv,wv);c=FakeCanvas();draw(c,320,120,state,lv,preset);self.assertGreater(len(c.calls),2)
