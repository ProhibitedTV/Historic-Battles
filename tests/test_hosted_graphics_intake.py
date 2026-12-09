import sys,unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import hosted_graphics_intake as h

class HostedGraphicsIntakeTests(unittest.TestCase):
    def test_exact_package_ids_and_counts(self):
        for digest,artifact,count in (
            ("ce580f56b654d7c252d3133747778bc0ca726aee6a9ef64d049234e158433e4d",15632540513,3000),
            ("75a34e8672edef61f48e93563ac45dbd8f406b09fefa961c8a3f087ba16d0343",15645921723,5400)):
            actual,frames=h.package_identity(digest)
            self.assertEqual(actual,artifact)
            self.assertEqual(sum(frames.values()),count)
            frames.clear()
            self.assertEqual(sum(h.package_identity(digest)[1].values()),count)
        with self.assertRaises(ValueError):h.package_identity("0"*64)

    def test_expanded_verification_checks_each_clip_and_rejects_changed_clock(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            manifest={"clips":{}}
            clock={"source_hashes":{"source":"exact"},"fps":30}
            for ident,frames in h.EXPANDED_FRAMES.items():
                folder=root/ident;folder.mkdir()
                receipt={"frames":frames,"resolution":[1920,1080],"source_hashes":clock["source_hashes"],
                         "visual_approved":False,"historical_approved":False,"publication_approved":False}
                (folder/"receipt.json").write_text(json.dumps(receipt))
                (folder/"picture.mp4").write_bytes(b"fixture")
                manifest["clips"][ident]={"path":ident+"/picture.mp4","receipt_path":ident+"/receipt.json"}
            (root/"media.json").write_text(json.dumps(manifest))
            with patch.object(h.studio,"digest",return_value=h.EXPANDED_MANIFEST_SHA256),patch.object(h.ea,"schedule",return_value={"candidate_frames":5400}),patch.object(h.ea,"check_clip") as check:
                result=h.verify(root,clock,"ffprobe")
                self.assertEqual(result["candidate_frames"],5400)
                self.assertEqual(check.call_count,5)
                self.assertFalse(result["publication_approved"])
                with self.assertRaises(ValueError):h.verify(root,{**clock,"source_hashes":{"source":"changed"}},"ffprobe")
                with patch.object(h.ea,"schedule",return_value={"candidate_frames":3000}):
                    with self.assertRaises(ValueError):h.verify(root,clock,"ffprobe")
