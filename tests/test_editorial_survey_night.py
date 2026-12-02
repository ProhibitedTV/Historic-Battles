import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import editorial_survey_night as n
import editorial_clock,studio
class EditorialSurveyTests(unittest.TestCase):
    def test_exact_distinct_orders(self):
        clock=editorial_clock.compile_plan(studio.episode_folder(n.EPISODE))
        rows=n.orders(clock)
        self.assertEqual([(r["shot"],r["frames"],r["view"]) for r in rows],[("opening-relief",900,0),("regional-landscape",1050,1),("survey-return",1200,4),("quiet-landscape",1200,3)])
        self.assertEqual(sum(r["frames"] for r in rows),4350)
        self.assertGreater(n.scratch_required(1200),n.scratch_required(900))
        self.assertGreater(n.scratch_required(1200),12*n.GIB)
    def test_reject_overlaps(self):
        with self.assertRaises(ValueError):n.separate([Path("/source"),Path("/source/output")])
        n.separate([Path("/source"),Path("/archive"),Path("/scratch")])
    def test_reject_storyboard_changes(self):
        clock=editorial_clock.compile_plan(studio.episode_folder(n.EPISODE))
        clock["shots"][0]["required_assets"].append("fake-asset")
        with self.assertRaises(ValueError):n.orders(clock)
