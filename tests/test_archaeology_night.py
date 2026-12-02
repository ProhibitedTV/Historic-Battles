import importlib.util,json,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("archaeology_night",ROOT/"tools/archaeology_night.py")
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
class ArchaeologyNightTests(unittest.TestCase):
    def test_measured_record_identity(self):
        records=json.loads((a.RESEARCH/"measured-art-inputs.json").read_text(encoding="utf-8"))["records"]
        textiles=[r for r in records if r["id"].startswith("textile-")]
        self.assertEqual(len(textiles),2)
        self.assertEqual({r["yarn_diameter_mm"] for r in textiles},{.7,.8})
        for r in textiles:
            for axis in ("warp","weft"):
                lo,hi=r[axis+"_pitch_mm"]
                self.assertGreater(lo,0);self.assertGreaterEqual(hi,lo)
    def test_shader_parameter_type(self):
        scene=(ROOT/"engine/art/domestic/post_built_house/post_built_house.tscn").read_text()
        self.assertEqual(scene.count("shader_parameter/base_color = Vector3("),4)
        self.assertNotIn("shader_parameter/base_color = Color(",scene)

    def test_domestic_scene_numeric_literals(self):
        import re
        for path in (ROOT/"engine/art/domestic").rglob("*.tscn"):
            for line in path.read_text().splitlines():
                if "=" not in line or line.lstrip().startswith("["):continue
                value=line.split("=",1)[1]
                self.assertIsNone(re.search(r"(?<![\w.])[-+]?\.[0-9]",value),str(path)+": "+line)
        self.assertTrue((ROOT/"tools/archaeology_review.gd").is_file())
        self.assertFalse((ROOT/"engine/archaeology_review.gd").exists())

    def test_stage_windows_byte_copy_without_metadata(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);source=root/"src";source.mkdir()
            (source/"nested").mkdir();(source/"nested"/"map.png").write_bytes(b"sample bytes")
            (source/"scene.tscn").write_bytes(b"scene")
            dest=root/"missing-parent"/"dest"
            with patch.object(a.shutil,"copystat",side_effect=PermissionError("DrvFS metadata denied")), patch.object(a.shutil,"copy2",side_effect=PermissionError("DrvFS metadata denied")):
                a.stage_bytes(source,dest)
            self.assertEqual(a.digest(dest/"nested"/"map.png"),a.digest(source/"nested"/"map.png"))
            self.assertEqual((dest/"scene.tscn").read_bytes(),b"scene")
            with self.assertRaises(FileExistsError):a.stage_bytes(source,dest)
    def test_stage_rejects_symlink(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);source=root/"src";source.mkdir()
            (root/"outside").write_bytes(b"outside")
            (source/"link").symlink_to(root/"outside")
            with self.assertRaises(ValueError):a.stage_bytes(source,root/"dest")

    def test_sealed_attempt_recovery(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);plan={"revision":"test"}
            a.write(root/"status.json",{"state":"complete-candidate","native_reviews":4})
            (root/"native.png").write_bytes(b"render")
            a.write(root/"complete.json",{"plan":plan,"files":a.inventory(root),"publication_approved":False})
            self.assertTrue(a.reusable_attempt(root,plan))
            self.assertFalse(a.reusable_attempt(root,{"revision":"changed"}))
            (root/"native.png").write_bytes(b"bad")
            self.assertFalse(a.reusable_attempt(root,plan))
