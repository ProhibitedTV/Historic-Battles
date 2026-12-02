import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import structure_evidence,studio
class StructureEvidenceTests(unittest.TestCase):
    def test_held_structures_and_unlisted_assets(self):
        folder=studio.episode_folder("009-teutoburg-forest")
        p=structure_evidence.load(folder)
        self.assertEqual(p["policy"]["approved_event_structures"],[])
        for ident in ("generic-post-built-house","regional-settlement-buildings","oberesch-linear-structures","unknown"):
            with self.assertRaises(ValueError):structure_evidence.require_event_structure(folder,ident)
