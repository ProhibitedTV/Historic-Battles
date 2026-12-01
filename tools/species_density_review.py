"""Measure actual exported leaf distribution in two orthogonal crown projections."""
import json,struct,sys
from pathlib import Path
import studio,produce
def metrics(path):
    import numpy as np
    blob=path.read_bytes();length,tag=struct.unpack_from("<I4s",blob,12)
    if tag!=b"JSON":raise ValueError("Invalid GLB")
    doc=json.loads(blob[20:20+length]);data=blob[28+length:]
    primitive=doc["meshes"][0]["primitives"][1];acc=doc["accessors"][primitive["attributes"]["POSITION"]];view=doc["bufferViews"][acc["bufferView"]]
    if acc["type"]!="VEC3" or acc["componentType"]!=5126 or acc["count"]%3:raise ValueError("Invalid leaf geometry")
    v=np.frombuffer(data,dtype="<f4",count=acc["count"]*3,offset=view.get("byteOffset",0)+acc.get("byteOffset",0)).reshape(-1,3,3).mean(axis=1)
    return {"leaf_triangles":len(v),"projected_cells_025m":[len(np.unique(np.floor(v[:,[axis,1]]/.25),axis=0)) for axis in (0,2)]}
def compare(baseline,candidate):
    b,c=[studio.read(p/"species.json") for p in (baseline,candidate)]
    result={}
    for row in c["species"]:
        name=row["id"];old=next(r for r in b["species"] if r["id"]==name)
        a,z=[metrics(p/(name+".glb")) for p in (baseline,candidate)]
        if studio.digest(candidate/row["file"])!=row["sha256"] or studio.digest(baseline/old["file"])!=old["sha256"]:raise ValueError("Changed species assets")
        if row["leaf_count"]!=3*old["leaf_count"] or z["leaf_triangles"]!=3*a["leaf_triangles"]:raise ValueError("Unexpected dense foreground budget")
        if any(y<=x for x,y in zip(a["projected_cells_025m"],z["projected_cells_025m"])):raise ValueError("Dense candidate did not improve projected crown coverage")
        result[name]={"baseline":a,"dense":z}
    report={"status":"measured-dense-foreground-candidate","species":result,"visual_approved":False,"production_approved":False}
    produce.write_json(candidate/"density-review.json",report);return report
if __name__=="__main__":print(compare(Path(sys.argv[1]),Path(sys.argv[2])))
