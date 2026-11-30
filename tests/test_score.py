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
