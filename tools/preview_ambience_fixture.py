"""Actual FFmpeg fixture, not a historical film. Publishes listenable stems."""
import argparse,array,math,subprocess
from pathlib import Path
import preview_ambience as a,render_finish
def main(out):
    out.mkdir(parents=True);src=out/"fixture";src.mkdir()
    frames=120;n=frames*1600
    voice=array.array("h",(round(3500*math.sin(i*math.tau*220/a.RATE)) if 24000<i<150000 else 0 for i in range(n)))
    base=array.array("h",(round(v+900*math.sin(i*math.tau*110/a.RATE)) for i,v in enumerate(voice) for _ in range(2)))
    a.write_pcm(src/"narration.wav",1,voice);a.write_pcm(src/"mix.wav",2,base)
    (src/"captions.srt").write_text("1\n00:00:00,500 --> 00:00:03,000\nSynthetic audio assembly fixture.\n",encoding="utf-8")
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-f","lavfi","-i","testsrc=size=160x90:rate=30:duration=4","-i",str(src/"mix.wav"),"-i",str(src/"captions.srt"),"-map","0:v","-map","1:a","-map","2:s","-vf",render_finish.FILTER,"-c:v","libx264","-pix_fmt","yuv420p","-color_range","tv","-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709","-c:a","aac","-c:s","mov_text",str(src/"preview.mp4")],check=True)
    a.assemble(src,out/"derivative",frames,160,90)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);main(p.parse_args().out)
