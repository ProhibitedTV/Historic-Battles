import array,math,sys,unittest,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import preview_ambience as a
class AmbienceTests(unittest.TestCase):
    def test_deterministic_stereo_and_mix(self):
        n=48000;w,l,events=a.synthesize(n)
        self.assertEqual((w,l,events),a.synthesize(n))
        self.assertEqual(len(w),n*2);self.assertEqual(len(l),n*2)
        self.assertNotEqual(w[::2],w[1::2])
        self.assertGreater(len(events),0)
        voice=array.array("h",(round(5000*math.sin(i*.04)) for i in range(n)))
        base=array.array("h",(v for x in voice for v in (x,x)))
        bed,mixed=a.mix(base,voice,w,l)
        self.assertTrue(all(x+y==z for x,y,z in zip(base,bed,mixed)))
        self.assertLess(max(abs(v) for v in mixed),32767*.95)
        self.assertLess(a.levels(bed)["rms_dbfs"],-30)
        self.assertGreater(a.levels(bed)["rms_dbfs"],-65)
        with self.assertRaises(ValueError):a.mix(base[:-1],voice,w,l)
    def test_unsealed_source(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises((ValueError,FileNotFoundError)):a.verify_source(Path(d))
