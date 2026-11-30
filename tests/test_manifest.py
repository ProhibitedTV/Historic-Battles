import importlib.util,sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
spec=importlib.util.spec_from_file_location("produce",Path(__file__).resolve().parents[1]/"tools"/"produce.py")
produce=importlib.util.module_from_spec(spec)
spec.loader.exec_module(produce)
class ManifestTests(unittest.TestCase):
    def test_episode(self):
        self.assertEqual(len(produce.episodes()["009-teutoburg-forest"]["shots"]),5)
    def test_subtitle(self):
        self.assertEqual(produce.timestamp(3661.001),"01:01:01,001")
    def test_fingerprint(self):
        self.assertEqual(produce.fingerprint({"a":1,"b":2}),produce.fingerprint({"b":2,"a":1}))
if __name__=="__main__":
    unittest.main()
