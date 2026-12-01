import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import textile_microdetail as t
class TextileMicrodetailTests(unittest.TestCase):
    def test_low_contrast(self):
        a,n=t.fields()
        self.assertEqual((len(a),len(n),len(a[0]),len(n[0])),(256,256,768,768))
        self.assertLessEqual(max(max(r[::3]) for r in a)-min(min(r[::3]) for r in a),12)
        self.assertLessEqual(max(abs(v-128) for r in n for i,v in enumerate(r) if i%3!=2),8)
        self.assertTrue(all(250<=v<=255 for r in n for v in r[2::3]))
        # Distinct thread widths and phases instead of an eight-pixel grating.
        self.assertNotEqual(a[0][:24],a[0][24:48])
    def test_deterministic_png(self):
        a,n=t.maps()
        self.assertTrue(a.startswith(b"\x89PNG\r\n\x1a\n") and n.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual((a,n),t.maps())
