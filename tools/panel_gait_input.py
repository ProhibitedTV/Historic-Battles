"""Load independently accepted native gait and standing-cloth witnesses.
Do not treat a green diagnostic job or asserted boolean as acceptance.
"""
import hashlib,json,math
from pathlib import Path
import numpy as np

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def check_panel(root,pin):
    root=Path(root)
    r=json.loads((root/"tunic-simulation.json").read_text())
    if r.get("source_sha256")!=pin or r.get("technical_pass") is not True or r.get("settling_pass") is not True or r.get("gait_mode",False) is not False or r.get("publication_approved") is not False:
        raise ValueError("Independent standing panel has not passed")
    first,last=r["motion_start"],r["motion_end"]
    if last-first!=144:raise ValueError("Unexpected standing panel duration")
    rows=r["samples"]
    settled=[x for x in rows if first-12<=x["frame"]<first]
    motion=[x for x in rows if first<=x["frame"]<=last]
    if [x["frame"] for x in settled]!=list(range(first-12,first)) or [x["frame"] for x in motion]!=list(range(first,last+1)):
        raise ValueError("Incomplete standing panel evidence")
    if any(not math.isfinite(x[key]) or not 0<=x[key]<=limit for x in settled for key,limit in (("rms_velocity_m_s",.03),("maximum_velocity_m_s",.12))):
        raise ValueError("Standing panel did not settle")
    if any(x[k]!=0 for x in motion for k in ("body_intersections","self_intersections")):
        raise ValueError("Penetrating standing panel")
    if sha(root/"panel-deformation.npz")!=r.get("cache_sha256"):raise ValueError("Standing panel cache changed")
    return r

def load_gait(root,panel,pin,names):
    check_panel(panel,pin)
    root=Path(root);r=json.loads((root/"walking.json").read_text())
    if r.get("source_sha256")!=pin or r.get("fps")!=30 or r.get("technical_pass") is not True or r.get("publication_approved") is not False:
        raise ValueError("Independent gait not technically accepted")
    rows=r["samples"]
    if [x["frame"] for x in rows]!=list(range(1,146)):raise ValueError("Incomplete gait")
    for row in rows:
        for s in ("L","R"):
            f=row["feet"][s]
            residual=f["joint_residual_m"];height=f["sole_min_height_m"]
            drift=f["stance_max_planar_drift_m"];cumulative=f["stance_cumulative_planar_drift_m"]
            if not all(math.isfinite(x) for x in (residual,height,drift,cumulative)) or not 0<=residual<=.001 or height<-.003 or f["planted"] and (abs(height)>.010 or not 0<=drift<=.003 or not 0<=cumulative<=.010):
                raise ValueError("Gait contact gate failed")
    for s in ("L","R"):
        states=[row["feet"][s]["planted"] for row in rows]
        if sum(states)<50 or sum(not x for x in states)<25 or sum(a!=b for a,b in zip(states,states[1:]))<4:
            raise ValueError("No alternating stance and swing evidence")
    p=root/"gait-poses.npz"
    if sha(p)!=r.get("pose_cache_sha256"):raise ValueError("Changed gait cache")
    with np.load(p,allow_pickle=False) as z:
        matrices=z["matrix_basis"];joints=z["joints_world_m"]
        if list(z["bone_names"])!=list(names) or len(set(names))!=163 or matrices.shape!=(145,163,4,4) or joints.shape!=(145,163,3) or not np.array_equal(z["source_frames"],np.arange(1,146)) or not np.array_equal(z["fps"],[30]) or not np.isfinite(matrices).all() or not np.isfinite(joints).all():
            raise ValueError("Incomplete or invalid exact gait matrix samples")
    return matrices,joints,r
