"""Bounded, picture-bound illustrative stereo environment bed. No recorded audio claim.
Existing narration and score are reused. Missing scenes and graphics remain unchanged.
No point-source Foley is fabricated: that requires independently reviewed picture events.
"""
import array, json, shutil, subprocess, sys, tempfile, wave
from pathlib import Path
import editorial_assembly as ea, produce, studio
RATE=48000
SPF=1600
ALLOWED={"opening-relief","survey-return","regional-landscape","quiet-landscape"}

def read_pcm(f,n):
    b=array.array("h",f.readframes(n))
    if sys.byteorder!="little":b.byteswap()
    if len(b)!=n*2:raise ValueError("Truncated stereo PCM")
    return b

def write_pcm(f,b):
    if sys.byteorder!="little":b.byteswap()
    f.writeframesraw(b.tobytes())

def contract(f,n):
    if (f.getnchannels(),f.getsampwidth(),f.getframerate(),f.getnframes(),f.getcomptype())!=(2,2,RATE,n,"NONE"):
        raise ValueError("Stereo PCM clock mismatch")

def eligible(clock,manifest,folder,root):
    report=ea.schedule(clock,manifest,root)
    plan=studio.read(folder/"audio/sound-design.json")
    lookup={r["shot"]:r for r in plan["shots"]}
    rows=[]
    for r in report["shots"]:
        ident=r["shot"]
        if ident not in ALLOWED or r["status"]!="unapproved-candidate":continue
        p=lookup[ident]
        if p["seconds"]*30!=r["frames"] or p["approved"] is not False or not {"wind","foliage"}<=set(p["bed"]):
            raise ValueError("Sound commission mismatch")
        witness=studio.read(ea.resolve(root,r["receipt_path"]))
        # Native survey receipt is required, not a generic graphic manifest.
        if not witness.get("native_receipt_sha256") or witness.get("visual_approved") is not False:
            raise ValueError("No native landscape receipt")
        rows.append({"shot":ident,"start":r["start_frame"]*SPF,"samples":r["frames"]*SPF,
                     "picture_sha256":r["sha256"],"receipt_sha256":r["receipt_sha256"],
                     "seed":int(r["sha256"][:7],16),"source":"original procedural wind and foliage"})
    return rows

def bed(ffmpeg,row,out):
    # Independent seeds and asymmetric low-pass/high-pass filtering yield a
    # continuous stereo bed; no repeated short clip or inferred impact event.
    n=row["samples"];seconds=n/RATE;fade=min(.8,seconds/4)
    cmd=[ffmpeg,"-nostdin","-v","error","-y"]
    for seed in (row["seed"],row["seed"]+1,row["seed"]+2):
        cmd+=["-f","lavfi","-i",f"anoisesrc=color=pink:amplitude=0.12:sample_rate=48000:seed={seed}:duration={seconds}"]
    filters=("[0:a]lowpass=f=350,highpass=f=35,volume=0.22[w];"
             "[1:a]highpass=f=950,lowpass=f=4200,volume=0.07[l];"
             "[2:a]highpass=f=1000,lowpass=f=3800,volume=0.07[r];"
             "[w]asplit=2[wl][wr];[wl][l]amix=inputs=2:normalize=0[a];"
             "[wr][r]amix=inputs=2:normalize=0[b];"
             f"[a][b]join=inputs=2:channel_layout=stereo,afade=t=in:d={fade},afade=t=out:st={seconds-fade}:d={fade},apad,atrim=end_sample={n}[out]")
    ea.run(cmd+["-filter_complex_threads","2","-filter_complex",filters,"-map","[out]","-c:a","pcm_s16le",out])
    with wave.open(str(out),"rb") as f:contract(f,n)

