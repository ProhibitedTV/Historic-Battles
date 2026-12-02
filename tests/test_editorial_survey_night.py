import sys,unittest,tempfile,copy,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import editorial_survey_night as n
import editorial_clock,studio
class EditorialSurveyTests(unittest.TestCase):
    def test_exact_distinct_orders(self):
        clock=editorial_clock.compile_plan(studio.episode_folder(n.EPISODE))
        rows=n.orders(clock)
        self.assertEqual([(r["shot"],r["frames"],r["view"]) for r in rows],[("opening-relief",900,0),("regional-landscape",1050,1),("storm-world",1350,2),("survey-return",1200,4),("quiet-landscape",1200,3)])
        self.assertEqual(sum(r["frames"] for r in rows),5700)
        self.assertGreater(n.scratch_required(1200),n.scratch_required(900))
        self.assertGreater(n.scratch_required(1200),12*n.GIB)
    def test_prior_plan_requires_exact_clock_and_sources(self):
        clock=editorial_clock.compile_plan(studio.episode_folder(n.EPISODE))
        pins={"terrain":"a"*64}
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);path=root/"campaign-plan.json"
            p={"editorial_sha256":n.ea.plan_key(clock),"sources":pins,"revision":"b"*40,
               "config_sha256":"c"*64,"orders":n.orders(clock)[:-1],"publication_approved":False}
            path.write_text(json.dumps(p))
            previous=n.prior_plan(root,clock,pins)
            self.assertEqual(previous["revision"],"b"*40)
            self.assertEqual(previous["plan_sha256"],studio.digest(path))
            self.assertNotIn(n.orders(clock)[-1],previous["orders"])
            with self.assertRaises(ValueError):n.prior_plan(root,clock,{"terrain":"d"*64})
            p["editorial_sha256"]="0"*64;path.write_text(json.dumps(p))
            with self.assertRaises(ValueError):n.prior_plan(root,clock,pins)
    def test_reject_overlaps(self):
        with self.assertRaises(ValueError):n.separate([Path("/source"),Path("/source/output")])
        n.separate([Path("/source"),Path("/archive"),Path("/scratch")])
    def test_reject_storyboard_changes(self):
        clock=editorial_clock.compile_plan(studio.episode_folder(n.EPISODE))
        clock["shots"][0]["required_assets"].append("fake-asset")
        with self.assertRaises(ValueError):n.orders(clock)
