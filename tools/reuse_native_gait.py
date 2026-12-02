"""Verify the exact native grounded-walk archive before reuse.
Reuse is technical only, not visual approval.
"""
import argparse,hashlib,io,json,math,zipfile
from pathlib import Path
import numpy as np
ZIP_SHA="cddc7a7ea0959d9969619d63bc80b9d25ad14a9e815aa7002747f7824bc14fc7"
SOURCE_SHA="8d4fae684c5e46034babe71bbe943b35e9dece38a8c9222ff746364f5adda19c"
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(path,out):
    path,out=Path(path),Path(out)
    if sha(path.read_bytes())!=ZIP_SHA:raise ValueError("Gait archive digest mismatch")
    with zipfile.ZipFile(path) as z:
        r=json.loads(z.read("walking.json"))
        if r.get("source_sha256")!=SOURCE_SHA or r.get("technical_pass") is not True or r.get("visual_approved") is not False or r.get("publication_approved") is not False or r.get("fps")!=30:raise ValueError("Wrong gait acceptance or source")
        rows=r["samples"]
        if [x["frame"] for x in rows]!=list(range(1,146)):raise ValueError("Incomplete gait frames")
        for row in rows:
            for s in ("L","R"):
                f=row["feet"][s]
                e,h,d,c=[f[k] for k in ("joint_residual_m","sole_min_height_m","stance_max_planar_drift_m","stance_cumulative_planar_drift_m")]
                if not all(math.isfinite(x) for x in (e,h,d,c)) or not 0<=e<=.001 or h<-.003 or f["planted"] and (abs(h)>.010 or not 0<=d<=.003 or not 0<=c<=.010):raise ValueError("Gait contact rejected")
        cache=z.read("gait-poses.npz")
        if sha(cache)!=r["pose_cache_sha256"]:raise ValueError("Changed pose cache")
        with np.load(io.BytesIO(cache),allow_pickle=False) as d:
            names=d["bone_names"];m=d["matrix_basis"];j=d["joints_world_m"]
            if len(names)!=163 or len(set(names))!=163 or m.shape!=(145,163,4,4) or j.shape!=(145,163,3) or not np.isfinite(m).all() or not np.isfinite(j).all() or not np.array_equal(d["source_frames"],np.arange(1,146)) or not np.array_equal(d["fps"],[30]):raise ValueError("Incomplete exact gait matrix inventory")
        expected=[f"frames/frame-{i:04d}.png" for i in range(49)]
        hashes=r["diagnostic_frame_hashes"]
        if len(hashes)!=49 or [x["frame"] for x in r["full_body_framing"]]!=list(range(1,146,3)):raise ValueError("Incomplete camera evidence")
        for f in r["full_body_framing"]:
            if not all(math.isfinite(f[k]) and .02<=f[k]<=.98 for k in ("min_x","max_x","min_y","max_y")):raise ValueError("Cropped gait")
        for name in expected:
            if sha(z.read(name))!=hashes[Path(name).name]:raise ValueError("Changed diagnostic frame")
        out.mkdir(parents=True,exist_ok=False)
        for name in ("walking.json","gait-poses.npz","diagnostic-motion.mp4",*expected):
            dest=out/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(name))
    print("REUSED_NATIVE_GAIT",145,163,"visual_approved=false")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("archive");p.add_argument("out");a=p.parse_args();verify(a.archive,a.out)
