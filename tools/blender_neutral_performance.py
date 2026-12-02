"""Author restrained noncombat performances on the exact fitted character control.

No new source geometry, no downloaded motion, no changes to existing VAT or film.
Run in Blender; retain diagnostics even if a candidate fails.
"""
import bpy,sys,json,hashlib,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from performance_glb import name_animation
from mathutils import Quaternion,Vector
from mathutils.bvhtree import BVHTree
source,out=map(Path,sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=False)
PIN="0e10ab23b8f83d62c5c89e8f78e3ef9736233ad3e2733567d4de5f837c78c972"
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(name,record):(out/name).write_text(json.dumps(record,indent=2)+"\n")
if digest(source)!=PIN:raise ValueError("Changed fitted control")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source))
scene=bpy.context.scene
rigs=[o for o in scene.objects if o.type=="ARMATURE"]
if len(rigs)!=1 or len(rigs[0].data.bones)!=163:raise ValueError("Changed source rig")
rig=rigs[0];body=bpy.data.objects["MakeHumanBody"];cloth=bpy.data.objects["IndependentTwoPanelTunic"]
meshes=[o for o in scene.objects if o.type=="MESH" and any(m.type=="ARMATURE" and m.object==rig for m in o.modifiers)]
if body not in meshes or cloth not in meshes:raise ValueError("Missing skinned body or independent tunic")
scene.frame_set(1);bpy.context.view_layer.update()
base={p.name:p.matrix_basis.copy() for p in rig.pose.bones}
rig.animation_data_clear()
for p in rig.pose.bones:
    p.rotation_mode="QUATERNION";p.matrix_basis=base[p.name]
bpy.context.view_layer.update()
base_rot={p.name:p.rotation_quaternion.copy() for p in rig.pose.bones}
# Convert world axes to each bone's posed local frame. Do not assume that
# arbitrary X/Y/Z Euler axes correspond to anatomical motion.
def axis(name,world):
    return ((rig.matrix_world@rig.pose.bones[name].matrix).to_3x3().inverted()@Vector(world)).normalized()
Z=(0,0,1);X=(1,0,0);Y=(0,1,0)
# Non-synchronous, deliberately small candidate movements in degrees.
# Each curve starts and ends at the identical imported control pose.
CLIPS={
 "QuietBreathing":(4.8,{"spine03":(X,1.4,0.0),"spine05":(X,.8,.12),"head":(X,-.65,.23)}),
 "AttentiveGlance":(5.6,{"head":(Z,14.,.05),"neck01":(Z,5.,.12),"spine03":(Z,2.,.17)}),
 "QuietListening":(6.4,{"head":(Y,4.,.02),"neck01":(Y,1.5,.11),"spine03":(Y,1.,.19),"head_pitch":(X,2.,.24)}),
}
def coords(obj):
    evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=evaluated.data;mesh.calc_loop_triangles()
    vs=[evaluated.matrix_world@v.co for v in mesh.vertices]
    ts=[tuple(t.vertices) for t in mesh.loop_triangles]
    return vs,ts
def feet():
    return {s:rig.matrix_world@rig.pose.bones["foot."+s].head for s in ("L","R")}
def contacts():
    bv,bt=coords(body);cv,ct=coords(cloth)
    b=BVHTree.FromPolygons(bv,bt,all_triangles=True)
    c=BVHTree.FromPolygons(cv,ct,all_triangles=True)
    return len(b.overlap(c)),len({(min(a,b),max(a,b)) for a,b in c.overlap(c) if a!=b and not set(ct[a]).intersection(ct[b])})
for n in ("foot.L","foot.R","head","neck01","spine03","spine05"):
    if n not in rig.pose.bones:raise ValueError("Missing pinned skeleton bone "+n)
