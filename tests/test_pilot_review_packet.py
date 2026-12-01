import sys,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import pilot_review_packet as p,studio,produce,production_quality
class PilotReviewPacketTests(unittest.TestCase):
    def test_exact_packet_and_corruption_rejection(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);work=root/"film";work.mkdir()
            for n in ("plan.json",*p.DELIVERY):
                (work/n).write_bytes(b"fixture")
            shot=work/"studies"/"one";shot.mkdir(parents=True)
            for n in ("survey-study.mp4","acceptance.json","review-sheet.png"):(shot/n).write_bytes(b"fixture")
            receipt={"policy":production_quality.POLICY}
            row={"id":"one","frames":24,"visual_acceptance":receipt,"video_sha256":studio.digest(shot/"survey-study.mp4")}
            plan=studio.digest(work/"plan.json")
            produce.write_json(work/"acceptance.json",{"status":"technical-pilot-pass","publication_approved":False,"visual_policy":production_quality.POLICY,"plan_sha256":plan,"video_sha256":studio.digest(work/"film.mp4"),"resolution":[1920,1080],"frames":24,"shots":[row]})
            produce.write_json(work/"complete.json",{"state":"complete-candidate","publication_approved":False,"plan_sha256":plan,"files":{n:studio.digest(work/n) for n in p.DELIVERY}})
            with patch.object(production_quality,"verify",return_value=receipt):
                result=p.build(work,root/"review.zip")
                self.assertFalse(result["publication_approved"])
                with zipfile.ZipFile(root/"review.zip") as z:
                    self.assertNotIn("film.mp4",z.namelist())
                    self.assertIn("studies/one/review-sheet.png",z.namelist())
                    self.assertIn("review-packet.json",z.namelist())
                with self.assertRaises(ValueError):p.build(work,root/"review.zip")
                (work/"captions.srt").write_text("changed")
                with self.assertRaisesRegex(ValueError,"Changed delivery"):p.build(work,root/"invalid.zip")
                self.assertFalse((root/"invalid.zip").exists())
