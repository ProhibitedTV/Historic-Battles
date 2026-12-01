import sys,unittest,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import studio,storyboard,long_score
class LongFilmTests(unittest.TestCase):
    def test_feature_length_storyboard(self):
        f=studio.episode_folder("009-teutoburg-forest");d=studio.read(f/"research"/"film-storyboard.json")
        original=copy.deepcopy(d["chapters"][0]);d["chapters"]=[]
        for i in range(30):
            c=copy.deepcopy(original);c["id"]="chapter-"+str(i)
            for j,s in enumerate(c["shots"]):s["id"]=f"shot-{i}-{j}"
            d["chapters"].append(c)
        total=sum(c["target_seconds"] for c in d["chapters"]);d["delivery"]["frame_budget"]=total*30
        self.assertGreater(total,3600);self.assertEqual(storyboard.validate(d,f.name)["frames"],total*30)
    def test_chapter_over_ten_minutes(self):
        f=studio.episode_folder("009-teutoburg-forest");d=studio.read(f/"research"/"film-storyboard.json");c=d["chapters"][0];base=c["shots"][0]
        for i in range(6):
            s=copy.deepcopy(base);s["id"]="extra-"+str(i);s["seconds"]=120;c["shots"].append(s)
        c["target_seconds"]+=720;d["delivery"]["frame_budget"]+=720*30
        self.assertGreater(c["target_seconds"],600);storyboard.validate(d,f.name)
    def test_score_coverage(self):
        cues=[{"id":f"cue-{i}","seconds":180} for i in range(25)]
        self.assertTrue(long_score.coverage(cues,4200)["covered"])
        self.assertEqual(long_score.coverage(cues,5000)["deficit_seconds"],500)
        with self.assertRaises(ValueError):long_score.coverage(cues+cues,4200)
