import sys,unittest,tempfile,shutil,wave,math,array,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import narrated_preview as p,render_finish

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg fixture requires binaries")
class PreviewAssemblyTests(unittest.TestCase):
    def test_real_mux_and_subtitle_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);audio=out/"audio";(audio/"editorial").mkdir(parents=True);(audio/"music").mkdir()
            for rel,ch,freq in (("editorial/narration.wav",1,440),("music/master.wav",2,220)):
                with wave.open(str(audio/rel),"wb") as f:
                    f.setparams((ch,2,48000,0,"NONE","not compressed"))
                    f.writeframes(array.array("h",(int(4000*math.sin(i*freq*math.tau/48000)) for i in range(96000) for _ in range(ch))).tobytes())
            c={"ffmpeg":"ffmpeg","ffprobe":"ffprobe"}
            window={"start_frame":15,"end_frame_exclusive":45,"frames":30}
            p.mix(c,audio,out,window)
            with wave.open(str(out/"mix.wav"),"rb") as f:self.assertEqual(f.getnframes(),48000)
            rows=[{"id":"one","frames":15},{"id":"two","frames":15}]
            for i,row in enumerate(rows):
                clip=out/"studies"/row["id"]/"survey-study.mp4";clip.parent.mkdir(parents=True)
                subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"testsrc=size=160x90:rate=30","-vf",("hflip," if i else "")+render_finish.FILTER,"-frames:v","15","-c:v","libx264","-pix_fmt","yuv420p","-color_range","tv","-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709",str(clip)],check=True)
                info=p.produce.probe(p.argparse.Namespace(ffprobe="ffprobe"),clip)
                render_finish.verify_color(info["streams"][0])
            (out/"captions.srt").write_text("1\n00:00:00,100 --> 00:00:00,900\nMeasured fixture.\n",encoding="utf-8")
            candidate,report=p.mux_preview(c,out,rows,30,160,90)
            self.assertTrue(candidate.is_file())
            self.assertEqual(report["frames"],30)
            self.assertEqual(report["status"],"decoded-picture-identical")
