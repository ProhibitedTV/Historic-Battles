"""Native FFmpeg fixture; synthetic media is never a historical scene."""
import io, json, shutil, subprocess, sys, tempfile, unittest, wave
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import editorial_assembly as e
import editorial_caption_delivery as captions
import editorial_picture_audit as picture_audit

class NativeEditorialFixture(unittest.TestCase):
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
    def test_caption_delivery_preserves_encoded_picture_and_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            review=root/"review"
            review.mkdir()
            source=review/"editorial-review.mp4"
            e.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","testsrc2=s=1920x1080:r=30",
                   "-f","lavfi","-i","sine=frequency=440:sample_rate=48000","-t","0.6",
                   "-c:v","libx264","-threads","2","-pix_fmt","yuv420p","-c:a","aac",source])
            clock={"frames":18,"fps":30,"source_hashes":{"audio/score.json":"a"*64}}
            report={"editorial_sha256":e.plan_key(clock),"frames":18,"fps":30,"resolution":[1920,1080],
                    "narration_sha256":"b"*64,"video_sha256":e.sha(source),"publication_approved":False}
            (review/"editorial-report.json").write_text(json.dumps(report))
            audio=root/"audio"
            (audio/"editorial").mkdir(parents=True)
            (audio/captions.CLOCK).write_text(json.dumps(clock))
            srt=audio/captions.SRT
            srt.write_text("1\n00:00:00,067 --> 00:00:00,215\nForest and evidence\n\n"
                           "2\n00:00:00,248 --> 00:00:00,545\nKalkriese\nDraft narration\n",encoding="utf-8")
            seal={"status":"full-draft-audio-candidates","publication_approved":False,
                  "files":{captions.CLOCK:e.sha(audio/captions.CLOCK),captions.SRT:e.sha(srt),captions.VOICE:"b"*64}}
            (audio/"audio-night-complete.json").write_text(json.dumps(seal))

            out=root/"captioned"
            result=captions.publish(review,audio,out,clock)
            self.assertEqual(result["subtitle_cues"],2)
            self.assertEqual(result["source_video_sha256"],e.sha(source))
            self.assertEqual(e.sha(out/"draft-en.srt"),e.sha(srt))
            self.assertEqual(len(result["packet_sha256"]),2)
            self.assertFalse(result["publication_approved"])
            srt.write_text("different caption bytes")
            with self.assertRaisesRegex(ValueError,"Sealed audio-night file changed"):
                captions.publish(review,audio,root/"tampered",clock)
            self.assertFalse((root/"tampered").exists())

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_mux_and_targeted_segment_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);cache=root/"cache";clip=root/"candidate.mp4"
            e.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","testsrc2=size=1920x1080:rate=30",
                   "-frames:v","6","-c:v","libx264","-threads","2","-pix_fmt","yuv420p",clip])
            plan={"episode":"fixture","fps":30,"frames":12,"shots":[
                {"shot":"sample","chapter":"one","start_frame":0,"end_frame_exclusive":6,"evidence_label":"Synthetic fixture"},
                {"shot":"missing","chapter":"two","start_frame":6,"end_frame_exclusive":12,"evidence_label":"Missing fixture"}]}
            key=e.plan_key(plan);revision="a"*40;receipt=root/"source.json"
            receipt.write_text(json.dumps({"shot":"sample","source_revision":revision,"video_sha256":e.sha(clip),
                "frames":6,"fps":30,"editorial_sha256":key}))
            voice=root/"voice.wav"
            with wave.open(str(voice),"wb") as f:
                f.setparams((1,2,48000,0,"NONE","not compressed"))
                f.writeframes((b"\x00\x10\x00\xf0")*9600)
            m={"schema":1,"editorial_sha256":key,"clips":{"sample":{"shot":"sample","status":"unapproved-candidate",
                "path":clip.name,"sha256":e.sha(clip),"source_revision":revision,"receipt_path":receipt.name,
                "receipt_sha256":e.sha(receipt)}},"narration":{"path":voice.name,"sha256":e.sha(voice)}}
            report=e.schedule(plan,m,root)
            self.assertEqual(report["candidate_frames"],6)
            with patch.object(e.shutil,"disk_usage",return_value=shutil._ntuple_diskusage(30*1024**3,0,30*1024**3)):
                first=e.assemble(report,m,root,root/"first","ffmpeg","ffprobe",cache)
                self.assertEqual([s["reused"] for s in first["segments"]],[False,False])
                encoded=root/"first"/"editorial-review.mp4"
                grayscale=subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(encoded),
                    "-map","0:v:0","-vf","scale=160:90:flags=area","-fps_mode","passthrough",
                    "-pix_fmt","gray","-f","rawvideo","-"])
                audit,_=picture_audit.inspect(io.BytesIO(grayscale),report)
                self.assertEqual(audit[0]["gray_plate_frames"],0)
                self.assertEqual(audit[1]["gray_plate_frames"],6)
                self.assertGreater(audit[1]["min_luma_stddev"],9)
                second=e.assemble(report,m,root,root/"second","ffmpeg","ffprobe",cache)
                self.assertEqual([s["reused"] for s in second["segments"]],[True,True])
                self.assertEqual(first["video_sha256"],second["video_sha256"])
                broken=cache/first["segments"][0]["key"]/"segment.mp4"
                broken.write_bytes(b"corrupted")
                third=e.assemble(report,m,root,root/"third","ffmpeg","ffprobe",cache)
                self.assertEqual([s["reused"] for s in third["segments"]],[False,True])
                self.assertEqual(first["video_sha256"],third["video_sha256"])
                self.assertEqual(len(list((cache/"recovery").iterdir())),1)
                self.assertFalse(third["publication_approved"])
                # Native stereo delivery with the same video segment cache.
                stereo=root/"mix.wav"
                with wave.open(str(stereo),"wb") as f:
                    f.setparams((2,2,48000,0,"NONE","not compressed"))
                    f.writeframes(b"\x00\x10\x00\xf0"*19200)
                rec=root/"mix.json"
                rec.write_text(json.dumps({"editorial_sha256":key,"narration_sha256":e.sha(voice),
                    "mix_sha256":e.sha(stereo),"score_sha256":"b"*64,"samples":19200,"channels":2,"publication_approved":False}))
                m["mix"]={"path":stereo.name,"sha256":e.sha(stereo),"receipt_path":rec.name,"receipt_sha256":e.sha(rec)}
                fourth=e.assemble(report,m,root,root/"stereo","ffmpeg","ffprobe",cache)
                self.assertEqual([s["reused"] for s in fourth["segments"]],[True,True])
                self.assertEqual(fourth["audio"],"draft-stereo-narration-and-score")
                self.assertEqual(fourth["mix_sha256"],e.sha(stereo))
                stereo.write_bytes(b"bad")
                with self.assertRaises(ValueError):e.assemble(report,m,root,root/"bad","ffmpeg","ffprobe",cache)
