import math,unittest
from nuxelamp.analysis_pcm import PCMAnalyzer,N,RATE
from nuxelamp.studio import PRESETS,StudioState
from nuxelamp.visuals import VisualState
class PCMTests(unittest.TestCase):
    def tone(self,hz):
        return [.7*math.sin(math.tau*hz*i/RATE) for i in range(N)]
    def test_silence_and_real_frequency(self):
        p=PCMAnalyzer()
        levels,wave=p.feed([0.]*N)
        self.assertEqual(levels,[-60.]*24)
        self.assertEqual(wave,[0.]*128)
        low,_=p.feed(self.tone(100))
        high,w=p.feed(self.tone(4000))
        self.assertLess(low.index(max(low)),high.index(max(high)))
        self.assertGreater(max(high),-10)
        self.assertGreater(max(map(abs,w)),.5)
    def test_reset_bounded_and_studio_progress(self):
        p=PCMAnalyzer()
        self.assertIsNone(p.feed([0.]*100))
        levels,wave=p.feed(self.tone(440))
        self.assertEqual(len(p.samples),N)
        self.assertEqual(len(PRESETS),14)
        v=VisualState();s=StudioState()
        self.assertTrue(v.update(levels));self.assertTrue(s.update(v.levels,wave))
        self.assertGreater(s.phase,0);self.assertGreater(s.energy,0)
        p.reset();self.assertIsNone(p.feed([0.]*100))
