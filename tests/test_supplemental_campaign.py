import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import supplemental_campaign as s

class SupplementalCampaignTests(unittest.TestCase):
    def test_stage_reuses_and_rejects_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"out";root.mkdir();scratch=Path(d)/"scratch";scratch.mkdir()
            calls=[]
            def action(local):
                calls.append(1);local.mkdir();(local/"asset.bin").write_bytes(b"verified bytes")
            dest=s.stage(root,scratch,"one","key",action)
            self.assertEqual(s.stage(root,scratch,"one","key",action),dest)
            self.assertEqual(calls,[1])
            (dest/"asset.bin").write_bytes(b"changed")
            with self.assertRaises(ValueError):s.stage(root,scratch,"one","key",action)
    def test_failed_stage_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"out";root.mkdir();scratch=Path(d)/"scratch";scratch.mkdir()
            local=scratch/"one";local.mkdir();(local/"failure.log").write_text("old")
            def action(path):path.mkdir();(path/"asset.bin").write_bytes(b"new")
            s.stage(root,scratch,"one","key",action)
            self.assertEqual((root/"recovery/one-local-0001/failure.log").read_text(),"old")

    def test_stage_inventory_rejects_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"out";root.mkdir()
            source=Path(d)/"source";source.write_bytes(b"immutable")
            (root/"alias").symlink_to(source)
            with self.assertRaises(ValueError):s.inventory(root)
    def test_nested_receipt_is_inventoried(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            sub=root/"nested";sub.mkdir()
            (sub/"stage-complete.json").write_bytes(b"nested proof")
            self.assertIn("nested/stage-complete.json",s.inventory(root))

    def test_recovery_excludes_rebuildable_import_cache(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"out";root.mkdir();scratch=Path(d)/"scratch";scratch.mkdir()
            local=scratch/"one";local.mkdir();(local/"native.log").write_text("failed native render")
            cache=local/"project"/".godot";cache.mkdir(parents=True);(cache/"cache.bin").write_bytes(b"cache")
            def action(path):path.mkdir();(path/"new.txt").write_text("new")
            s.stage(root,scratch,"one","key",action)
            archived=root/"recovery"/"one-local-0001"
            self.assertEqual((archived/"native.log").read_text(),"failed native render")
            self.assertFalse((archived/"project"/".godot").exists())
