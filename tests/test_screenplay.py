import sys,tempfile,unittest,copy,wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import screenplay,studio
class ScreenplayTests(unittest.TestCase):
    def setUp(self):
        self.folder=studio.episode_folder("009-teutoburg-forest")
        self.script=studio.read(self.folder/"research"/"screenplay.json")
        self.board=studio.read(self.folder/"research"/"film-storyboard.json")
    def test_full_script(self):
        with tempfile.TemporaryDirectory() as t:
            r=screenplay.export(self.folder,Path(t))
            self.assertEqual(r["shots"],26);self.assertEqual(len(r["jobs"]),28)
            self.assertGreater(r["ancient_lines"],0);self.assertGreater(r["narration_lines"],0)
    def test_no_unsupported_language_fallback(self):
        d=copy.deepcopy(self.script)
        line=next(l for c in d["chapters"] for s in c["shots"] for l in s["lines"] if l["language"]!="en")
        line["backend"]="qwen3-tts"
        with self.assertRaises(ValueError):screenplay.validate(d,self.board,self.folder.name)
    def test_audio_timed_translation(self):
        jobs=screenplay.validate(self.script,self.board,self.folder.name)
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);placements={}
            for i,j in enumerate(jobs):
                f=p/(j["id"]+".wav")
                with wave.open(str(f),"wb") as w:
                    w.setparams((1,2,48000,0,"NONE","not compressed"));w.writeframes(b"\0"*96000)
                placements[j["id"]]={"file":f.name,"sha256":studio.digest(f),"start_sample":i*96000,"language":j["language"],"language_status":"experimental-candidate"}
            cues=screenplay.subtitle_cues(self.script,self.board,placements,p)
            screenplay.write_subtitles(cues,p)
            self.assertIn("Quintilius Varus, give me back my legions!",(p/"dialogue-en.srt").read_text())
            self.assertEqual(cues[1]["start"],96000);self.assertEqual(cues[1]["end"],144000)
