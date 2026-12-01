"""CPU-only sound-design derivative of a sealed narrated preview.
No render, GPU, external samples, or mutation of the input film.
"""
import argparse,array,hashlib,math,random,subprocess,sys,wave
from pathlib import Path
import studio,produce,picture_integrity,render_finish
RATE=48000
FROZEN="038e42bf15f10cf9f0514a168108fb8dbaff5a54"
REQUIRED={"preview.mp4","captions.srt","thumbnail.jpg","review.txt","acceptance.json","mix.wav","narration.wav"}
def read_pcm(path,ch,n):
    with wave.open(str(path),"rb") as f:
        if (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes(),f.getcomptype())!=(ch,2,RATE,n,"NONE"):raise ValueError("Unexpected PCM contract: "+str(path))
        a=array.array("h",f.readframes(n))
    if sys.byteorder!="little":a.byteswap()
    if len(a)!=ch*n:raise ValueError("Truncated PCM")
    return a
def write_pcm(path,ch,a):
    a=array.array("h",a)
    if sys.byteorder!="little":a.byteswap()
    with wave.open(str(path),"wb") as f:
        f.setparams((ch,2,RATE,0,"NONE","not compressed"));f.writeframes(a.tobytes())
def levels(a):
    if not a:raise ValueError("Empty audio")
    rms=math.sqrt(sum(v*v for v in a)/len(a))/32768
    peak=max(abs(v) for v in a)/32768
    return {"rms_dbfs":20*math.log10(max(1e-12,rms)),"peak_dbfs":20*math.log10(max(1e-12,peak))}
def synthesize(n,seed=90308):
    """Original illustrative wind and foliage rustle. No claim of field recording."""
    if type(n) is not int or not 1600<=n<=RATE*30:raise ValueError("Excerpt outside commissioned duration")
    rng=random.Random(seed);wind=array.array("h");leaves=array.array("h")
    slow=mid=rust=rust_l=rust_r=0.;events=[]
    t=.35
    while t<n/RATE:
        events.append((t,rng.uniform(.28,.95),rng.uniform(-.7,.7),rng.uniform(.35,1.0)))
        t+=rng.uniform(.8,2.8)
    idx=0
    for i in range(n):
        t=i/RATE
        fade=min(1.,t/.45,(n-1-i)/RATE/.45)
        gust=.65+.19*math.sin(t*.83)+.12*math.sin(t*1.9+.7)
        noise=rng.uniform(-1,1);slow+=.0025*(noise-slow);mid+=.035*(noise-mid)
        base=(slow*.9+mid*.16)*gust
        # Stereo bed retains a stable center with gentle side decorrelation.
        side=.012*(rng.uniform(-1,1)-rng.uniform(-1,1))
        wind.extend((round(32767*fade*(base+side)*.55),round(32767*fade*(base-side)*.55)))
        while idx<len(events) and t>events[idx][0]+events[idx][1]:idx+=1
        env=pan=0.
        if idx<len(events):
            start,dur,pan,gain=events[idx]
            age=(t-start)/dur
            if 0<=age<=1:env=math.sin(math.pi*age)**2*gain
        noise=rng.uniform(-1,1);rust+=.12*(noise-rust)
        rust_l+=.18*(rng.uniform(-1,1)-rust_l);rust_r+=.18*(rng.uniform(-1,1)-rust_r)
        leaf=.12*(noise-rust)*env*gust
        leaves.extend((round(32767*fade*(leaf*(1-pan*.45)+.025*rust_l*env)),round(32767*fade*(leaf*(1+pan*.45)+.025*rust_r*env))))
    return wind,leaves,events
def mix(base,voice,wind,leaves):
    n=len(voice)
    if any(len(x)!=2*n for x in (base,wind,leaves)):raise ValueError("Stem length mismatch")
    # Aim for a quiet bed, duck by narration, and preserve base mix samples
    # exactly except for the additive ambience. Never normalize the dialogue.
    peak=max(abs(v) for v in base);room=max(0,round(.95*32767)-peak)
    if room<64:raise ValueError("Insufficient headroom in sealed base mix")
    combined=array.array("h",(round(.65*a+.55*b) for a,b in zip(wind,leaves)))
    rms=math.sqrt(sum(v*v for v in combined)/len(combined))
    if rms<1:raise ValueError("Silent generated ambience")
    scale=min(32768*10**(-37/20)/rms,room/max(1,max(abs(v) for v in combined)))
    gain=1.;bed=array.array("h");result=array.array("h")
    for start in range(0,n,960):
        end=min(n,start+960)
        voice_rms=math.sqrt(sum(v*v for v in voice[start:end])/(end-start))/32768
        target=1-.60*min(1.,voice_rms/.035)
        for i in range(start,end):
            gain+=(target-gain)*(.001 if target<gain else .00012)
            for c in (0,1):
                j=2*i+c;v=round(combined[j]*scale*gain);bed.append(v);result.append(base[j]+v)
    if max(abs(v) for v in result)>round(.95*32767):raise ValueError("Unexpected clipping")
    return bed,result
