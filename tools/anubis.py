"""Explicit, sequential Anubis dispatcher. No background work or automatic publication."""
import argparse, datetime, json, os, re, shutil, subprocess, sys
from pathlib import Path
import studio, produce, preflight as dependencies

def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()

def preflight(out,minimum):
    if shutil.disk_usage(out).free<8*1024**3: raise RuntimeError("At least 8 GiB free scratch required")
    rows=subprocess.check_output(["nvidia-smi","--query-gpu=memory.free","--format=csv,noheader,nounits"],text=True).splitlines()
    if not rows or int(rows[0].strip())<minimum: raise RuntimeError("GPU 0 free VRAM below gate")
    print("GPU 0 free MiB:",rows[0].strip(),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("episodes",nargs="+");p.add_argument("--out",type=Path,required=True)
    p.add_argument("--godot",required=True);p.add_argument("--profile",choices=["preview","cinematic"],default="cinematic")
    p.add_argument("--resolution",choices=["1080p","4k"],default="1080p")
    p.add_argument("--sdxl-revision");p.add_argument("--tts-revision");p.add_argument("--asr-revision")
    p.add_argument("--cast-art",action="store_true",help="Generate modular character concept candidates in the art-only lane")
    p.add_argument("--cast-limit",type=int,default=8)
    p.add_argument("--art-only",action="store_true");p.add_argument("--smoke",action="store_true")
    p.add_argument("--min-vram",type=int,default=6144);p.add_argument("--launch",action="store_true")
    a=p.parse_args()
    if a.resolution=="4k" and (a.smoke or a.profile!="cinematic" or a.art_only):p.error("4K requires cinematic render")
    if a.cast_art and (not a.art_only or a.cast_limit<1):p.error("Cast art requires art-only and positive limit")
    if a.art_only and a.smoke:p.error("Choose art-only or smoke")
    if len(set(a.episodes))!=len(a.episodes):p.error("Duplicate episode")
    for ident in a.episodes: studio.episode_folder(ident)
    for value in (a.sdxl_revision,a.tts_revision,a.asr_revision):
        if value and not re.fullmatch("[a-f0-9]{40}",value):p.error("Exact 40-character revision required")
    if a.art_only and not a.sdxl_revision:p.error("Art requires --sdxl-revision")
    if not (a.smoke or a.art_only) and not (a.tts_revision and a.asr_revision):p.error("Production requires pinned TTS and ASR revisions")
    if not a.launch:
        print("PLAN ONLY:",a.episodes,"art-only" if a.art_only else a.profile,"smoke" if a.smoke else "")
        return
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    # Single machine/user lock, independent of chosen output root.
    lock=Path.home()/".historic-battles-anubis.lock"
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    os.write(fd,str(os.getpid()).encode());os.close(fd)
    ledger=out/"dispatcher.jsonl"
    def log(event,episode,stage,**extra):
        with ledger.open("a",encoding="utf-8") as f:
            f.write(json.dumps({"time":now(),"event":event,"episode":episode,"stage":stage,**extra})+"\n")
            f.flush();os.fsync(f.fileno())
    def stage(ident,name,cmd,gpu=False):
        log("start",ident,name)
        try:
            if gpu: preflight(out,a.min_vram)
            subprocess.run([sys.executable,*map(str,cmd)],check=True)
        except BaseException as e:
            log("failed",ident,name,error=str(e));raise
        log("passed",ident,name)
    try:
        report=dependencies.inspect(a)
        produce.write_json(out/"preflight.json",report)
        log("passed","queue","dependency-preflight",report=report)
        for ident in a.episodes:
            if a.sdxl_revision:
                stage(ident,"concepts",[studio.ROOT/"tools/art.py","concepts",ident,"--out",out/"art","--revision",a.sdxl_revision],True)
                stage(ident,"contact-sheets",[studio.ROOT/"tools/art.py","sheets",ident,"--out",out/"art"])
            if a.art_only:
                if a.cast_art:
                    stage(ident,"cast-inventory",[studio.ROOT/"tools/cast_plan.py",ident,"--out",out/"cast"])
                    stage(ident,"cast-orders",[studio.ROOT/"tools/character_orders.py",ident,"--out",out/"art"])
                    stage(ident,"cast-concepts",[studio.ROOT/"tools/art.py","concepts",ident,"--cast-orders","--limit",str(a.cast_limit),"--revision",a.sdxl_revision,"--out",out/"art"],True)
                    stage(ident,"cast-contact-sheets",[studio.ROOT/"tools/art.py","sheets",ident,"--cast-orders","--out",out/"art"])
                stage(ident,"materials",[studio.ROOT/"tools/material_candidates.py",ident,"--out",out/"materials"])
                stage(ident,"sound-candidates",[studio.ROOT/"tools/sound_candidates.py",ident,"--out",out/"sounds"])
                continue
            if not a.smoke and (studio.episode_folder(ident)/"audio"/"score.json").exists():
                stage(ident,"score-audit",[studio.ROOT/"tools/score.py","verify",ident])
            if a.profile=="cinematic":
                stage(ident,"asset-audit",[studio.ROOT/"tools/produce.py","audit",ident,"--profile",a.profile])
            cmd=[studio.ROOT/"tools/produce.py","render",ident,"--out",out,"--godot",a.godot,"--profile",a.profile,"--resolution",a.resolution]
            if a.smoke:cmd+=["--smoke"]
            else:cmd+=["--revision",a.tts_revision,"--asr-revision",a.asr_revision,"--min-vram",str(a.min_vram)]
            stage(ident,"render",cmd,not a.smoke)
            name=produce.output_name(ident,a.profile,a.smoke,a.resolution)
            stage(ident,"accept",[studio.ROOT/"tools/acceptance.py",out/name]+(["--smoke"] if a.smoke else []))
            stage(ident,"visual-evidence",[studio.ROOT/"tools/visual_review.py","extract",out/name])
    finally:lock.unlink()

if __name__=="__main__":main()
