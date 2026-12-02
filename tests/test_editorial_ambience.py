import array,shutil,sys,tempfile,unittest,wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import editorial_ambience as e

class EditorialAmbienceTests(unittest.TestCase):
    def pcm(self,p,samples,value):
        with wave.open(str(p),"wb") as f:
            f.setparams((2,2,48000,0,"NONE","not compressed"))
            e.write_pcm(f,array.array("h",[value])*(samples*2))
    def test_only_rendered_window_changes(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);base=root/"base.wav";stem=root/"stem.wav";out=root/"out.wav"
            self.pcm(base,4800,100);self.pcm(stem,1600,20)
            e.combine(base,[({"start":1600,"samples":1600},stem)],out,4800)
            with wave.open(str(out),"rb") as f:
                e.contract(f,4800);a=e.read_pcm(f,4800)
            self.assertEqual(a[:3200],array.array("h",[100])*3200)
            self.assertEqual(a[3200:6400],array.array("h",[120])*3200)
            self.assertEqual(a[6400:],array.array("h",[100])*3200)
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg required")
    def test_native_seeded_bed(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"bed.wav";e.bed("ffmpeg",{"seed":308,"samples":48000},p)
            with wave.open(str(p),"rb") as f:
                e.contract(f,48000);a=e.read_pcm(f,48000)
            self.assertGreater(max(abs(x) for x in a),10)
            self.assertLessEqual(max(abs(x) for x in a),2048)
