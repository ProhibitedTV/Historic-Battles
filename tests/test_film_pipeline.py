"""Real FFmpeg pipeline fixture; synthetic audio/imagery, not generated narration or music."""
import sys,tempfile,unittest,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import film_pipeline as f
@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"native FFmpeg unavailable")
class FilmPipelineTests(unittest.TestCase):
    def test_exact_pcm_and_mux(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);c={"ffmpeg":"ffmpeg","ffprobe":"ffprobe"};rows=[]
            for i in range(2):
                ident="shot-"+str(i);d=p/"studies"/ident;d.mkdir(parents=True)
                f.command(["ffmpeg","-v","error","-y","-f","lavfi","-i","color=c="+["blue","red"][i]+":s=320x180:r=30:d=6","-c:v","libx264","-pix_fmt","yuv420p",d/"survey-study.mp4"])
                f.video_only(c,d/"survey-study.mp4",180,320,180);rows.append({"id":ident,"frames":180})
            for name,hz,seconds in (("voice",440,2),("bed",300,3),("music",220,13)):
                f.command(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"sine=frequency={hz}:sample_rate=48000:duration={seconds}","-c:a","pcm_s16le",p/(name+".wav")])
            (p/"stems").mkdir()
            for r in rows:f.exact_audio(c,p/"voice.wav",p/"bed.wav",p/"stems"/(r["id"]+".wav"),r["frames"])
            report=f.assemble(c,p,rows,p/"music.wav",320,180)
            self.assertEqual(report["picture_integrity"]["status"],"decoded-picture-identical");self.assertEqual(report["picture_integrity"]["frames"],360);self.assertEqual(report["frames"],360);self.assertFalse(report["publication_approved"]);self.assertTrue((p/"film.mp4").exists())

            # Same total duration, dimensions, codec and frame count cannot hide a reordered shot.
            with self.assertRaisesRegex(ValueError,"Final picture differs"):
                f.picture_integrity.verify(p/"film.mp4",p,list(reversed(rows)))
            with self.assertRaises(ValueError):
                f.picture_integrity.verify(p/"film.mp4",p,rows[:1])
