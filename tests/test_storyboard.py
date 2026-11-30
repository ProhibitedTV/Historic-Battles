import sys,unittest,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import storyboard,studio
class StoryboardTests(unittest.TestCase):
    def test_evidence(self):
        folder=studio.episode_folder("009-teutoburg-forest");d=studio.read(folder/"research"/"storyboard.json")
        self.assertEqual(storyboard.validate(d,folder.name)["shots"],24)
        self.assertEqual(storyboard.validate(d,folder.name)["target_seconds"],440)
        self.assertEqual(storyboard.validate(d,folder.name)["frames"],13200)
        bad=copy.deepcopy(d);bad["chapters"][0]["shots"][0]["seconds"]+=1
        with self.assertRaises(ValueError):storyboard.validate(bad,folder.name)
        d["chapters"][0]["shots"][0]["sources"]=["not-a-source"]
        with self.assertRaises(ValueError):storyboard.validate(d,folder.name)
