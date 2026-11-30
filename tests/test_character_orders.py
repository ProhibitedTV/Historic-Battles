import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import character_orders,cast_plan,studio
class CharacterOrdersTests(unittest.TestCase):
    def test_every_roster_part_exists(self):
        folder=studio.episode_folder("009-teutoburg-forest")
        jobs=character_orders.jobs(folder);ids={j["id"] for j in jobs}
        self.assertEqual(len(jobs),288);self.assertEqual(len(ids),288)
        self.assertEqual(len({j["seed"] for j in jobs}),288)
        self.assertEqual(sum(j["hero_upgrade"] for j in jobs),12)
        for r in cast_plan.cast(cast_plan.plan(folder)):
            for k in ("body","head","wardrobe","mount"):
                if r[k]:self.assertIn(r[k],ids)
        self.assertEqual(jobs,character_orders.jobs(folder))
