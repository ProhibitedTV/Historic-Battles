"""Create a portable evidence packet for a completed landscape pilot, never grant approval."""
import argparse,json,zipfile
from pathlib import Path
import studio,produce,production_quality

DELIVERY=("film.mp4","captions.srt","thumbnail.jpg","review.txt","description.txt","acceptance.json")
def build(work,out):
    work=work.resolve();out=out.resolve()
    complete=studio.read(work/"complete.json")
    if complete.get("state")!="complete-candidate" or complete.get("publication_approved") is not False or set(complete.get("files",{}))!=set(DELIVERY):raise ValueError("Expected complete unapproved candidate")
    if complete.get("plan_sha256")!=studio.digest(work/"plan.json"):raise ValueError("Plan changed")
    for name,digest in complete["files"].items():
        if studio.digest(work/name)!=digest:raise ValueError("Changed delivery: "+name)
    report=studio.read(work/"acceptance.json")
    if report.get("status")!="technical-pilot-pass" or report.get("visual_policy")!=production_quality.POLICY or report.get("video_sha256")!=complete["files"]["film.mp4"] or report.get("publication_approved") is not False:raise ValueError("Unexpected production acceptance")
    if report.get("plan_sha256")!=complete["plan_sha256"]:raise ValueError("Acceptance plan mismatch")
    w,h=report["resolution"]
    rows=report["shots"]
    if not rows or len({studio.slug(r["id"]) for r in rows})!=len(rows) or sum(r["frames"] for r in rows)!=report["frames"]:raise ValueError("Invalid shot inventory")
    names=["plan.json","complete.json",*[n for n in DELIVERY if n!="film.mp4"]]
    for row in rows:
        prefix="studies/"+row["id"]+"/"
        clip=work/(prefix+"survey-study.mp4")
        receipt=production_quality.verify(clip,row["frames"],w,h)
        if receipt!=row.get("visual_acceptance") or studio.digest(clip)!=row.get("video_sha256"):raise ValueError("Shot evidence differs from final film: "+row["id"])
        names.extend(prefix+n for n in ("acceptance.json","review-sheet.png"))
    manifest={"status":"review-packet","publication_approved":False,"film_sha256":complete["files"]["film.mp4"],"frames":report["frames"],"resolution":[w,h],"files":{n:studio.digest(work/n) for n in names}}
    out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists():raise ValueError("Review packet already exists; preserve previous evidence")
    tmp=out.with_suffix(out.suffix+".tmp")
    try:
        with zipfile.ZipFile(tmp,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for name in names:z.write(work/name,name)
            z.writestr("review-packet.json",json.dumps(manifest,indent=2)+"\n")
        with zipfile.ZipFile(tmp) as z:
            import hashlib
            for name,digest in manifest["files"].items():
                if hashlib.sha256(z.read(name)).hexdigest()!=digest:raise ValueError("Packet verification failed: "+name)
        tmp.replace(out)
    finally:
        if tmp.exists():tmp.unlink()
    return {"packet":str(out),"sha256":studio.digest(out),"film_sha256":manifest["film_sha256"],"files":len(names),"publication_approved":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("work",type=Path);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    print(json.dumps(build(a.work,a.out),indent=2))
