import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import score,studio
class ScoreTests(unittest.TestCase):
    def test_briefs(self):
        for ident in ("009-teutoburg-forest","052-alesia","312-milvian-bridge","378-adrianople"):
            brief=score.read_brief(studio.episode_folder(ident))
            self.assertEqual(brief["target_lufs"],-32)
            self.assertEqual(brief["episode"],ident)

    def test_period_policy_and_prompt(self):
        brief=score.read_brief(studio.episode_folder("009-teutoburg-forest"))
        policy=score.historical_policy(brief)
        self.assertEqual(len(policy["required_checks"]),5)
        for cue in brief["cues"]:
            self.assertEqual(cue["key"],"")
            prompt=score.generation_direction(brief,cue)
            self.assertIn("Only this instrumental palette:",prompt)
            self.assertIn("functional major/minor chord progressions",prompt)
            self.assertIn("modern orchestra",prompt)
    def test_period_review_fails_closed(self):
        brief=score.read_brief(studio.episode_folder("009-teutoburg-forest"))
        checks={k:True for k in score.historical_policy(brief)["required_checks"]}
        review={"brief_sha256":"brief","sha256":"audio","reviewer":"listener","checks":checks,"notes":"Listened to all four suites; timbre and harmony reviewed."}
        score.verify_historical_review(brief,review,"brief","audio","listener")
        for invalid in (None,{**review,"sha256":"old"},{**review,"brief_sha256":"old"},{**review,"reviewer":"other"},{**review,"notes":""},{**review,"checks":{**checks,"period_palette_plausible":False}},{**review,"checks":{}}):
            with self.assertRaises(ValueError):
                score.verify_historical_review(brief,invalid,"brief","audio","listener")
        self.assertIsNone(score.historical_policy(score.read_brief(studio.episode_folder("052-alesia"))))
