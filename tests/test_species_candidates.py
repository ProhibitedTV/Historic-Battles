import sys,tempfile,unittest,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import species_candidates as s,studio
class SpeciesTests(unittest.TestCase):
    def test_distinct_outlines_and_native_mesh_inventory(self):
        outlines=[tuple(s.blade_outline(x)) for x in s.SPECIES.values()]
        self.assertEqual(len(set(outlines)),5)
        for name,spec in s.SPECIES.items():
            wood,leaves=s.build_tree(name,601,100)
            self.assertEqual(len(leaves.p)//3,100*len(s.blade_outline(spec)))
            self.assertTrue(all(math.isfinite(v) for p in leaves.p for v in p))
            self.assertTrue(all(0<=x<=1 and 0<=y<=1 for x,y in leaves.uv))
            self.assertGreater(len(wood.p),0)
    def test_independent_artifact(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"species";r=s.build(root,100)
            self.assertFalse(r["production_approved"])
            for row in r["species"]:self.assertEqual(studio.digest(root/row["file"]),row["sha256"])

    def test_distinct_crown_structure(self):
        self.assertEqual(s.CROWNS["hazel"]["stems"],5)
        self.assertGreater(s.CROWNS["oak"]["spread"],s.CROWNS["birch"]["spread"])
        self.assertGreater(len(s.blade_outline(s.SPECIES["oak"])),20)
        for name in s.SPECIES:
            wood,leaves=s.build_tree(name,601,100)
            self.assertGreater(max(p[1] for p in wood.p),3)
            self.assertEqual(len(wood.p),len(wood.c))

    def test_independent_dense_crown(self):
        wood,leaf=s.build_tree("oak",601,100)
        denser,variant=s.build_tree("oak",601,300,True)
        self.assertGreater(len(denser.p),len(wood.p))
        self.assertEqual(len(variant.p)//3,300*len(s.blade_outline(s.SPECIES["oak"])))
