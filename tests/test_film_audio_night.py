import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import film_audio_night as night,studio
class AudioNightTests(unittest.TestCase):
    def test_full_draft_without_models(self):
        folder=studio.episode_folder("009-teutoburg-forest")
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)
            report=night.prepare(folder,out)
            self.assertEqual(report["storyboard"]["shots"],26)
            self.assertEqual(report["storyboard"]["target_seconds"],985)
            self.assertEqual(report["cast_population"],38720)
            self.assertEqual(report["english_voice_orders"],18)
            self.assertEqual(len(report["ancient_language_pending"]),10)
            self.assertEqual(report["full_film_readiness"]["status"],"blocked-full-film")
            self.assertTrue(report["score_coverage"]["covered"])
            self.assertFalse(report["publication_approved"])
            self.assertTrue((out/"editorial"/"dialogue-orders.json").is_file())
            self.assertTrue((out/"editorial"/"film-clock.json").is_file())
            self.assertFalse((out/"voice").exists())
    def test_launch_requires_explicit_confirmation(self):
        folder=studio.episode_folder("009-teutoburg-forest")
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):night.run(folder,Path(tmp),None,True,False)
