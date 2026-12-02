"""Editorial continuity checks and smooth perspective mix for the illustrative sequence."""
import array,math
SPF=1600
WEIGHTS=((.75,.27),(.62,.45),(.48,.53))
PURPOSES=("orient the viewer in the woodland","establish human scale and clothing","observe individual expression and materials")
def validate_cut(wide,medium,portrait,frames):
    shot=wide.get("composition") or {}
    if shot.get("paced") is not True or wide.get("preview_pacing") is not True or not 4<=shot.get("travel_m",0)<=6 or not 4<=shot.get("path_distance_m",0)<=8 or abs(shot.get("duration_s",0)-frames/30)>.001:
        raise ValueError("Unmotivated establishing camera pace")
    a=medium.get("directed_anchor");b=portrait.get("directed_anchor")
    layout=wide.get("botanical_diversity_native")
    if layout is not None and (len(layout)!=3 or any(len(v.get("layout_sha256",""))!=64 for v in layout) or layout!=medium.get("botanical_diversity_native") or layout!=portrait.get("botanical_diversity_native")):raise ValueError("Botanical layout changed across edit")
    if not isinstance(a,dict) or a!=b:raise ValueError("Actor anchor changed across cut")
    v=a.get("position_m",[])
    if len(v)!=3 or any(type(x) not in (int,float) or not math.isfinite(x) for x in v):raise ValueError("Invalid surveyed actor position")
    if not 0<=a.get("slope_deg",-1)<=12 or abs(v[1]-a["ground_m"]-.015)>.001 or a.get("yaw_deg")!=0 or type(a.get("candidate_index")) is not int or not 0<=a["candidate_index"]<19:raise ValueError("Invalid surveyed anchor")
def validate_performance(reports,frames):
    clocks=[r.get("edit_clock") or {} for r in reports]
    for i,clock in enumerate(clocks):
        if clock.get("start_frame")!=i*frames or clock.get("end_frame")!=(i+1)*frames:raise ValueError("Discontinuous environment clock")
    if clocks[0]["first_pose"] or clocks[0]["last_pose"]:raise ValueError("Unexpected establishing performance")
    a,b=clocks[1]["first_pose"],clocks[1]["last_pose"]
    c,d=clocks[2]["first_pose"],clocks[2]["last_pose"]
    if b!=c:raise ValueError("Skeletal pose discontinuity at cut")
    for pose,frame in zip((a,b,c,d),(0,frames,frames,2*frames)):
        if pose.get("performance_frame")!=frame or pose.get("bone_count",0)<1 or len(pose.get("pose_sha256",""))!=64 or pose.get("source_duration_s",0)<=0 or abs(pose["sample_seconds"]-pose["source_duration_s"]*frame/(2*frames))>1e-6:raise ValueError("Invalid performance sample")
        if any(pose[k]!=a[k] for k in ("clip","bone_count","source_duration_s")):raise ValueError("Changed performance source")
    if len({a["pose_sha256"],b["pose_sha256"],d["pose_sha256"]})<2:raise ValueError("Static performance")
    return {"boundary_pose_sha256":b["pose_sha256"],"source_duration_s":a["source_duration_s"],"performance_duration_s":2*frames/30,"continuous_environment_frames":3*frames}
def mix_perspective(wind,leaves,rows):
    if len(rows)!=3 or any(type(r["frames"]) is not int or r["frames"]<12 for r in rows):raise ValueError("Expected three directed shots")
    n=sum(r["frames"] for r in rows)*SPF
    if len(wind)!=2*n or len(leaves)!=2*n:raise ValueError("Picture/audio clock mismatch")
    cuts=(rows[0]["frames"]*SPF,(rows[0]["frames"]+rows[1]["frames"])*SPF)
    half=9600
    result=array.array("h")
    for i in range(n):
        w,l=WEIGHTS[0 if i<cuts[0] else 1 if i<cuts[1] else 2]
        for j,cut in enumerate(cuts):
            if cut-half<=i<cut+half:
                t=(i-cut+half)/(2*half);t=t*t*(3-2*t)
                w,l=(a+(b-a)*t for a,b in zip(WEIGHTS[j],WEIGHTS[j+1]))
                break
        for c in (0,1):
            k=2*i+c
            # Leave room for the subsequent bounded loudness normalization.
            result.append(max(-32768,min(32767,round(w*wind[k]+l*leaves[k]))))
    return result
def cut_receipt(reports,rows):
    start=0;shots=[]
    for i,row in enumerate(rows):
        shots.append({"id":row["id"],"first_frame":start,"end_frame_exclusive":start+row["frames"],"purpose":PURPOSES[i],"wind_weight":WEIGHTS[i][0],"foliage_weight":WEIGHTS[i][1]})
        start+=row["frames"]
    return {"shots":shots,"actor_anchor":reports[1]["directed_anchor"],"perspective_crossfade_samples":19200,"continuous_generated_sources":True,"field_recordings":False,"animation_continuity_verified":True,"performance":validate_performance(reports,rows[0]["frames"]),"visual_approved":False}
