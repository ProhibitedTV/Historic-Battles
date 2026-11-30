import sys,unittest,copy,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import storyboard,studio
class FilmStoryboardTests(unittest.TestCase):
    def test_film(self):
        folder=studio.episode_folder("009-teutoburg-forest");d=studio.read(folder/"research"/"film-storyboard.json")
        report=storyboard.validate(d,folder.name)
        self.assertEqual(report["target_seconds"],985)
        self.assertEqual(report["shots"],26)
        self.assertEqual(report["frames"],29550)
        with tempfile.TemporaryDirectory() as t:
            storyboard.export(folder,Path(t),True)
            ledger=studio.read(Path(t)/"storyboard-ledger.json")
            self.assertEqual(ledger["timeline"][-1]["end_frame_exclusive"],report["frames"])
            self.assertTrue(all(a["end_frame_exclusive"]==b["start_frame"] for a,b in zip(ledger["timeline"],ledger["timeline"][1:])))
