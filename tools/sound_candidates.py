"""Original, deterministic procedural sound candidates; listening review required."""
import argparse,math,random,struct,wave
from pathlib import Path
import studio,art
RATE=48000
def create(folder,kind,seed,seconds):
    if not 2<=seconds<=120:raise ValueError("Duration outside 2–120 seconds")
    folder.mkdir(parents=True,exist_ok=True)
    wav=folder/(kind+".wav");meta=folder/(kind+".json")
    spec={"kind":kind,"seed":seed,"seconds":seconds,"rate":RATE,"code":studio.digest(Path(__file__))}
    if wav.exists() and meta.exists():
        old=studio.read(meta)
        if old["spec"]==spec and old["sha256"]==studio.digest(wav):return
    rng=random.Random(seed);slow=0.0;fast=0.0
    temp=wav.with_suffix(".tmp.wav")
    with wave.open(str(temp),"wb") as f:
        f.setparams((1,2,RATE,0,"NONE","not compressed"))
        block=bytearray()
        for i in range(RATE*seconds):
            t=i/RATE;fade=min(1.0,t/0.75,(seconds-t)/0.75)
            if kind=="woodland-wind":
                noise=rng.uniform(-1,1)
                slow=0.998*slow+0.002*noise
                fast=0.96*fast+0.04*noise
                value=(slow*1.4+fast*0.18)*(0.7+0.3*math.sin(t*0.51))
            else:
                # Original restrained drone, no external melody or samples.
                value=sum(math.sin(2*math.pi*fq*t+0.2*math.sin(t*0.4+k))*gain
                          for k,(fq,gain) in enumerate(((55,0.07),(82.5,0.04),(110,0.025),(164.9,0.016))))
                value*=0.7+0.3*math.sin(t*0.23)
            block.extend(struct.pack("<h",round(max(-0.95,min(0.95,value*fade))*32767)))
            if len(block)>=65536:f.writeframesraw(block);block.clear()
        f.writeframesraw(block)
    temp.replace(wav)
    art.record(meta,{"spec":spec,"sha256":studio.digest(wav),"status":"candidate","origin":"original procedural synthesis; no external audio samples"})
    print(wav)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("episode");p.add_argument("--out",type=Path,required=True);p.add_argument("--seconds",type=int,default=20);p.add_argument("--seed",type=int,default=308);a=p.parse_args()
    studio.episode_folder(a.episode)
    for kind in ("woodland-wind","documentary-drone"):create(a.out.resolve()/a.episode,kind,a.seed,a.seconds)
