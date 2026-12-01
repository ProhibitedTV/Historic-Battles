import copy,sys,tempfile,unittest,wave,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import localization,studio,produce
class LocalizationTests(unittest.TestCase):
    def setUp(self):
        self.folder=studio.episode_folder("009-teutoburg-forest")
        self.pack=studio.read(self.folder/"research"/"locales"/"es.json")
    def test_complete_spanish_and_invariant_ancient(self):
        r=localization.compile_pack(self.folder,self.pack)
        self.assertEqual(len(r["jobs"]),28)
        self.assertEqual(sum(j["mode"]=="dub" for j in r["jobs"]),18)
        for j in r["jobs"]:
            if j["mode"]=="preserve-original":self.assertEqual(j["source_text"],j["spoken_text"])
        bad=copy.deepcopy(self.pack);bad["source_lines"][0]["source"]="changed"
        with self.assertRaises(ValueError):localization.compile_pack(self.folder,bad)
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg unavailable")
    def test_native_exact_duration_and_slot_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);orig=p/"original";orig.mkdir();dub=p/"dub";dub.mkdir()
            r=localization.compile_pack(self.folder,self.pack);slots={}
            for i,j in enumerate(r["jobs"]):
                f=(dub if j["mode"]=="dub" else orig)/(j["id"]+".wav")
                with wave.open(str(f),"wb") as w:
                    w.setparams((1,2,48000,0,"NONE","not compressed"));w.writeframes(b"\x10\x00"*4800)
                if j["mode"]=="dub":produce.write_json(f.with_suffix(".wav.json"),{"sha256":studio.digest(f),"spoken_text":j["spoken_text"],"locale":"es"})
                slots[j["id"]]={"start_sample":i*9600,"end_sample":(i+1)*9600,"file":f.name,"sha256":studio.digest(f)}
            frames=168;bed=p/"bed.wav"
            with wave.open(str(bed),"wb") as w:
                w.setparams((2,2,48000,0,"NONE","not compressed"));w.writeframes(b"\0"*(frames*1600*4))
            layout={"frames":frames,"screenplay_sha256":r["screenplay_sha256"],"picture_sha256":"fixture","music_effects_sha256":studio.digest(bed),"lines":slots}
            bad=copy.deepcopy(layout);bad["lines"][r["jobs"][0]["id"]]["end_sample"]=100
            with self.assertRaises(ValueError):localization.resolve_audio(r,bad,orig,dub)
            result=localization.deliver(r,layout,orig,dub,bed,p/"out")
            self.assertEqual(result["audio_samples"],frames*1600)
            self.assertIn("¡Quintilio Varo, devuélveme mis legiones!",(p/"out"/"historical-dialogue.srt").read_text())
