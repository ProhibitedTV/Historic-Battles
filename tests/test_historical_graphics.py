import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import historical_graphics as g
import studio
class HistoricalGraphicsTests(unittest.TestCase):
    def test_exact_graphic_only_orders(self):
        clock,orders=g.orders(studio.episode_folder(g.EPISODE))
        self.assertEqual(clock["frames"],29550)
        self.assertEqual([r["shot"] for r in orders],["source-perspectives","historical-uncertainty","interpretation"])
        self.assertEqual([r["frames"] for r in orders],[900,1050,1050])
        self.assertEqual([sum(r["page_seconds"])*30 for r in orders],[900,1050,1050])
        self.assertEqual([len(r["sources"]) for r in orders],[2,3,2])
        self.assertTrue(all(s["url"].startswith("https://") for r in orders for s in r["sources"]))
