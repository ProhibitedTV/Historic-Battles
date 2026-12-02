import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import character_art_lane as c
class CharacterArtLaneTests(unittest.TestCase):
    def test_missing_source_does_not_download(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            with patch.object(c.source_human,"acquire") as human,patch.object(c.source_eyes,"acquire") as eyes:
                with self.assertRaises(ValueError):c.source_plan(root/"human",root/"eyes","blender")
                human.assert_not_called();eyes.assert_not_called()
