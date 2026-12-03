"""Native Forward+ woodland candidate test; not a publication or photorealism approval."""
import argparse,array,json,math,shutil,subprocess,tempfile,wave
from pathlib import Path
import studio

def run(cmd):
    return subprocess.run([str(x) for x in cmd],check=True,capture_output=True,text=True,timeout=240)

def pixels(path,ffmpeg):
    raw=subprocess.check_output([ffmpeg,"-v","error","-i",str(path),"-vf","scale=160:90","-f","rawvideo","-pix_fmt","gray","-"])
    if len(raw)!=160*90:raise ValueError("Unexpected image dimensions")
    avg=sum(raw)/len(raw);std=math.sqrt(sum((x-avg)**2 for x in raw)/len(raw))
    if not 8<avg<245 or std<9:
        raise ValueError(f"Blank or low-variation rendered image {path.name} (mean luma {avg:.3f}, standard deviation {std:.3f})")
    return raw,{"mean":round(avg,3),"stddev":round(std,3)}

def tone(path):
    # Test cue starts at 0.1 s and ends at 0.25 s; no speech claim.
    samples=array.array("h",(round(9000*math.sin(2*math.pi*440*i/48000)) if 4800<=i<12000 else 0 for i in range(19200)))
    with wave.open(str(path),"wb") as f:
        f.setparams((1,2,48000,0,"NONE","not compressed"));f.writeframes(samples.tobytes())

def fixture(out,godot,ffmpeg,ffprobe):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="woodland-",dir=out) as temp:
        temp=Path(temp);project=temp/"project";shutil.copytree(studio.ROOT/"engine",project,ignore=shutil.ignore_patterns(".godot"))
        conf=project/"project.godot"
        conf.write_text(conf.read_text().replace("gl_compatibility","forward_plus").replace("1920","320").replace("1080","180"))
        scenes=project/"scenes";scenes.mkdir(exist_ok=True)
        source=studio.episode_folder("009-teutoburg-forest")/"scenes"/"woodland-study.tscn"
        shutil.copy2(source,scenes/source.name)
        frames=temp/"frames";frames.mkdir()
        result=run([godot,"--path",project,"--rendering-method","forward_plus","--resolution","320x180","--write-movie",frames/"frame.png","--fixed-fps","30","--disable-vsync","--quit-after","12","res://cinematic.tscn","--","res://scenes/woodland-study.tscn","0.4","308"])
        log=result.stdout+"\n"+result.stderr
        (out/"forward-plus.log").write_text(log,encoding="utf-8")
        if any(s in log for s in ("SCRIPT ERROR","Parse Error","ERROR:","ObjectDB instances leaked")):raise ValueError("Native render emitted errors; inspect log")
        paths=sorted(frames.glob("frame*.png"))
        if len(paths)!=12 or [p.name for p in paths]!=[f"frame{i:08d}.png" for i in range(12)]:raise ValueError("Fixed frame sequence mismatch")
        first,a=pixels(paths[0],ffmpeg);last,b=pixels(paths[-1],ffmpeg)
        delta=sum(abs(x-y) for x,y in zip(first,last))/len(first)
        if delta<0.5:raise ValueError("Camera movement not detected")
        wav=temp/"cue.wav";tone(wav)
        video=out/"woodland-study.mp4"
        run([ffmpeg,"-v","error","-y","-framerate","30","-i",frames/"frame%08d.png","-i",wav,"-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-t","0.4",video])
        meta=json.loads(run([ffprobe,"-v","error","-show_streams","-of","json",video]).stdout)
        v=next(s for s in meta["streams"] if s["codec_type"]=="video")
        audio=next(s for s in meta["streams"] if s["codec_type"]=="audio")
        if int(v["nb_frames"])!=12 or abs(float(v["duration"])-float(audio["duration"]))>0.035:raise ValueError("A/V duration mismatch")
        pcm=subprocess.check_output([ffmpeg,"-v","error","-i",str(video),"-map","0:a:0","-f","s16le","-ac","1","-ar","48000","-"])
        samples=array.array("h");samples.frombytes(pcm)
        def rms(lo,hi):return math.sqrt(sum(x*x for x in samples[lo:hi])/(hi-lo))
        if rms(0,3000)>250 or rms(6000,10000)<3000 or rms(14000,18000)>250:raise ValueError("Decoded test cue is not aligned")
        shutil.copy2(paths[0],out/"first.png");shutil.copy2(paths[-1],out/"last.png")
        report={"status":"technical-candidate-pass","renderer":"forward_plus","frames":12,"first":a,"last":b,"mean_pixel_delta":delta,"tone_rms":rms(6000,10000),"video_sha256":studio.digest(video),"visual_approved":False}
    report["temporary_cleanup"]=True
    (out/"acceptance.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--godot",required=True);p.add_argument("--ffmpeg",default="ffmpeg");p.add_argument("--ffprobe",default="ffprobe");a=p.parse_args();fixture(a.out.resolve(),a.godot,a.ffmpeg,a.ffprobe)