def combine(base,stems,out,total):
    # Stream 1 second at a time, retaining exact base PCM outside rendered
    # landscape intervals; reject excessive additive levels rather than clip.
    with wave.open(str(base),"rb") as src,wave.open(str(out),"wb") as dst:
        contract(src,total);dst.setparams((2,2,RATE,0,"NONE","not compressed"))
        cursor=0
        def copy(count):
            nonlocal cursor
            while count:
                n=min(RATE,count);write_pcm(dst,read_pcm(src,n));cursor+=n;count-=n
        for row,path in stems:
            if row["start"]<cursor or row["start"]+row["samples"]>total:raise ValueError("Overlapping or invalid sound window")
            copy(row["start"]-cursor)
            with wave.open(str(path),"rb") as f:
                contract(f,row["samples"]);left=row["samples"]
                while left:
                    n=min(RATE,left);a=read_pcm(src,n);b=read_pcm(f,n)
                    if max(abs(v) for v in b)>2048:raise ValueError("Ambience too loud")
                    mixed=array.array("h")
                    for x,y in zip(a,b):
                        v=x+y
                        if abs(v)>31128:raise ValueError("Insufficient mix headroom")
                        mixed.append(v)
                    write_pcm(dst,mixed);cursor+=n;left-=n
        copy(total-cursor)
    with wave.open(str(out),"rb") as f:contract(f,total)

def derive(c,clock,folder,root,manifest):
    original=manifest["mix"];rows=eligible(clock,manifest,folder,root)
    if not rows:return original
    base=ea.resolve(root,original["path"]);receipt=ea.resolve(root,original["receipt_path"])
    if studio.digest(base)!=original["sha256"] or studio.digest(receipt)!=original["receipt_sha256"]:raise ValueError("Changed base mix")
    prior=studio.read(receipt);total=clock["frames"]*SPF
    expected={"editorial_sha256":ea.plan_key(clock),"narration_sha256":manifest["narration"]["sha256"],
              "samples":total,"channels":2,"publication_approved":False,
              "score_sha256":ea.require_sha(prior["score_sha256"])}
    if any(prior.get(k)!=v for k,v in expected.items()) or prior.get("mix_sha256")!=original["sha256"]:
        raise ValueError("Base mix receipt mismatch")
    plan={**expected,"base_mix_sha256":original["sha256"],"base_receipt_sha256":original["receipt_sha256"],
          "sound_plan_sha256":studio.digest(folder/"audio/sound-design.json"),
          "implementation_sha256":studio.digest(Path(__file__)),"ffmpeg":ea.tool_identity(c["ffmpeg"]),
          "windows":rows,"field_recording":False,"picture_event_foley":False,"listening_approved":False}
    key=produce.fingerprint(plan);dest=root/("ambience-"+key[:24])
    def verify():
        rec=studio.read(dest/"receipt.json");mix=dest/"mix.wav"
        if any(rec.get(k)!=v for k,v in plan.items()) or rec["mix_sha256"]!=studio.digest(mix):raise ValueError("Changed ambience cache")
        with wave.open(str(mix),"rb") as f:contract(f,total)
        for name,digest in rec["stems"].items():
            if studio.digest(ea.resolve(dest,name))!=digest:raise ValueError("Changed ambience source")
        return {"path":mix.relative_to(root).as_posix(),"sha256":rec["mix_sha256"],
                "receipt_path":(dest/"receipt.json").relative_to(root).as_posix(),"receipt_sha256":studio.digest(dest/"receipt.json")}
    if dest.exists():return verify()
    if shutil.disk_usage(root).free<2*1024**3:raise ValueError("Insufficient ambience staging")
    with tempfile.TemporaryDirectory(prefix=".ambience-",dir=root) as td:
        stage=Path(td)/"publish";stage.mkdir();stems=[]
        for row in rows:
            p=stage/(row["shot"]+".wav");bed(c["ffmpeg"],row,p);stems.append((row,p))
        combine(base,stems,stage/"mix.wav",total)
        produce.write_json(stage/"receipt.json",{**plan,"mix_sha256":studio.digest(stage/"mix.wav"),
            "stems":{p.name:studio.digest(p) for _,p in stems}})
        stage.rename(dest)
    return verify()
