"""Original illustrative physical-material audio studies; no external samples.
Finite 48kHz stereo source clips and a clearly labelled audition reel.
"""
import argparse,array,math,random,sys,wave
from pathlib import Path
import studio,produce
RATE=48000
KINDS=("wind","foliage","rain","water","footstep","cloth","leather","wood","metal")
DURATIONS={"wind":6,"foliage":4,"rain":6,"water":5,"footstep":1.25,"cloth":1.5,"leather":1.5,"wood":1.25,"metal":1.5}
TARGET={"wind":-29,"foliage":-27,"rain":-24,"water":-29,"footstep":-25,"cloth":-30,"leather":-30,"wood":-27,"metal":-29}
def pcm(path,a):
    b=array.array("h",a)
    if sys.byteorder!="little":b.byteswap()
    with wave.open(str(path),"wb") as f:
        f.setparams((2,2,RATE,0,"NONE","not compressed"));f.writeframes(b.tobytes())
def metrics(a):
    rms=math.sqrt(sum(x*x for x in a)/len(a))/32768
    peak=max(abs(x) for x in a)/32768
    return {"rms_dbfs":20*math.log10(max(rms,1e-12)),"peak_dbfs":20*math.log10(max(peak,1e-12))}
def event(t,start,duration):
    x=(t-start)/duration
    return math.sin(math.pi*x)**2 if 0<x<1 else 0.
def synth(kind,seed=90308):
    if kind not in KINDS:raise ValueError("Unknown material cue")
    rng=random.Random(seed+KINDS.index(kind)*7919)
    seconds=DURATIONS[kind];n=round(seconds*RATE)
    slow=mid=fast=left=right=drop=0.;values=array.array("f")
    grains=[(rng.uniform(.12,seconds-.1),rng.uniform(.02,.12),rng.uniform(.1,1)) for _ in range(12)]
    for i in range(n):
        t=i/RATE;q=rng.uniform(-1,1);slow+=.002*(q-slow);mid+=.04*(q-mid);fast+=.22*(q-fast)
        left+=.08*(rng.uniform(-1,1)-left);right+=.08*(rng.uniform(-1,1)-right)
        high=q-fast;rust=fast-mid
        fade=min(1.,t/.04,(n-1-i)/RATE/.07)
        if kind=="wind":
            v=(slow+.13*mid)*(.65+.21*math.sin(t*1.7)+.11*math.sin(t*4.1))
        elif kind=="foliage":
            env=sum(g*event(t,s,d) for s,d,g in grains)
            v=(.27*high+.6*rust)*env
        elif kind=="rain":
            # Numerous uncorrelated droplet transients over soft broadband rainfall.
            drop*=.80
            if rng.random()<.055:drop+=rng.uniform(-.7,.7)
            v=.18*high+.36*rust+.20*drop
        elif kind=="water":
            mod=.68+.2*math.sin(t*7.1+.4*math.sin(t*2.1))
            v=(.17*high+.7*rust)*mod
        elif kind=="footstep":
            # Two contact lobes with granular damp leaf-litter release; not a gait timeline.
            heel=event(t,.18,.16);sole=event(t,.28,.32)
            v=(.85*mid+.25*rust+.08*math.sin(t*math.tau*77))*heel+(.36*high+.6*rust)*sole
        elif kind=="cloth":
            v=(.11*high+.9*rust)*(event(t,.14,.65)+.45*event(t,.85,.43))
        elif kind=="leather":
            v=(.25*rust+.08*math.sin(math.tau*(145*t+12*math.sin(t*8))))*event(t,.22,.9)
        elif kind=="wood":
            age=max(0.,t-.24)
            v=(.12*math.sin(math.tau*185*age)+.08*math.sin(math.tau*311*age))*math.exp(-age*32) if t>=.24 else 0.
            v+=.6*rust*event(t,.24,.035)
        else:
            age=max(0.,t-.25)
            v=sum(g*math.sin(math.tau*f*age)*math.exp(-age*d) for f,g,d in ((713,.1,9),(1327,.06,15),(2269,.04,22))) if t>=.25 else 0.
            v+=.4*high*event(t,.25,.025)
        stereo=.06 if kind in ("wind","rain","water","foliage") else .008
        spread=stereo*min(1,abs(v)*8)
        values.extend((fade*(v+spread*left),fade*(v+spread*right)))
    rms=math.sqrt(sum(v*v for v in values)/len(values));peak=max(abs(v) for v in values)
    if rms<=0:raise ValueError("Silent source")
    scale=min(32767*10**(TARGET[kind]/20)/rms,32767*.75/max(peak,1e-9))
    return array.array("h",(round(v*scale) for v in values))
def verify_plan(plan,story):
    shots=[s for c in story["chapters"] for s in c["shots"]]
    if plan["episode"]!=story["episode"] or plan["sample_rate"]!=RATE or plan["approved"] is not False or len(plan["shots"])!=len(shots):raise ValueError("Sound plan identity mismatch")
    for row,s in zip(plan["shots"],shots):
        if (row["shot"],row["seconds"],row["environment"],row["evidence_label"])!=(s["id"],s["seconds"],s["lighting"],s["evidence_label"]) or row["approved"] is not False or row["foley_sync"]!="requires-picture-event-witness":raise ValueError("Changed editorial commission")
        if set(row["bed"])-{"wind","foliage","rain","water"} or set(row["foley_review"])-set(KINDS) or ("rain" in row["bed"] and row["environment"]!="rain-overcast"):raise ValueError("Uncommissioned sound environment")
        if row["environment"]=="neutral-studio" and row["bed"]:raise ValueError("Location bed on studio graphic")
    return {"shots":len(shots),"seconds":sum(s["seconds"] for s in shots),"samples":sum(s["seconds"] for s in shots)*RATE}
def build(out,seed=90308):
    folder=studio.episode_folder("009-teutoburg-forest")
    plan_path=folder/"audio/sound-design.json";story_path=folder/"research/film-storyboard.json"
    timing=verify_plan(studio.read(plan_path),studio.read(story_path))
    out.mkdir(parents=True);rows=[];reel=array.array("h")
    for kind in KINDS:
        a=synth(kind,seed);name=kind+".wav";pcm(out/name,a)
        start=len(reel)//2;reel.extend(a);end=len(reel)//2;reel.extend([0]*(RATE//2))
        level=metrics(a)
        if not -60<level["rms_dbfs"]<-15 or level["peak_dbfs"]>-2:raise ValueError("Bad source levels")
        rows.append({"kind":kind,"file":name,"samples":len(a)//2,"sha256":studio.digest(out/name),"levels":level,"audition_start_sample":start,"audition_end_sample_exclusive":end,"origin":"original procedural candidate","listening_approved":False})
    pcm(out/"audition.wav",reel)
    report={"status":"unapproved-material-sound-studies","sample_rate":RATE,"channels":2,"seed":seed,"editorial":timing,"story_sha256":studio.digest(story_path),"plan_sha256":studio.digest(plan_path),"clips":rows,"audition_sha256":studio.digest(out/"audition.wav"),"publication_approved":False}
    produce.write_json(out/"sound-receipt.json",report);print(report,flush=True);return report
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);p.add_argument("--seed",type=int,default=90308);a=p.parse_args();build(a.out,a.seed)