# Separate axis lookup per clip: a head turn and a head tilt use different axes.
axes={name:{key:axis("head" if key=="head_pitch" else key,world) for key,(world,_,_) in motion.items()} for name,(_,motion) in CLIPS.items()}
baseline_feet=feet();baseline_body,_=coords(body);base_contacts=contacts()
if base_contacts!=(0,0):
    write("baseline.json",{"body_intersections":base_contacts[0],"cloth_self_intersections":base_contacts[1],"source_sha256":PIN})
    raise ValueError("Exact fitted control fails rest clearance; retain witness")
scene.render.fps=30
results=[]
for name,(duration,motion) in CLIPS.items():
    rig.animation_data_clear()
    for p in rig.pose.bones:p.matrix_basis=base[p.name]
    last=1+round(duration*30);scene.frame_start=1;scene.frame_end=last
    # Sample every three frames to bake the staggered smooth bell curves.
    # Explicit zero velocity at endpoints; no abrupt pose wrap.
    for frame in sorted(set(range(1,last,3))|{last}):
        t=(frame-1)/(last-1)
        scene.frame_set(frame)
        offsets={}
        for key,(_,degrees,lag) in motion.items():
            bone="head" if key=="head_pitch" else key
            u=max(0.,min(1.,(t-lag)/(1.-lag)))
            envelope=math.sin(math.pi*u)**2
            if name=="QuietBreathing":envelope*=math.sin(2*math.pi*u)
            q=Quaternion(axes[name][key],math.radians(degrees)*envelope)
            offsets[bone]=offsets.get(bone,Quaternion((1.,0.,0.,0.)))@q
        for p in rig.pose.bones:
            p.rotation_quaternion=base_rot[p.name]@offsets.get(p.name,Quaternion((1.,0.,0.,0.)))
            # Include constant tracks on the first/last frames to preserve
            # the exact nonanimated imported control pose when exported.
            if p.name in offsets or frame in (1,last):
                for prop in ("rotation_quaternion","location","scale"):
                    p.keyframe_insert(prop,frame=frame,group=p.name)
    action=rig.animation_data.action;action.name=name
    # Full skin motion, strict cloth contacts and foot placement at 9 samples.
    samples=[];peak=0
    for frame in sorted({1+round((last-1)*i/8) for i in range(9)}):
        scene.frame_set(frame);bpy.context.view_layer.update()
        current,_=coords(body)
        drift=max((feet()[s]-baseline_feet[s]).length for s in baseline_feet)
        moved=sum((a-b).length>.001 for a,b in zip(baseline_body,current));peak=max(peak,moved)
        overlap,self_overlap=contacts()
        samples.append({"frame":frame,"foot_drift_m":drift,"body_intersections":overlap,"cloth_self_intersections":self_overlap,"moved_vertices":moved})
    scene.frame_set(last);bpy.context.view_layer.update()
    final,_=coords(body);closure=max((a-b).length for a,b in zip(baseline_body,final))
    passed=peak>=20 and closure<=.0001 and all(x["foot_drift_m"]<=.001 and x["body_intersections"]==0 and x["cloth_self_intersections"]==0 for x in samples)
    row={"name":name,"duration_seconds":(last-1)/30,"source_sha256":PIN,"samples":samples,"loop_closure_m":closure,"maximum_moved_vertices":peak,"technical_pass":passed,"visual_approved":False}
    results.append(row);write("performance-review.json",{"clips":results,"publication_approved":False})
    print("NATIVE_PERFORMANCE",json.dumps(row),flush=True)
    if not passed:continue
    scene.frame_set(1);bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for o in [rig]+meshes:o.select_set(True)
    bpy.context.view_layer.objects.active=rig
    dest=out/(name+".glb")
    bpy.ops.export_scene.gltf(filepath=str(dest),export_format="GLB",use_selection=True,export_animations=True,export_animation_mode="ACTIVE_ACTIONS")
    name_animation(dest,name)
    row["output_sha256"]=digest(dest)
    write("performance-review.json",{"clips":results,"publication_approved":False})
if not all(row["technical_pass"] for row in results):raise ValueError("One or more motion candidates failed; review retained")
