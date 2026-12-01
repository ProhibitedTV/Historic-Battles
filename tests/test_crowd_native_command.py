import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import neutral_crowd_fixture as c
class CrowdNativeCommandTests(unittest.TestCase):
    def test_direct_windows_paths(self):
        with patch.object(c.os,"name","posix"),patch("godot_wsl_bridge.windows_path",side_effect=lambda p:"WIN:"+p):
            self.assertEqual(c.native_command("/mnt/c/godot.exe","--path","/mnt/c/project","--write-movie","/mnt/c/frames/frame.png","res://fixture.tscn"),["/mnt/c/godot.exe","--path","WIN:/mnt/c/project","--write-movie","WIN:/mnt/c/frames/frame.png","res://fixture.tscn"])
    def test_configured_bridge_unchanged(self):
        self.assertEqual(c.native_command("/repo/tools/godot_wsl_bridge.py","--path","/mnt/c/project"),["/repo/tools/godot_wsl_bridge.py","--path","/mnt/c/project"])
