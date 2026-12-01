import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import foley_candidates as f,studio
class FoleyTests(unittest.TestCase):
    def test_editorial_binding(self):
        root=studio.episode_folder("009-teutoburg-forest")
        p=studio.read(root/"audio/sound-design.json");s=studio.read(root/"research/film-storyboard.json")
        self.assertEqual(f.verify_plan(p,s),{"shots":26,"seconds":985,"samples":47280000})
        changed=copy.deepcopy(p);changed["shots"][0]["bed"].append("rain")
        with self.assertRaises(ValueError):f.verify_plan(changed,s)
        changed=copy.deepcopy(p);changed["shots"][0]["seconds"]+=1
        with self.assertRaises(ValueError):f.verify_plan(changed,s)
    def test_material_cues(self):
        a=f.synth("footstep")
        self.assertEqual(a,f.synth("footstep"))
        self.assertEqual(len(a),120000)
        self.assertNotEqual(a[::2],a[1::2])
        self.assertLess(f.metrics(a)["peak_dbfs"],-2)
        self.assertNotEqual(a,f.synth("wood"))
