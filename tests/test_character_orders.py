import sys,tempfile,unittest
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

    def test_appearance_coverage_and_evidence_binding(self):
        folder = studio.episode_folder("009-teutoburg-forest")
        profile_path = folder / "art" / "appearance.json"
        profile = studio.read(profile_path)
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            heads = [row for row in character_orders.export(folder, out) if row["asset_kind"] == "head"]
            self.assertEqual(studio.read(out / "character-orders.json")["appearance_sha256"], studio.digest(profile_path))
        self.assertEqual(len(heads), 128)
        self.assertEqual(len({tuple(row["appearance"]["face"].values()) for row in heads}), 128)
        self.assertEqual(len({row["prompt"] for row in heads}), 128)
        for family, grooms in profile["role_grooms"].items():
            appearances = [row["appearance"] for row in heads if row["family"] == family]
            self.assertEqual({row["groom"] for row in appearances}, set(grooms))
            self.assertTrue(set(grooms).isdisjoint(profile["restricted_references"]))
            self.assertEqual(
                {row["face"]["complexion"] for row in appearances},
                set(profile["face_axes"]["complexion"]),
            )
