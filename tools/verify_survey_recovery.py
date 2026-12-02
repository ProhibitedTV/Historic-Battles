"""Validate previously accepted exact survey inputs before a hosted retry."""
import argparse,json
from pathlib import Path
import studio,production_quality as q,survey_cinematic as survey,material_pins,produce

EXACT_RECORDS={
    "scan-trees/forest.json":"f82d5bb685deb941bbbf42481d14aad42a419855c80828066dab731cdc8b561d",
    "scans/forest-ground/material.json":"313a349042cbdc43fe768423319b07c47f39fbd51de162c0100319bec15fadcf",
    "scans/tree-bark/material.json":"d7f5d9e14af03be1b8843184017ed4a5b2039694d73e8a040e1bec4562857047",
    "pilot-shot/acceptance.json":"776ae8c06c9b1ea2f70a1b4e7248ca68e2fbab5f0e86a7121d86ba9ef8cbefe9"}

def verify(root):
    # These are records from the exact immutable original artifact, not
    # self-declared replacement metadata for a regenerated forest/control.
    for name,digest in EXACT_RECORDS.items():
        if studio.digest(root/name)!=digest:raise ValueError("Changed original survey record: "+name)
    raw=root/"raw"
    soil=root/"scans/forest-ground"
    bark=root/"scans/tree-bark"
    forest=root/"scan-trees"
    tile=raw/"dgm1_32_438_5804_1_ni_2017.tif"
    if studio.digest(tile)!=survey.PIN:raise ValueError("Changed survey tile")
    maps={}
    for path,asset in ((soil,"Ground053"),(bark,"Bark001")):
        record=studio.read(path/"material.json")
        q.require_scan(record,asset)
        if studio.digest(path/"source.zip")!=record["archive_sha256"]:raise ValueError("Changed original scan archive")
        for name,digest in record["files"].items():
            if studio.digest(path/name)!=digest:raise ValueError("Changed scan map")
        maps[asset]=record
    trees=studio.read(forest/"forest.json")
    if trees["spec"]["bark"]!=maps["Bark001"] or trees["spec"]["geometry_policy"]!="dense-twig-crown-v3":raise ValueError("Wrong forest source")
    for row in trees["trees"]:
        name=row["file"]
        if Path(name).name!=name or studio.digest(forest/name)!=row["sha256"]:raise ValueError("Changed tree source")
    pilot=root/"pilot-shot"
    report=studio.read(pilot/"acceptance.json")
    q.validate(report,pilot/"survey-study.mp4",24,1920,1080)
    if report["view_preset"]!=2 or report["forest_candidate"]!=trees or report["material_candidate"]!=maps["Ground053"] or report.get("canopy_light") is not None:
        raise ValueError("Unmatched accepted HD control")
    return {"terrain_sha256":survey.PIN,"acquisition_sha256":studio.digest(raw/"acquisition.json"),
            "forest_sha256":studio.digest(forest/"forest.json"),"soil_sha256":studio.digest(soil/"material.json"),
            "bark_sha256":studio.digest(bark/"material.json"),"control_receipt_sha256":studio.digest(pilot/"acceptance.json"),
            "control_video_sha256":report["video_sha256"],"historical_approved":False,"publication_approved":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root",type=Path);p.add_argument("receipt",type=Path);a=p.parse_args()
    produce.write_json(a.receipt,verify(a.root))
