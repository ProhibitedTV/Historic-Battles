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
