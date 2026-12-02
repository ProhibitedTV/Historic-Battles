"""Independent procedural walking audition on the sealed 163-joint actor.

Explicit planted-foot targets, analytic two-bone IK, and evaluated sole
measurements. No motion-capture or historical performance claim.
"""
import bpy,sys,json,hashlib,math
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from pathlib import Path
from mathutils import Vector,Matrix
source,out=map(Path,sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=False)
PIN="8d4fae684c5e46034babe71bbe943b35e9dece38a8c9222ff746364f5adda19c"
if hashlib.sha256(source.read_bytes()).hexdigest()!=PIN:raise ValueError("Changed source")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.render.fps=30;scene.render.fps_base=1
bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
rigs=[o for o in scene.objects if o.type=="ARMATURE"]
if len(rigs)!=1 or len(rigs[0].data.bones)!=163:raise ValueError("Changed rig")
rig=rigs[0];bones=rig.pose.bones;body=bpy.data.objects["MakeHumanBody"]
scene.frame_set(1);bpy.context.view_layer.update()
def world(name):return rig.matrix_world@bones[name].matrix
def point(name):return world(name).translation
def set_world(name,m):
    bones[name].matrix=rig.matrix_world.inverted()@m
    bpy.context.view_layer.update()
def aim(name,from_direction,to_direction):
    m=world(name);pivot=m.translation.copy()
    rot=from_direction.rotation_difference(to_direction).to_matrix().to_4x4()
    set_world(name,Matrix.Translation(pivot)@rot@Matrix.Translation(-pivot)@m)
def verts():
    ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return [ev.matrix_world@v.co for v in ev.data.vertices]
initial=verts();feet={s:point("foot."+s).copy() for s in ("L","R")}
sole={}
for s,p in feet.items():
    ids=[i for i,v in enumerate(initial) if abs(v.x-p.x)<.12 and abs(v.y-p.y)<.25 and v.z<.022]
    if len(ids)<10:raise ValueError("Could not survey actual sole vertices")
    sole[s]=ids
ground=min(initial[i].z for ids in sole.values() for i in ids)
foot_height={s:p.z-min(initial[i].z for i in sole[s])+ground for s,p in feet.items()}
# Moderate ordinary walking, narrower stance, continuous root translation.
speed=.60;period=1.20;stance=.62;lift=.085
rows=[];poses=[];joint_samples=[];previous={};stance_origin={}
def target(s,t):
    offset=0. if s=="L" else period*.5
    phase=t+offset;k=math.floor(phase/period);u=phase/period-k
    start=k*period-offset
    fixed_y=-speed*(start+period*stance*.5)
    if u<stance:return Vector((.100 if s=="L" else -.100,fixed_y,foot_height[s])),True
    v=(u-stance)/(1-stance);smooth=v*v*(3-2*v)
    return Vector((.100 if s=="L" else -.100,fixed_y-speed*period*smooth,foot_height[s]+lift*math.sin(math.pi*v)**2)),False
def solve_leg(s,goal):
    upper,lower,foot=("upperleg01."+s,"lowerleg01."+s,"foot."+s)
    h,k,a=point(upper),point(lower),point(foot)
    l1=(k-h).length;l2=(a-k).length
    d=goal-h;distance=d.length
    if not abs(l1-l2)+1e-5<distance<l1+l2-1e-5:raise ValueError("Unreachable foot plant")
    n=d.normalized();forward=Vector((0,-1,0))
    bend=(forward-n*forward.dot(n)).normalized()
    along=(l1*l1-l2*l2+distance*distance)/(2*distance)
    knee=h+n*along+bend*math.sqrt(max(0,l1*l1-along*along))
    aim(upper,k-h,knee-h)
    k,a=point(lower),point(foot)
    aim(lower,a-k,goal-k)
    return (point(foot)-goal).length
def write():
    (out/"walking.json").write_text(json.dumps({"source_sha256":PIN,"fps":30,"speed_m_s":speed,"period_s":period,
      "stance_fraction":stance,"sole_vertices":{s:len(v) for s,v in sole.items()},"ground_m":ground,"samples":rows,
      "visual_approved":False,"historical_approved":False,"publication_approved":False},indent=2)+"\n")
