"""Produce compact hash-bound review packet, not publication approval."""
import argparse,json,zipfile
from pathlib import Path
import studio
def pack(root):
    files=[]
    for pattern in ("art/**/contact-*.jpg","art/**/concept.json","materials/**/material.json","materials/**/basecolor.png","materials/**/normal.png","materials/**/roughness.png","forest/forest.json","sourced/**/material.json","sounds/**/*.json","survey/render/*.png","survey/render/acceptance.json","survey/survey-stats.json","cast/**/cast-summary.json","storyboards/**/storyboard-ledger.json","night-plan.json"):
        files.extend(p for p in root.glob(pattern) if p.is_file())
    paths=sorted(set(files))
    concepts=[p for p in paths if p.name=="concept.json"]
    if len(concepts)!=38:raise ValueError("Incomplete pilot concept review: "+str(len(concepts)))
    for p in concepts:
        if studio.digest(p.with_name("concept.png"))!=studio.read(p)["sha256"]:raise ValueError("Concept checksum mismatch")
    forest=studio.read(root/"forest"/"forest.json")
    for row in forest["trees"]:
        if studio.digest(root/"forest"/row["file"])!=row["sha256"]:raise ValueError("Forest checksum mismatch")
    manifest={"status":"candidate-review-only","files":{p.relative_to(root).as_posix():studio.digest(p) for p in paths},"concept_count":len(concepts)}
    dest=root/"review-packet.zip";tmp=dest.with_suffix(".tmp")
    with zipfile.ZipFile(tmp,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for p in paths:z.write(p,p.relative_to(root).as_posix())
        z.writestr("review-index.json",json.dumps(manifest,indent=2))
    tmp.replace(dest)
    print(dest)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,required=True);a=p.parse_args();pack(a.root.resolve())
