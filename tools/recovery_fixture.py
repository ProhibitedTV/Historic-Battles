"""Exercise actual cached render recovery and independent episode scaffolds."""
import argparse,subprocess,sys,tempfile
from pathlib import Path
import studio,produce

def run_recovery(work,output,godot):
    data=studio.read(work/"provenance.json")
    before={p.name:studio.digest(p) for p in (work/"shots").glob("*.mp4")}
    originals={p.name:p.stat().st_mtime_ns for p in (work/"shots").glob("*.mp4")}
    victim=work/"shots"/"evidence.mp4"
    victim.write_bytes(b"deliberately corrupted acceptance fixture")
    cmd=[sys.executable,str(studio.ROOT/"tools/produce.py"),"render","009-teutoburg-forest","--smoke","--godot",godot,"--out",str(output)]
    result=subprocess.run(cmd,capture_output=True,text=True,check=True)
    print(result.stdout)
    native=[line for line in result.stdout.splitlines() if line.startswith("RUN") and "--write-movie" in line]
    if len(native)!=1 or "evidence" not in native[0]:raise ValueError("Expected only corrupted shot to rerender")
    after={p.name:studio.digest(p) for p in (work/"shots").glob("*.mp4")}
    if before!=after:raise ValueError("Rebuilt clip differs from accepted baseline")
    for path in (work/"shots").glob("*.mp4"):
        if path!=victim and path.stat().st_mtime_ns!=originals[path.name]:raise ValueError("Unaffected cache overwritten")
    if studio.digest(work/"preview.mp4")!=data["video_sha256"]:raise ValueError("Final recovered video differs")
    result=subprocess.run(cmd,capture_output=True,text=True,check=True)
    if any("--write-movie" in line for line in result.stdout.splitlines() if line.startswith("RUN")):raise ValueError("Warm cache rerendered")
    if studio.digest(work/"preview.mp4")!=data["video_sha256"]:raise ValueError("Warm delivery differs")
    from acceptance import accept
    accept(work,True)
    print("Recovered one corrupt shot; warm render used all five cached clips")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--godot",required=True);a=p.parse_args();run_recovery(a.out/"009-teutoburg-forest-smoke",a.out,a.godot)