for frame in range(1,146):
    scene.frame_set(frame);bpy.context.view_layer.update()
    t=(frame-1)/30
    ref_feet={s:world("foot."+s).copy() for s in feet}
    root=world("root");root.translation+=Vector((0,-speed*t,-.060+.012*math.cos(4*math.pi*t/period)))
    set_world("root",root)
    row={"frame":frame,"time_s":t,"root_y_m":root.translation.y,"feet":{}}
    for s in feet:
        goal,planted=target(s,t)
        residual=solve_leg(s,goal)
        foot=ref_feet[s];foot.translation=point("foot."+s);set_world("foot."+s,foot)
        row["feet"][s]={"target_m":list(goal),"planted":planted,"joint_residual_m":residual}
    # Counter-swing upper arms from the source, with a relaxed baseline.
    for s in feet:
        upper="upperarm01."+s;lower="lowerarm01."+s
        axis=(point(lower)-point(upper)).normalized()
        phase=2*math.pi*(t/period+(.5 if s=="R" else 0))
        desired=Vector((.18 if s=="L" else -.18,.25*math.sin(phase),-1)).normalized()
        aim(upper,axis,desired)
    current=verts()
    for s in feet:
        pts=[current[i] for i in sole[s]];record=row["feet"][s]
        record["sole_min_height_m"]=min(v.z for v in pts)-ground
        record["stance_max_planar_drift_m"]=max((Vector((v.x,v.y))-Vector((q.x,q.y))).length for v,q in zip(pts,previous[s][1])) if record["planted"] and s in previous and previous[s][0] else 0.
        if record["planted"]:
            if s not in previous or not previous[s][0]:stance_origin[s]=[v.copy() for v in pts]
            record["stance_cumulative_planar_drift_m"]=max((Vector((v.x,v.y))-Vector((q.x,q.y))).length for v,q in zip(pts,stance_origin[s]))
        else:
            record["stance_cumulative_planar_drift_m"]=0.
        previous[s]=(record["planted"],pts)
    rows.append(row);poses.append({p.name:p.matrix_basis.copy() for p in bones});joint_samples.append([tuple(point(p.name)) for p in bones])
    if frame%10==0 or frame==145:write()
# Technical gait gate separate from garment/scene acceptance.
valid=all(f["joint_residual_m"]<=.001 and f["sole_min_height_m"]>=-.003 and (not f["planted"] or (abs(f["sole_min_height_m"])<=.010 and f["stance_max_planar_drift_m"]<=.003 and f["stance_cumulative_planar_drift_m"]<=.010)) for row in rows for f in row["feet"].values())
report=json.loads((out/"walking.json").read_text());report["technical_pass"]=valid
report["maximum_stance_cumulative_drift_m"]=max(f["stance_cumulative_planar_drift_m"] for row in rows for f in row["feet"].values())
if valid:
    names=[p.name for p in bones]
    dest=out/"gait-poses.npz"
    np.savez_compressed(dest,bone_names=np.asarray(names),matrix_basis=np.asarray([[np.array(p[n]) for n in names] for p in poses],dtype=np.float64),joints_world_m=np.asarray(joint_samples,dtype=np.float64),source_frames=np.arange(1,146),fps=np.asarray([30]))
    report["pose_cache_sha256"]=hashlib.sha256(dest.read_bytes()).hexdigest()
(out/"walking.json").write_text(json.dumps(report,indent=2)+"\n")
# Render actual evaluated candidate at 10 fps, with the inherited garment
# explicitly diagnostic only; do not use this as cloth collision evidence.
rig.animation_data_clear()
scene.world=bpy.data.worlds.new("Walk review daylight");scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.45
bpy.ops.object.light_add(type="SUN",location=(0,0,3));light=bpy.context.object;light.rotation_euler=(.5,-.4,-.5);light.data.energy=2
bpy.ops.mesh.primitive_plane_add(size=20,location=(0,0,ground));floor=bpy.context.object
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type="ORTHO";cam.data.ortho_scale=2.8;scene.camera=cam
scene.render.engine="CYCLES";scene.cycles.samples=8;scene.cycles.use_denoising=True
scene.render.resolution_x=640;scene.render.resolution_y=480;scene.render.resolution_percentage=100
frames=out/"frames";frames.mkdir();coverage=[]
for i in range(0,145,3):
    for name,m in poses[i].items():bones[name].matrix_basis=m
    bpy.context.view_layer.update()
    center=Vector((0,-speed*i/30,.85))
    cam.location=center+Vector((2.7,-3.0,.30));cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
    bpy.context.view_layer.update()
    # Validate the actual projected foot and head vertices, not just the camera aim.
    projected=[world_to_camera_view(scene,cam,p) for p in verts()]
    low=min(p.y for p in projected);high=max(p.y for p in projected)
    left=min(p.x for p in projected);right=max(p.x for p in projected)
    if low<.02 or high>.98 or left<.02 or right>.98:raise ValueError("Full-body walking review cropped actor")
    coverage.append({"frame":i+1,"min_x":left,"max_x":right,"min_y":low,"max_y":high})
    scene.render.filepath=str(frames/f"frame-{i//3:04d}.png");bpy.ops.render.render(write_still=True)
report["full_body_framing"]=coverage
report["diagnostic_frame_hashes"]={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(frames.glob("*.png"))}
(out/"walking.json").write_text(json.dumps(report,indent=2)+"\n")
print("NATIVE_WALK_AUDITION",json.dumps({"technical_pass":valid,"frames":len(rows),"diagnostic_only":True}),flush=True)
