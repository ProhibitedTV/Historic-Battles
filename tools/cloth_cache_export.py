"""Convert only a technically accepted exact-source cloth cache for Godot.
No interpolation, no looping, no historical or visual promotion.
"""
import argparse,json,hashlib,struct,math
from pathlib import Path
import numpy as np
PINS={"motion":"8d4fae684c5e46034babe71bbe943b35e9dece38a8c9222ff746364f5adda19c","wrap":"2836b45f631a97ebc29e2d6de129496ad4b7753bbb0c9765906c28a7ab9846df"}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def convert(root,out):
    receipt_path=root/"simulation.json"
    r=json.loads(receipt_path.read_text())
    if r.get("sources")!=PINS or r.get("technical_pass") is not True or r.get("cache_exported") is not True or r.get("settling_pass") is not True or r.get("publication_approved") is not False:
        raise ValueError("Simulation not technically accepted or wrong sources")
    source=root/"cloth-deformation.npz"
    if sha(source)!=r["cache_sha256"]:raise ValueError("Changed cache")
    start,end=r["motion_start"],r["motion_end"]
    gate={"window_frames":12,"maximum_rms_velocity_m_s":.03,"maximum_vertex_velocity_m_s":.12}
    settled=[x for x in r["samples"] if start-12<=x["frame"]<start]
    if r.get("settling_gate")!=gate or [x["frame"] for x in settled]!=list(range(start-12,start)):
        raise ValueError("Incomplete settling stability witness")
    for row in settled:
        for key,limit in (("rms_velocity_m_s",.03),("maximum_velocity_m_s",.12)):
            value=row.get(key,float("nan"))
            if not math.isfinite(value) or not 0<=value<=limit:raise ValueError("Cloth has not gravity-settled")
    rows=[x for x in r["samples"] if x["frame"]>=start]
    if [x["frame"] for x in rows]!=list(range(start,end+1)) or any(x[k]!=0 for x in rows for k in ("body_intersections","underlayer_intersections","self_intersections")):
        raise ValueError("Incomplete or penetrating playback samples")
    with np.load(source,allow_pickle=False) as d:
        p=d["positions"];tri=d["triangles"];uv=d["uv"];frames=d["frames"];fps=d["fps"]
    actor_path=root/"actor-samples.json"
    actor=json.loads(actor_path.read_text())
    n=len(rows)
    joints=np.asarray(actor.get("joints_godot_m"),dtype=float)
    if actor.get("schema")!=1 or actor.get("source_sha256")!=PINS["motion"] or actor.get("simulation_sha256")!=sha(receipt_path) or actor.get("fps")!=30 or actor.get("publication_approved") is not False:
        raise ValueError("Actor samples do not bind exact simulation and source")
    if not all(math.isfinite(actor.get(k,float("nan"))) for k in ("source_start_seconds","source_end_seconds")) or abs(actor["source_end_seconds"]-actor["source_start_seconds"]-(n-1)/30)>1e-6:
        raise ValueError("Wrong exact actor timestamp interval")
    if len(set(actor.get("bone_names",[])))!=163 or joints.shape!=(n,163,3) or not np.isfinite(joints).all() or actor["source_frame_end"]-actor["source_frame_start"]!=n-1:
        raise ValueError("Incomplete native actor samples")
    if not 141<=n<=148 or p.shape!=(n,3321,3) or tri.shape!=(6400,3) or uv.shape!=(3321,2) or not np.array_equal(frames,np.arange(start,end+1)) or not np.array_equal(fps,[30]):
        raise ValueError("Unexpected native cloth inventory")
    if not np.issubdtype(tri.dtype,np.integer) or tri.min()<0 or tri.max()>=3321 or not np.isfinite(p).all() or not np.isfinite(uv).all():
        raise ValueError("Invalid cloth geometry")
    # Right-handed Blender Z-up to Godot Y-up. Godot uses clockwise
    # front winding; preserve geometric normals from original CCW triangles.
    pos=p[:,:,[0,2,1]].copy();pos[:,:,2]*=-1
    uv=uv.copy();uv[:,1]=1-uv[:,1]
    normals=[]
    for v in pos:
        cross=np.cross(v[tri[:,1]]-v[tri[:,0]],v[tri[:,2]]-v[tri[:,0]])
        if np.any(np.linalg.norm(cross,axis=1)<1e-10):raise ValueError("Degenerate simulated face")
        normal=np.zeros_like(v)
        for j in range(3):np.add.at(normal,tri[:,j],cross)
        norm=np.linalg.norm(normal,axis=1)
        if np.any(norm<1e-10):raise ValueError("Degenerate vertex normal")
        normals.append(normal/norm[:,None])
    out.mkdir(parents=True,exist_ok=False)
    dest=out/"cloth.bin"
    with dest.open("wb") as f:
        f.write(struct.pack("<4sIIII",b"HBC1",3321,6400*3,n,30))
        f.write(np.asarray(tri[:,[0,2,1]],dtype="<u4").tobytes())
        f.write(np.asarray(uv,dtype="<f4").tobytes())
        for v,norm in zip(pos,normals):
            f.write(np.asarray(v,dtype="<f4").tobytes());f.write(np.asarray(norm,dtype="<f4").tobytes())
    (out/"actor-samples.json").write_bytes(actor_path.read_bytes())
    meta={"actor_start_seconds":actor["source_start_seconds"],"actor_end_seconds":actor["source_end_seconds"],"actor_samples_sha256":sha(actor_path),"actor_sha256":PINS["motion"],"schema":1,"source_receipt_sha256":sha(receipt_path),"source_cache_sha256":sha(source),"binary_sha256":sha(dest),"sources":PINS,"frames":n,"fps":30,"technical_pass":True,"settling_pass":True,"settling_gate":r["settling_gate"],"visual_approved":False,"publication_approved":False}
    (out/"cloth.json").write_text(json.dumps(meta,indent=2)+"\n")
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("source",type=Path);a.add_argument("out",type=Path);o=a.parse_args();convert(o.source,o.out)
