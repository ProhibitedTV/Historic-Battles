import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import finish_queue,film_readiness,studio
class FinishQueueTests(unittest.TestCase):
    def test_actual_plan(self):
        r=film_readiness.inspect(studio.episode_folder("009-teutoburg-forest"))
        q=finish_queue.prioritize(r)
        self.assertEqual(q["ready_candidate_seconds"],0)
        self.assertEqual(len(q["shot_queue"]),26)
        a={x["requirement"]:x for x in q["asset_queue"]}
        self.assertEqual(a["survey-terrain"]["dependent_seconds"],190)
        self.assertEqual(a["source-graphics"]["dependent_seconds"],175)
        self.assertEqual(a["survey-terrain"]["potential_candidate_ready_seconds"],0)
        self.assertFalse(q["publication_approved"])
    def test_only_last_binding_unlocks_shot(self):
        def row(id,seconds,assets,blockers):
            return {"id":id,"planned_seconds":seconds,"missing_assets":assets,"blockers":blockers,"ready_for_candidate":not blockers}
        report={"episode":"test","storyboard_sha256":"a","episode_sha256":"b","manifest_sha256":"c",
                "planned_shots":4,"target_seconds":100,"ready_candidate_shots":1,"ready_candidate_seconds":10,
                "shots":[row("a",20,["wool"],["missing-approved-asset-bindings"]),row("b",30,["wool","wood"],["missing-approved-asset-bindings"]),
                         row("c",40,["wood"],["missing-approved-asset-bindings","missing-approved-episode-scene"]),row("d",10,[],[])]}
        q=finish_queue.prioritize(report)
        self.assertEqual([x["requirement"] for x in q["asset_queue"]],["wool","wood"])
        self.assertEqual(q["asset_queue"][0]["potential_candidate_ready_seconds"],20)
        self.assertEqual(q["asset_queue"][1]["dependent_seconds"],70)
        self.assertEqual(q["asset_queue"][1]["potential_candidate_ready_seconds"],0)
        self.assertEqual(q["ready_candidate_seconds"],10)
