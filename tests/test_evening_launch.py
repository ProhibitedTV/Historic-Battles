import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import evening_launch as e
class EveningLaunchTests(unittest.TestCase):
    def test_paths_and_film_only(self):
        p=e.paths(Path("/mnt/c/checkout/Historic-Battles"),Path("/mnt/z/Historic-Battles/Production"))
        self.assertEqual(p["config"].name,"film-local-verified.json")
        self.assertEqual(p["audio"].name,"teutoburg-editorial-night-002")
        self.assertEqual(p["forest"].parent.name,"woodland-v3-review-001")
        c=e.film_command(Path("/frozen"),p)
        self.assertIn("--film-only",c)
        self.assertIn(e.FROZEN,c)
        self.assertNotIn("--acquire-human",c)
        self.assertNotIn("--max-count",c)
    def test_missing_source_fails(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaisesRegex(ValueError,"Missing recorded config"):
                e.validate_paths(e.paths(Path(t)/"repo",Path(t)/"prod"))
