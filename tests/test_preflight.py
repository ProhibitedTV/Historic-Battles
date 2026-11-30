import sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import preflight
class PreflightTests(unittest.TestCase):
    def test_smoke_no_model(self):
        args=SimpleNamespace(art_only=False,smoke=True,godot="godot",sdxl_revision=None)
        with patch("preflight.shutil.which",side_effect=lambda x:"/bin/"+x):
            result=preflight.inspect(args)
        self.assertEqual(result["snapshots"],{})
        self.assertEqual(set(result["binaries"]),{"godot","ffmpeg","ffprobe"})
    def test_missing_binary(self):
        args=SimpleNamespace(art_only=False,smoke=True,godot="godot",sdxl_revision=None)
        with patch("preflight.shutil.which",return_value=None),self.assertRaises(RuntimeError):
            preflight.inspect(args)
