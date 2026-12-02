import sys,tempfile,unittest,wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import editorial_clock as clock,studio,produce,screenplay

class EditorialClockTests(unittest.TestCase):
    def setUp(self):
        self.folder=studio.episode_folder("009-teutoburg-forest")
        self.plan=clock.compile_plan(self.folder)
    def test_clock_and_order(self):
        p=self.plan
        self.assertEqual(p["frames"],29550)
        self.assertEqual(p["samples"],47280000)
        self.assertEqual(len(p["shots"]),26)
        self.assertTrue(all(s["editorial_action"] and s["story_intent"] for s in p["shots"]))
        self.assertEqual(p["shots"][0]["start_sample"],0)
        self.assertEqual(p["shots"][-1]["end_sample_exclusive"],p["samples"])
        self.assertTrue(all(a["end_sample_exclusive"]==b["start_sample"] for a,b in zip(p["shots"],p["shots"][1:])))
        counts={j["id"]:clock.RATE for s in p["shots"] for j in s["dialogue"] if j["language"]=="en"}
        rows=clock.place(p,counts)
        self.assertEqual(len(rows),28)
        self.assertEqual(sum(r["status"]=="silent-ancient-reserve" for r in rows),10)
        self.assertTrue(all(a["end_sample_exclusive"]<=b["start_sample"] for a,b in zip(rows,rows[1:])))
        for r in rows:
            s=next(s for s in p["shots"] if s["shot"]==r["shot"])
            self.assertGreaterEqual(r["start_sample"],s["start_sample"])
            self.assertLessEqual(r["end_sample_exclusive"],s["end_sample_exclusive"])
        counts[next(iter(counts))]=100*clock.RATE
        with self.assertRaisesRegex(ValueError,"overflows"):clock.place(p,counts)
        counts.pop(next(iter(counts)))
        with self.assertRaises(ValueError):clock.place(p,counts)
    def test_sealed_score_only_revision(self):
        import copy
        old=copy.deepcopy(self.plan)
        old["source_hashes"]["audio/score.json"]="a"*64
        receipt=clock.verify_sealed_audio_clock(old,self.plan)
        self.assertTrue(receipt["score_brief_changed"])
        self.assertEqual(receipt["sealed_score_brief_sha256"],"a"*64)
        self.assertFalse(receipt["publication_approved"])
        for mutate in (lambda x:x["shots"][0].update(end_frame_exclusive=1),
                       lambda x:x["source_hashes"].update({"research/screenplay.json":"b"*64}),
                       lambda x:x["score_orders"][0].update(requested_seconds=1)):
            wrong=copy.deepcopy(old);mutate(wrong)
            with self.assertRaisesRegex(ValueError,"another editorial clock"):
                clock.verify_sealed_audio_clock(wrong,self.plan)
    def test_score_mapping(self):
        p=self.plan
        takes=[{"id":c["id"],"seconds":c["requested_seconds"],"sha256":"fixture"} for c in p["score_orders"]]
        m={"status":"candidate","plan":{"takes":takes},"seconds":1020,"sha256":"fixture"}
        result=clock.score_map(p,m)
        for s,r in zip(p["shots"],result["shots"]):
            self.assertEqual(sum(c["end_sample_exclusive"]-c["start_sample"] for c in r["cues"]),s["end_sample_exclusive"]-s["start_sample"])
        self.assertFalse(result["picture_locked"])
        m["seconds"]=1
        with self.assertRaises(ValueError):clock.score_map(p,m)
    def test_fallback(self):
        cues=clock.fallback_cues("word "*50,100,10000)
        self.assertEqual(cues[0][0],100)
        self.assertEqual(cues[-1][1],10000)
        self.assertTrue(all(len(t.splitlines())<=2 for _,_,t in cues))
    def test_silence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"silence.wav"
            with wave.open(str(path),"wb") as f:
                f.setparams((1,2,clock.RATE,0,"NONE","not compressed"))
                clock.write_silence(f,clock.RATE+17)
            with wave.open(str(path),"rb") as f:
                self.assertEqual(f.getnframes(),clock.RATE+17)
                self.assertEqual(set(f.readframes(f.getnframes())),{0})

    def test_measured_voice_bed_and_caption_integration(self):
        # Synthetic PCM only: verify real file and sample placement, not TTS quality.
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);voice=root/"voice";audio=voice/"audio";audio.mkdir(parents=True)
            jobs=screenplay.validate(studio.read(self.folder/"research"/"screenplay.json"),
                studio.read(self.folder/"research"/"film-storyboard.json"),self.folder.name)
            records={}
            for j in jobs:
                if j["language"]!="en":continue
                path=audio/(j["id"]+".wav")
                with wave.open(str(path),"wb") as f:
                    f.setparams((1,2,clock.RATE,0,"NONE","not compressed"))
                    f.writeframes(b"\x01\x00"*clock.RATE)
                records[j["id"]]={"sha256":studio.digest(path),"similarity":1.0,
                    "words":[{"word":"fixture","start":0.0,"end":1.0}]}
            produce.write_json(voice/"asr.json",{"shots":records})
            out=root/"editorial"
            result=clock.render_voice(self.folder,self.plan,voice,out)
            self.assertEqual(result["samples"],self.plan["samples"])
            self.assertFalse(result["picture_locked"])
            with wave.open(str(out/"narration.wav"),"rb") as f:
                self.assertEqual(f.getnframes(),self.plan["samples"])
                self.assertEqual(f.readframes(1),b"\0\0")
                for row in result["placements"]:
                    f.setpos(row["start_sample"])
                    self.assertEqual(f.readframes(1),b"\x01\x00" if row["language"]=="en" else b"\0\0")
            self.assertTrue((out/"draft-en.srt").read_text().strip())
            self.assertEqual(result["files"]["draft-en.srt"],studio.digest(out/"draft-en.srt"))
            self.assertTrue(all(r.get("caption_timing")=="estimated-within-measured-line"
                for r in result["placements"] if r["language"]=="en"))
