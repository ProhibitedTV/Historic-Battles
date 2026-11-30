"""Generate actual shot frame evidence and bind human review to exact video hash."""
import argparse,json,subprocess
from pathlib import Path
import studio

def extract(work,ffmpeg="ffmpeg"):
    data=studio.read(work/"provenance.json")
    if studio.digest(work/"preview.mp4")!=data["video_sha256"]:raise ValueError("Stale video")
    root=work/"visual-review";root.mkdir(exist_ok=True)
    evidence={}
    for name,sha in data["shots"].items():
        path=work/"shots"/name
        if studio.digest(path)!=sha:raise ValueError("Changed shot")
        dest=root/(path.stem+".jpg")
        subprocess.run([ffmpeg,"-nostdin","-v","error","-y","-i",str(path),"-vf","thumbnail=30,scale=640:-1","-frames:v","1","-q:v","2",str(dest)],check=True)
        evidence[dest.name]=studio.digest(dest)
    (root/"evidence.json").write_text(json.dumps({"video_sha256":data["video_sha256"],"frames":evidence},indent=2)+"\n")
def approve(work,reviewer,notes):
    data=studio.read(work/"provenance.json");root=work/"visual-review";e=studio.read(root/"evidence.json")
    if data["settings"]["profile"]!="cinematic" or data["settings"]["smoke"]:raise ValueError("Never approve prototype visual quality")
    if not reviewer.strip() or not notes.strip():raise ValueError("Review required")
    if studio.digest(work/"preview.mp4")!=data["video_sha256"] or e["video_sha256"]!=data["video_sha256"]:raise ValueError("Stale review")
    if set(e["frames"])!={Path(n).stem+".jpg" for n in data["shots"]}:raise ValueError("Incomplete evidence")
    for name,h in e["frames"].items():
        if studio.digest(root/name)!=h:raise ValueError("Changed evidence")
    (root/"review.json").write_text(json.dumps({"reviewer":reviewer,"notes":notes,"video_sha256":data["video_sha256"],"evidence_sha256":studio.digest(root/"evidence.json"),"visual_approved":True,"publication_approved":False},indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("action",choices=["extract","approve"]);p.add_argument("work",type=Path);p.add_argument("--reviewer",default="");p.add_argument("--notes",default="");a=p.parse_args()
    extract(a.work) if a.action=="extract" else approve(a.work,a.reviewer,a.notes)