def compare_pictures(original,final,frames,ffmpeg):
    h=hashlib.sha256()
    with picture_integrity.hashes(original,ffmpeg) as a,picture_integrity.hashes(final,ffmpeg) as b:
        for i in range(frames):
            x=next(a,None);y=next(b,None)
            if x is None or x!=y:raise ValueError("Picture changed at frame "+str(i))
            h.update(bytes.fromhex(x))
    return h.hexdigest()
def subtitles(path,ffmpeg):
    return subprocess.check_output([ffmpeg,"-nostdin","-v","error","-i",str(path),"-map","0:s:0","-f","srt","-"])
def verify_source(source):
    receipt=studio.read(source/"complete.json");plan=studio.read(source/"plan.json")
    if receipt.get("state")!="complete-candidate" or receipt.get("publication_approved") is not False or receipt.get("plan_sha256")!=studio.digest(source/"plan.json") or plan.get("revision")!=FROZEN:raise ValueError("Expected exact sealed frozen preview")
    if set(receipt["files"])!=REQUIRED:raise ValueError("Unexpected preview inventory")
    for name,digest in receipt["files"].items():
        if studio.digest(source/name)!=digest:raise ValueError("Changed source file: "+name)
    frames=plan["window"]["frames"]
    if type(frames) is not int or not 12<=frames<=900 or plan["resolution"]!=[3840,2160] or sum(r["frames"] for r in plan["shots"])!=frames:raise ValueError("Invalid sealed film plan")
    return frames
def assemble(source,out,frames,width,height,ffmpeg="ffmpeg",ffprobe="ffprobe",seed=90308):
    source=source.resolve();out=out.resolve()
    if out==source or out in source.parents or source in out.parents or out.exists():raise ValueError("Require fresh separate derivative directory")
    if not out.parent.is_dir():raise ValueError("Missing destination parent")
    c=argparse.Namespace(ffprobe=ffprobe);n=frames*1600
    original=source/"preview.mp4"
    info=produce.check_video(c,original,frames,width,height)
    render_finish.verify_color(next(x for x in info["streams"] if x["codec_type"]=="video"))
    caps=subtitles(original,ffmpeg)
    if not caps.strip():raise ValueError("Missing embedded captions")
    base=read_pcm(source/"mix.wav",2,n);voice=read_pcm(source/"narration.wav",1,n)
    if levels(base)["rms_dbfs"]<-50 or levels(voice)["rms_dbfs"]<-50:raise ValueError("Silent input candidate")
    wind,leaves,events=synthesize(n,seed)
    bed,mixed=mix(base,voice,wind,leaves)
    out.mkdir()
    for name,a in (("wind",wind),("foliage",leaves),("ambience",bed),("mix",mixed)):write_pcm(out/(name+".wav"),2,a)
    if levels(bed)["rms_dbfs"]<-65:raise ValueError("Ambience inaudibly low")
    dest=out/"preview-with-ambience.mp4"
    subprocess.run([ffmpeg,"-nostdin","-v","error","-y","-i",str(original),"-i",str(out/"mix.wav"),"-map","0:v:0","-map","1:a:0","-map","0:s:0","-c:v","copy","-c:s","copy","-c:a","aac","-b:a","320k","-ar","48000","-movflags","+faststart",str(dest)],check=True)
    info=produce.check_video(c,dest,frames,width,height)
    render_finish.verify_color(next(x for x in info["streams"] if x["codec_type"]=="video"))
    picture=compare_pictures(original,dest,frames,ffmpeg)
    if subtitles(dest,ffmpeg)!=caps:raise ValueError("Captions changed")
    (out/"captions.srt").write_bytes((source/"captions.srt").read_bytes())
    report={"status":"illustrative-ambience-candidate","frames":frames,"samples":n,"rate":RATE,"seed":seed,"foliage_events":len(events),"source_video_sha256":studio.digest(original),"source_mix_sha256":studio.digest(source/"mix.wav"),"decoded_picture_sha256":picture,"levels":{k:levels(v) for k,v in (("base",base),("wind",wind),("foliage",leaves),("ambience",bed),("mix",mixed))},"external_samples":False,"listening_approved":False,"historical_approved":False,"publication_approved":False}
    report["files"]={p.name:studio.digest(p) for p in sorted(out.iterdir()) if p.is_file()}
    produce.write_json(out/"ambience-review.json",report)
    print(report,flush=True);return report
def main(a):
    frames=verify_source(a.source.resolve())
    return assemble(a.source,a.out,frames,3840,2160,a.ffmpeg,a.ffprobe)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--ffmpeg",default="ffmpeg");p.add_argument("--ffprobe",default="ffprobe");main(p.parse_args())
