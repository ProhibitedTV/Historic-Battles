import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import editorial_campaign as c
import studio,produce
class EditorialCampaignTests(unittest.TestCase):
    def test_frozen_hash_reuse_and_mutation(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);clip=root/"preview.mp4";clip.write_bytes(b"frozen")
            sha=studio.digest(clip)
            produce.write_json(root/"plan.json",{"revision":c.FROZEN})
            produce.write_json(root/"complete.json",{"state":"complete-candidate","files":{"preview.mp4":sha},"publication_approved":False})
            with patch.object(c,"PREVIEW_SHA",sha):
                self.assertEqual(c.frozen_receipt(root),studio.digest(root/"complete.json"))
                clip.write_bytes(b"changed")
                with self.assertRaises(ValueError):c.frozen_receipt(root)
    def test_candidate_config_does_not_modify_source(self):
        with tempfile.TemporaryDirectory() as td:
            config=Path(td)/"config.json"
            original={"windows_godot":"/old/engine.exe","godot":"/old/bridge.py"}
            produce.write_json(config,original)
            result=c.stage_config(config,"a"*40)
            self.assertEqual(studio.read(config),original)
            self.assertEqual(result["windows_godot"],original["windows_godot"])
            self.assertEqual(result["godot"],str(studio.ROOT/"tools/godot_wsl_bridge.py"))
