"""Audit a relaxed ordinary standing pose on the exact validated animated GLB.

Preserve the sealed source and all other joint transforms. No historical
identity or visual approval. This is a pose-fit audition, not a walking clip.
"""
import bpy,math,sys,json,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
source,out=map(Path,sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=False)
PIN="8d4fae684c5e46034babe71bbe943b35e9dece38a8c9222ff746364f5adda19c"
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(v):(out/"posture.json").write_text(json.dumps(v,indent=2)+"\n")
if digest(source)!=PIN:raise ValueError("Changed sealed native performance")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
scene=bpy.context.scene
rigs=[o for o in scene.objects if o.type=="ARMATURE"]
if len(rigs)!=1 or len(rigs[0].data.bones)!=163:raise ValueError("Changed rig")
rig=rigs[0];body=bpy.data.objects["MakeHumanBody"];cloth=bpy.data.objects["IndependentTwoPanelTunic"]
bones=rig.pose.bones
for side in ("L","R"):
    for name in ("upperarm01","lowerarm01","foot"):
        if name+"."+side not in bones:raise ValueError("Missing authored bone")
def point(name):return rig.matrix_world@bones[name].head
down=Vector((0,0,-1))
def arm_angle(side):
    axis=(point("lowerarm01."+side)-point("upperarm01."+side)).normalized()
    return math.degrees(axis.angle(down))
def surface(obj):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.data;m.calc_loop_triangles()
    return [ev.matrix_world@v.co for v in m.vertices],[tuple(t.vertices) for t in m.loop_triangles]
def contacts():
    bv,bt=surface(body);cv,ct=surface(cloth)
    b=BVHTree.FromPolygons(bv,bt,all_triangles=True);c=BVHTree.FromPolygons(cv,ct,all_triangles=True)
    return len(b.overlap(c)),len({(min(a,b),max(a,b)) for a,b in c.overlap(c) if a!=b and not set(ct[a]).intersection(ct[b])})
def evaluate(frame,reduction):
    # Reset every imported pose, including when the same frame is sampled
    # repeatedly. The original action is never edited or exported.
    scene.frame_set(frame);bpy.context.view_layer.update()
    before={s:arm_angle(s) for s in ("L","R")}
    baseline={s:point("foot."+s).copy() for s in ("L","R")}
    basis={p.name:p.matrix_basis.copy() for p in bones}
    for side in ("L","R"):
        upper=bones["upperarm01."+side]
        v=(point("lowerarm01."+side)-point("upperarm01."+side)).normalized()
        full=v.rotation_difference(down)
        fraction=min(1.,math.radians(reduction)/max(full.angle,1e-9))
        delta=full.copy();delta.angle=full.angle*fraction
        # Pivot about the actual shoulder joint in world space, converted
        # back to armature space; no arbitrary local axis assumptions.
        world=rig.matrix_world@upper.matrix
        pivot=world.translation.copy()
        adjusted=Matrix.Translation(pivot)@delta.to_matrix().to_4x4()@Matrix.Translation(-pivot)@world
        upper.matrix=rig.matrix_world.inverted()@adjusted
        bpy.context.view_layer.update()
    after={s:arm_angle(s) for s in ("L","R")}
    drift=max((point("foot."+s)-baseline[s]).length for s in baseline)
    overlap,self_overlap=contacts()
    row={"frame":frame,"before_deg":before,"after_deg":after,"foot_joint_drift_m":drift,"body_intersections":overlap,"cloth_self_intersections":self_overlap}
    pose={p.name:p.matrix_basis.copy() for p in bones}
    for p in bones:p.matrix_basis=basis[p.name]
    bpy.context.view_layer.update()
    return row,pose
action=rig.animation_data.action if rig.animation_data else None
if action is None:raise ValueError("Missing exact native action")
start,end=map(round,action.frame_range)
frames=sorted({start+round((end-start)*i/8) for i in range(9)})
results=[];accepted=None;accepted_pose=None;baseline_pose=None
for reduction in (0,4,8,12,16):
    rows=[]
    for frame in frames:
        row,pose=evaluate(frame,reduction);rows.append(row)
        if frame==frames[0]:
            if reduction==0:baseline_pose=pose
            first_pose=pose
    passed=all(r["body_intersections"]==0 and r["cloth_self_intersections"]==0 and r["foot_joint_drift_m"]<=.001 for r in rows)
    if reduction and passed and all(r["after_deg"][s]<r["before_deg"][s]-.5 for r in rows for s in ("L","R")):
        accepted=reduction;accepted_pose=first_pose
    results.append({"reduction_deg":reduction,"samples":rows,"technical_pass":passed})
    write({"source_sha256":PIN,"trials":results,"largest_accepted_reduction_deg":accepted,"visual_approved":False,"publication_approved":False})
# Identical camera, embedded materials, and lighting for the static comparison.
rig.animation_data_clear()
target=Vector((0,0,1.04))
scene.world=bpy.data.worlds.new("Posture review world");scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.3
for offset,power in (((-2,-3,2.5),350),((2,1,2.2),220)):
    bpy.ops.object.light_add(type="AREA",location=target+Vector(offset))
    light=bpy.context.object;light.data.energy=power;light.data.size=2
    light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.object.camera_add(location=(.2,-3.6,1.27));camera=bpy.context.object
camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler();camera.data.type="ORTHO";camera.data.ortho_scale=2.7;scene.camera=camera
scene.render.engine="CYCLES";scene.cycles.samples=24;scene.cycles.use_denoising=True
scene.render.resolution_x=960;scene.render.resolution_y=960;scene.render.resolution_percentage=100
for name,pose in (("baseline",baseline_pose),("relaxed",accepted_pose)):
    if pose is None:continue
    for p in bones:p.matrix_basis=pose[p.name]
    bpy.context.view_layer.update()
    scene.render.filepath=str(out/(name+".png"));bpy.ops.render.render(write_still=True)
write({"source_sha256":PIN,"trials":results,"largest_accepted_reduction_deg":accepted,"views":{p.name:digest(p) for p in out.glob("*.png")},"visual_approved":False,"publication_approved":False})
if accepted is None:raise ValueError("No relaxed pose passes unchanged contact gates")
