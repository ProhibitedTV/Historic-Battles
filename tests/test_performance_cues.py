import sys,tempfile,unittest,wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import performance_cues as perf,editorial_clock as clock,studio

class PerformanceCueTests(unittest.TestCase):
    def test_real_orders(self):
        folder=studio.episode_folder("009-teutoburg-forest")
        plan=clock.compile_plan(folder)
        orders=perf.orders(folder,plan)
        lines=[j for s in orders["shots"] for j in s["performance_orders"]]
        self.assertEqual(len(lines),28)
        self.assertEqual(sum(j["delivery"]=="offscreen-narration" for j in lines),18)
        self.assertEqual(sum(j["facial_animation"]=="blocked" for j in lines),10)
        self.assertTrue(all(j["actor_binding"] is None for j in lines))

    def test_exact_frame_overlap_and_silence(self):
        plan={"episode":"fixture","frames":3,"samples":4800,"fps":30,"samples_per_frame":1600,"sample_rate":48000}
        performance={"frames":3,"shots":[{"shot":"s","start_frame":0,"end_frame_exclusive":3,
            "performance_orders":[{"id":"a","speaker_role":"narrator","language":"en","delivery":"offscreen-narration"},
                {"id":"b","speaker_role":"reader","language":"la-x-classical","delivery":"reviewed-recording-required"}]}]}
        voice={"samples":4800,"placements":[{"id":"a","speaker":"narrator","shot":"s","language":"en","status":"measured-english","start_sample":800,"end_sample_exclusive":2000,"sha256":"fixture"},
            {"id":"b","speaker":"reader","shot":"s","language":"la-x-classical","status":"silent-ancient-reserve","start_sample":2200,"end_sample_exclusive":4600}]}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"narration.wav"
            def write(bad=False):
                with wave.open(str(path),"wb") as f:
                    f.setparams((1,2,48000,0,"NONE","not compressed"))
                    f.writeframes(b"\0\0"*800+b"\0\x40"*1200+b"\0\0"*200+(b"\x01\0" if bad else b"\0\0")+b"\0\0"*2599)
                voice["files"]={"narration.wav":studio.digest(path)}
            write()
            result=perf.measure(plan,voice,performance,path)
            self.assertEqual(result["line_windows"][0]["first_frame_sample_offset"],800)
            self.assertEqual(result["line_windows"][0]["last_frame_sample_count"],400)
            self.assertEqual(result["frames"][1]["active"][1]["sample_offset"],600)
            self.assertEqual(result["frames"][2]["narration_peak"],0)
            self.assertAlmostEqual(result["frames"][0]["narration_rms"],.5/(2**.5),places=6)
            self.assertTrue(all(not r["drive_character_mouth"] for r in result["line_windows"]))
            write(True)
            with self.assertRaisesRegex(ValueError,"reserve contains audio"):perf.measure(plan,voice,performance,path)
