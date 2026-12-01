import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import godot_wsl_bridge
class WSLBridgeTests(unittest.TestCase):
    def test_only_filesystem_arguments(self):
        args=["--path","/mnt/z/project","--write-movie","/mnt/z/project/frames/frame.png","--","res://scenes/survey.tscn","5","308"]
        self.assertEqual(godot_wsl_bridge.translated(args,lambda p:"WINDOWS:"+p),["--path","WINDOWS:/mnt/z/project","--write-movie","WINDOWS:/mnt/z/project/frames/frame.png","--","res://scenes/survey.tscn","5","308"])
    def test_version_unchanged(self):
        self.assertEqual(godot_wsl_bridge.translated(["--version"],lambda p:None),["--version"])
