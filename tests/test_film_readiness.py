import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import film_readiness,studio
class FilmReadinessTests(unittest.TestCase):
    def test_not_confuse_pilot_with_full_film(self):
        r=film_readiness.inspect(studio.episode_folder("009-teutoburg-forest"))
        self.assertEqual(r["planned_shots"],26)
        self.assertEqual(r["active_episode_shots"],5)
        self.assertEqual(r["ready_scenes"],0)
        self.assertEqual(r["status"],"blocked-full-film")
        self.assertFalse(r["publication_approved"])

    def test_exact_asset_bindings_and_episode_scene(self):
        planned=[{"id":"test","required_assets":["wool","wood"],"audio_mode":"ambient","seconds":4,"evidence_label":"Illustrative"}]
        active={"test":{"scene":"scenes/test.tscn","audio_mode":"ambient","asset_bindings":{"wool":["assets/wool.png"],"wood":["assets/wood.obj"]}}}
        entries={"scenes/test.tscn":(None,{"role":"scene","sha256":"1"*64}),"assets/wool.png":(None,{"role":"material","sha256":"2"*64}),"assets/wood.obj":(None,{"role":"prop","sha256":"3"*64})}
        self.assertTrue(film_readiness.audit_shots(planned,active,entries)[0]["ready_for_candidate"])
        active["test"]["asset_bindings"]["wood"]=["assets/missing.obj"]
        row=film_readiness.audit_shots(planned,active,entries)[0]
        self.assertFalse(row["ready_for_candidate"]);self.assertEqual(row["missing_assets"],["wood"])
        active["test"]["asset_bindings"]["wood"]=["scenes/test.tscn"]
        self.assertFalse(film_readiness.audit_shots(planned,active,entries)[0]["ready_for_candidate"])
        active["test"]["asset_bindings"]["wood"]=["assets/wood.obj"]
        active["test"]["scene"]="shared/pack/scenes/test.tscn"
        self.assertFalse(film_readiness.audit_shots(planned,active,entries)[0]["ready_for_candidate"])
        active["test"]["scene"]="scenes/test.tscn";active["test"]["audio_mode"]="narrated";active["test"]["text"]="Nonempty"
        self.assertFalse(film_readiness.audit_shots(planned,active,entries)[0]["ready_for_candidate"])
    def test_current_inventory_no_false_progress(self):
        r=film_readiness.inspect(studio.episode_folder("009-teutoburg-forest"))
        self.assertEqual(r["ready_candidate_shots"],0)
        self.assertEqual(r["ready_candidate_frames"],0)
        self.assertGreater(r["missing_requirement_bindings"],0)
        self.assertFalse(r["publication_approved"])
