import sys, tempfile, unittest, json, shutil, wave
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import editorial_assembly as e
import editorial_clock, studio

class EditorialAssemblyTests(unittest.TestCase):
    def setUp(self):
        self.plan=editorial_clock.compile_plan(studio.episode_folder("009-teutoburg-forest"))
        self.manifest={"schema":1,"editorial_sha256":e.plan_key(self.plan),"clips":{}}
    def test_full_missing_clock(self):
        r=e.schedule(self.plan,self.manifest,Path.cwd())
        self.assertEqual((r["planned_shots"],r["frames"],r["candidate_frames"],r["missing_frames"]),(26,29550,0,29550))
        self.assertFalse(r["publication_approved"])
    def test_exact_candidate_identity_and_hash(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);clip=root/"clip.mp4";clip.write_bytes(b"fixture only")
            ident=self.plan["shots"][0]["shot"]
            entry={"shot":ident,"status":"unapproved-candidate","path":"clip.mp4","sha256":e.sha(clip)}
            receipt=root/"receipt.json";revision="a"*40
            receipt.write_text(json.dumps({"shot":ident,"source_revision":revision,"video_sha256":entry["sha256"],
                "frames":self.plan["shots"][0]["end_frame_exclusive"],"fps":30,"editorial_sha256":self.manifest["editorial_sha256"]}))
            entry.update(source_revision=revision,receipt_path=receipt.name,receipt_sha256=e.sha(receipt))
            self.manifest["clips"][ident]=entry
            r=e.schedule(self.plan,self.manifest,root)
            self.assertEqual(r["candidate_shots"],1)
            self.assertEqual(r["native_4k_approved_shots"],0)
            clip.write_bytes(b"changed")
            with self.assertRaises(ValueError):e.schedule(self.plan,self.manifest,root)
    def test_reject_unknown_and_stale_clock(self):
        self.manifest["clips"]["pilot-not-a-film-shot"]={}
        with self.assertRaises(ValueError):e.schedule(self.plan,self.manifest,Path.cwd())
        self.manifest["clips"]={};self.manifest["editorial_sha256"]="0"*64
        with self.assertRaises(ValueError):e.schedule(self.plan,self.manifest,Path.cwd())
    def test_reject_escape_and_falsely_approved(self):
        with tempfile.TemporaryDirectory() as d:
            ident=self.plan["shots"][0]["shot"]
            self.manifest["clips"][ident]={"shot":ident,"status":"approved","path":"../outside","sha256":"0"*64}
            with self.assertRaises(ValueError):e.schedule(self.plan,self.manifest,Path(d))
            self.manifest["clips"][ident]["status"]="unapproved-candidate"
            with self.assertRaises(ValueError):e.schedule(self.plan,self.manifest,Path(d))

if __name__=="__main__":unittest.main()
