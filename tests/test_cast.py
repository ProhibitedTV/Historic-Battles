import sys,unittest,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import cast_plan,studio
class CastTests(unittest.TestCase):
    def test_population_and_recovery(self):
        folder=studio.episode_folder("009-teutoburg-forest");p=cast_plan.plan(folder)
        rows=list(cast_plan.cast(p));self.assertEqual(len(rows),38720);self.assertEqual(len({r["id"] for r in rows}),38720)
        self.assertEqual(sum(r["mount"] is not None for r in rows),1440)
        self.assertEqual(sum(r["family"].startswith("roman-") for r in rows),18720)
        self.assertEqual(rows,list(cast_plan.cast(p)))
        self.assertEqual(len(list(cast_plan.cast(p,germanic=10000))),28720)
        with self.assertRaises(ValueError):list(cast_plan.cast(p,germanic=12345))
    def test_summary(self):
        with tempfile.TemporaryDirectory() as t:
            s=cast_plan.generate(studio.episode_folder("009-teutoburg-forest"),Path(t),308)
            self.assertEqual(s["asset_budget"],{"bodies":64,"heads":128,"wardrobes":84,"hero":12})
