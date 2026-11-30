"""Native FFmpeg acceptance; synthetic test tones, not historical music."""
import array,math,subprocess,tempfile
from pathlib import Path
import score
def pcm(path):
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-map","0:a:0","-ac","1","-ar","48000","-f","s16le","-"])
    samples=array.array("h");samples.frombytes(raw);return samples
def amplitude(samples,freq,start,end):
    x=samples[int(start*48000):int(end*48000)]
    return 2*abs(sum(v*complex(math.cos(2*math.pi*freq*i/48000),-math.sin(2*math.pi*freq*i/48000)) for i,v in enumerate(x)))/len(x)
with tempfile.TemporaryDirectory() as t:
    t=Path(t);video=t/"voice.mp4";track=t/"score.wav";out=t/"mixed.mp4"
    score.command(["ffmpeg","-v","error","-y","-f","lavfi","-i","color=c=black:s=320x180:r=30:d=12","-f","lavfi","-i","sine=frequency=440:sample_rate=48000:duration=12","-af","volume=3","-c:v","libx264","-c:a","aac","-t","12",video])
    score.command(["ffmpeg","-v","error","-y","-f","lavfi","-i","sine=frequency=220:sample_rate=48000:duration=12","-c:a","pcm_s16le",track])
    score.inspect_audio(track)
    score.mix(video,track,out,12,-32)
    original=pcm(video);mixed=pcm(out)
    voice=amplitude(mixed,440,4,8);music=amplitude(mixed,220,4,8)
    if not 0.85<=voice/amplitude(original,440,4,8)<=1.10 or not 20<music<voice*0.25:raise ValueError(f"Unexpected voice/music ratio {voice}/{music}")
    if amplitude(mixed,220,0,0.25)>=music or amplitude(mixed,220,11.75,12)>=music:raise ValueError("Missing soundtrack fades")
    print(f"Score fixture passed: voice={voice:.1f}, music={music:.1f}; music is audible and subordinate")
