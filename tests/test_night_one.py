import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import night_one,studio,character_orders
class NightOneTests(unittest.TestCase):
    def test_diverse_pilot(self):
        folder=studio.episode_folder(night_one.EPISODE);s=night_one.spec(folder)
        self.assertEqual(len(s["character_ids"]),26)
        lookup={j["id"]:j for j in character_orders.jobs(folder)}
        from collections import Counter
        counts=Counter((lookup[i]["family"],lookup[i]["asset_kind"]) for i in s["character_ids"])
        self.assertEqual(len(counts),13)
        self.assertTrue(all(v==2 for v in counts.values()))
