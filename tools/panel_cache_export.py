"""Convert the new panel candidate without changing the accepted wrap adapter.
Only actual all-frame, collision-free and settled panel samples are eligible.
"""
import argparse,hashlib,json,math,struct
from pathlib import Path
import numpy as np
from panel_render_charts import render_charts
PIN="8d4fae684c5e46034babe71bbe943b35e9dece38a8c9222ff746364f5adda19c"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_physics(r):
    """Independently recheck the complete measured dressing/settling witness."""
    if r.get("source_sha256")!=PIN or r.get("technical_pass") is not True or r.get("settling_pass") is not True or r.get("publication_approved") is not False:
        raise ValueError("Panel not technically accepted")
    start,end=r["motion_start"],r["motion_end"]
    if end-start!=144 or r.get("fps")!=30:raise ValueError("Incorrect motion length or rate")
    samples=r["samples"]
    settled=[x for x in samples if start-12<=x["frame"]<start]
    motion=[x for x in samples if start<=x["frame"]<=end]
    if [x["frame"] for x in settled]!=list(range(start-12,start)) or [x["frame"] for x in motion]!=list(range(start,end+1)):
        raise ValueError("Incomplete physics evidence")
    for x in settled:
        for key,limit in (("rms_velocity_m_s",.03),("maximum_velocity_m_s",.12)):
            if not math.isfinite(x[key]) or not 0<=x[key]<=limit:raise ValueError("Unsettled panel")
    if r.get("gait_mode",False):
        error=r.get("standing_dressing_joint_error_m",float("nan"))
        if start!=256 or r.get("dressing_transition_frames")!=[46,135] or not math.isfinite(error) or not 0<=error<=1e-5:
            raise ValueError("Invalid accepted-standing dressing correspondence")
        if [x["frame"] for x in samples]!=list(range(1,end+1)):
            raise ValueError("Incomplete dressing transition evidence")
        if any(x[key]!=0 for x in settled for key in ("body_intersections","self_intersections")):
            raise ValueError("Intersecting final settling window")
        for key in ("body_intersections","self_intersections"):
            if r.get("dressing_transition_max_"+key)!=max(x[key] for x in samples[:start-1]):
                raise ValueError("Dressing contact summary contradicts measured samples")
    if any(x[key]!=0 for x in motion for key in ("body_intersections","self_intersections")):
        raise ValueError("Penetrating panel")
    return start,end
def convert(root,out):
    root,out=Path(root),Path(out)
    receipt=root/"tunic-simulation.json";r=json.loads(receipt.read_text())
    start,end=validate_physics(r)
    source=root/"panel-deformation.npz";actor=root/"measured-actor.glb"
    if sha(source)!=r.get("cache_sha256") or sha(actor)!=r.get("actor_sha256"):raise ValueError("Changed measured candidate")
    with np.load(source,allow_pickle=False) as d:
        p,tri,uv,joints,names,frames,fps=(d[k] for k in ("positions","triangles","uv","joints","bone_names","frames","fps"))
    n=145;nv=r["vertices"];nt=r["triangles"]
    if not 0<nv<=100000 or not 0<nt<=200000 or p.shape!=(n,nv,3) or tri.shape!=(nt,3) or uv.shape!=(nv,2) or joints.shape!=(n,163,3) or len(names)!=163 or len(set(names))!=163 or not np.array_equal(frames,np.arange(start,end+1)) or not np.array_equal(fps,[30]):raise ValueError("Invalid panel cache inventory")
    if not all(np.isfinite(x).all() for x in (p,uv,joints)) or not np.issubdtype(tri.dtype,np.integer) or tri.min()<0 or tri.max()>=nv:raise ValueError("Invalid cache values")
    raw=actor.read_bytes();length=struct.unpack_from("<I",raw,12)[0];doc=json.loads(raw[20:20+length])
    if len(doc.get("animations",[]))!=1 or len(doc.get("skins",[]))!=1 or len(doc["skins"][0]["joints"])!=163:raise ValueError("Changed exact actor inventory")
    if any("IndependentTwoPanelTunic" in node.get("name","") or "GravityDrapedPanelTunic" in node.get("name","") for node in doc["nodes"]):raise ValueError("Rigid or duplicate cloth embedded in actor")
    inputs=[doc["accessors"][s["input"]] for s in doc["animations"][0]["samplers"]]
    first=min(a["min"][0] for a in inputs);last=max(a["max"][0] for a in inputs)
    if not math.isfinite(first) or not math.isfinite(last) or abs(last-first-144/30)>1e-6:raise ValueError("Wrong exact exported actor clock")
    pos=p[:,:,[0,2,1]].copy();pos[:,:,2]*=-1
    joint=joints[:,:,[0,2,1]].copy();joint[:,:,2]*=-1
    physical,render_tri,uv,chart_report=render_charts(tri,nv)
    uv[:,1]=1-uv[:,1]
    render_nv=len(physical)
    out.mkdir(parents=True,exist_ok=False)
    dest=out/"cloth.bin"
    with dest.open("wb") as f:
        f.write(struct.pack("<4sIIII",b"HBC1",render_nv,nt*3,n,30))
        f.write(np.asarray(render_tri[:,[0,2,1]],dtype="<u4").tobytes());f.write(np.asarray(uv,dtype="<f4").tobytes())
        for v in pos:
            cross=np.cross(v[tri[:,1]]-v[tri[:,0]],v[tri[:,2]]-v[tri[:,0]])
            if np.any(np.linalg.norm(cross,axis=1)<1e-10):raise ValueError("Degenerate panel face")
            normal=np.zeros_like(v)
            for j in range(3):np.add.at(normal,tri[:,j],cross)
            norm=np.linalg.norm(normal,axis=1)
            if np.any(norm<1e-10):raise ValueError("Degenerate panel normal")
            f.write(np.asarray(v[physical],dtype="<f4").tobytes());f.write(np.asarray((normal/norm[:,None])[physical],dtype="<f4").tobytes())
    witness=out/"actor-samples.json"
    witness.write_text(json.dumps({"bone_names":names.tolist(),"joints_godot_m":joint.tolist(),"source_start_seconds":first,"source_end_seconds":last,"fps":30,"publication_approved":False},separators=(",",":"))+"\n")
    meta={"schema":1,"technical_pass":True,"settling_pass":True,"publication_approved":False,"visual_approved":False,"frames":n,"fps":30,"binary_sha256":sha(dest),"actor_sha256":sha(actor),"actor_samples_sha256":sha(witness),"actor_start_seconds":first,"actor_end_seconds":last,"source_receipt_sha256":sha(receipt),"source_cache_sha256":sha(source),"gait_mode":r.get("gait_mode",False),"render_chart_report":chart_report}
    (out/"cloth.json").write_text(json.dumps(meta,indent=2)+"\n")
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("source");a.add_argument("output");args=a.parse_args();convert(args.source,args.output)
