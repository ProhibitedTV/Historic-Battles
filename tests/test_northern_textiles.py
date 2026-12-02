import sys,unittest,json,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import northern_textiles as t
class NorthernTextileTests(unittest.TestCase):
    def test_evidence_bound_materials(self):
        d=json.loads((ROOT/"battles/rome/009-teutoburg-forest/research/northern-material-culture.json").read_text())
        sources={s["id"]:s for s in d["sources"]}
        self.assertFalse(d["publication_approved"])
        for c in d["candidates"]:
            self.assertTrue(set(c["source_ids"])<=sources.keys())
            self.assertNotIn("wiki-index",c["source_ids"])
            self.assertNotIn("hammerum",c["source_ids"])
        self.assertEqual(sources["wiki-index"]["tier"],"discovery-only")
    def test_maps(self):
        c={"id":"wool-red-blue-check","weave":"twill","warp_srgb":[103,68,60],"weft_srgb":[67,79,95]}
        a=t.maps(c)
        self.assertEqual(set(a),{"albedo.png","normal.png","roughness.png"})
        for b in a.values():
            self.assertEqual(struct.unpack(">II",b[16:24]),(512,512))
        self.assertEqual(a,t.maps(c))
        self.assertNotEqual(a["albedo.png"],a["normal.png"])
    def test_first_century_basket_candidate(self):
        d=json.loads((ROOT/"battles/rome/009-teutoburg-forest/research/northern-material-culture.json").read_text())
        row=next(c for c in d["candidates"] if c["id"]=="wool-basket-neutral")
        self.assertIn("feddersen-textiles",row["source_ids"])
        self.assertEqual(row["weave"],"basket")
        basket=t.maps(row)
        plain=t.maps({**row,"weave":"plain"})
        self.assertNotEqual(basket["normal.png"],plain["normal.png"])
        self.assertNotEqual(basket["albedo.png"],plain["albedo.png"])
if __name__=="__main__":unittest.main()
