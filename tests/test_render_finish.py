import sys,unittest,shutil,tempfile,subprocess,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import render_finish as r
class RenderFinishTests(unittest.TestCase):
    def test_settings(self):
        witness={"settings":r.SETTINGS,"taa":True,"debanding":True,"warmup_frames":16}
        r.validate_runtime(witness)
        with self.assertRaises(ValueError):r.validate_runtime({**witness,"taa":False})
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"native FFmpeg unavailable")
    def test_native_color_and_frame_trim(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);pattern=p/"frame%08d.png"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc=size=64x36:rate=30:duration=0.8","-start_number","0",str(pattern)],check=True)
            out=p/"shot.mp4"
            subprocess.run(list(map(str,r.encode_args("ffmpeg",pattern,out,8,16))),check=True)
            stream=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_streams","-of","json",str(out)]))["streams"][0]
            self.assertEqual(int(stream["nb_frames"]),8)
            r.verify_color(stream)
