import sys,tempfile,unittest,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import external_source_acquisition as e
class SourcePinsTests(unittest.TestCase):
    def test_pins_cover_every_order(self):
        cat=json.loads(e.CAT.read_text());pins=json.loads(e.PINS.read_text())["assets"]
        self.assertEqual(set(pins),{r["id"] for group in ("animals","environment") for r in cat[group]})
        self.assertEqual(sum(len(p) for p in pins.values()),41)
        for p in pins.values():
            for digest in p.values():self.assertRegex(digest,r"^[a-f0-9]{64}$")
    def test_path_rejection(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for name in ("../evil","/evil","C:/evil"):
                with self.assertRaises(ValueError):e.safe(root,name)
            self.assertEqual(e.safe(root,"textures/a.jpg"),root/"textures/a.jpg")
