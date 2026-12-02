"""Audit a relaxed ordinary standing pose on the exact validated animated GLB.

Preserve the sealed source and all other joint transforms. No historical
identity or visual approval. This is a pose-fit audition, not a walking clip.
"""
import bpy,math,sys,json,hashlib
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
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
def contacts(collect=False):
    bv,bt=surface(body);cv,ct=surface(cloth)
    b=BVHTree.FromPolygons(bv,bt,all_triangles=True);c=BVHTree.FromPolygons(cv,ct,all_triangles=True)
    hits=b.overlap(c)
    self_hits={(min(a,b),max(a,b)) for a,b in c.overlap(c) if a!=b and not set(ct[a]).intersection(ct[b])}
    corrections={};regions={}
    if collect:
        # The imported GLB's cloth has one armature deformation. Convert
        # evaluated world contact vectors back to its rest vertex coordinates.
        if len(cv)!=len(cloth.data.vertices):raise ValueError("Changed cloth vertex correspondence")
        mod=[m for m in cloth.modifiers if m.type=="ARMATURE" and m.object==rig]
        if len(mod)!=1:raise ValueError("Unexpected cloth deformation")
        to_arm=rig.matrix_world.inverted()@cloth.matrix_world
        for j in {j for _,j in hits}:
            center=sum((cv[i] for i in ct[j]),Vector())/3
            region="shoulder" if center.z>1.30 else ("armhole" if abs(center.x)>.18 else "torso")
            regions[region]=regions.get(region,0)+1
        for i in {i for _,j in hits for i in ct[j]}:
            if cv[i].z<1.03:continue # no arbitrary expansion of skirt or hem
            nearest,normal,_,_=b.find_nearest(cv[i])
            if nearest is None:continue
            signed=(cv[i]-nearest).dot(normal)
            deficit=max(.010-signed,.002)
            blend=Matrix(((0.,0.,0.),(0.,0.,0.),(0.,0.,0.)))
            for g in cloth.data.vertices[i].groups:
                bone=bones.get(cloth.vertex_groups[g.group].name)
                if bone:blend+=(bone.matrix@bone.bone.matrix_local.inverted()).to_3x3()*g.weight
            transform=rig.matrix_world.to_3x3()@blend@to_arm.to_3x3()
            if abs(transform.determinant())<1e-6:continue
            move=transform.inverted()@normal*min(deficit,.008)
            corrections[i]=move
    return len(hits),len(self_hits),corrections,regions
def evaluate(frame,reduction,collect=False):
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
        delta=Quaternion(full.axis,min(full.angle,math.radians(reduction))) if full.angle>1e-8 else Quaternion()
        # Pivot about the actual shoulder joint in world space, converted
        # back to armature space; no arbitrary local axis assumptions.
        world=rig.matrix_world@upper.matrix
        pivot=world.translation.copy()
        adjusted=Matrix.Translation(pivot)@delta.to_matrix().to_4x4()@Matrix.Translation(-pivot)@world
        upper.matrix=rig.matrix_world.inverted()@adjusted
        bpy.context.view_layer.update()
    after={s:arm_angle(s) for s in ("L","R")}
    drift=max((point("foot."+s)-baseline[s]).length for s in baseline)
    overlap,self_overlap,corrections,regions=contacts(collect)
    row={"frame":frame,"before_deg":before,"after_deg":after,"foot_joint_drift_m":drift,"body_intersections":overlap,"cloth_self_intersections":self_overlap,"contact_regions":regions}
    pose={p.name:p.matrix_basis.copy() for p in bones}
    for p in bones:p.matrix_basis=basis[p.name]
    bpy.context.view_layer.update()
    return row,pose,corrections
action=rig.animation_data.action if rig.animation_data else None
if action is None:raise ValueError("Missing exact native action")
start,end=map(round,action.frame_range)
frames=sorted({start+round((end-start)*i/8) for i in range(9)})
results=[];accepted=None;accepted_pose=None;baseline_pose=None
for reduction in (0,4,8,12,16):
    rows=[]
    for frame in frames:
        row,pose,_=evaluate(frame,reduction);rows.append(row)
        if frame==frames[0]:
            if reduction==0:baseline_pose=pose
            first_pose=pose
    passed=all(r["body_intersections"]==0 and r["cloth_self_intersections"]==0 and r["foot_joint_drift_m"]<=.001 for r in rows)
    if reduction and passed and all(r["after_deg"][s]<r["before_deg"][s]-.5 for r in rows for s in ("L","R")):
        accepted=reduction;accepted_pose=first_pose
    results.append({"reduction_deg":reduction,"samples":rows,"technical_pass":passed})
    write({"source_sha256":PIN,"trials":results,"largest_accepted_reduction_deg":accepted,"visual_approved":False,"publication_approved":False})
# Only after the original 45 samples: fit a separate cloth candidate to
# the more relaxed pose. Retain topology, UVs, rig and all source bytes.
original=[v.co.copy() for v in cloth.data.vertices]
adj=[set() for _ in original]
for edge in cloth.data.edges:
    a,b=edge.vertices;adj[a].add(b);adj[b].add(a)
repairs=[];repair_pose=None;repair_coords=None;repair_reduction=None
def set_coords(values):
    for v,p in zip(cloth.data.vertices,values):v.co=p
    cloth.data.update();cloth.update_tag();bpy.context.view_layer.update()
def pass_rows(rows):
    return all(r["body_intersections"]==0 and r["cloth_self_intersections"]==0 and r["foot_joint_drift_m"]<=.001 for r in rows)
for reduction in (8,12,16,24):
    set_coords(original);history=[]
    for iteration in range(9):
        rows=[];rest=[];moves={}
        for frame in frames:
            row,pose,corrections=evaluate(frame,reduction,True);rows.append(row)
            if frame==frames[0]:first_pose=pose
            base_row,_,base_moves=evaluate(frame,0,True);rest.append(base_row)
            for i,v in list(corrections.items())+list(base_moves.items()):
                if i not in moves or moves[i].length<v.length:moves[i]=v
        maximum=max((v.co-p).length for v,p in zip(cloth.data.vertices,original))
        history.append({"iteration":iteration,"samples":rows,"original_pose_samples":rest,"max_rest_displacement_m":maximum})
        if pass_rows(rows) and pass_rows(rest) and all(r["after_deg"][s]<r["before_deg"][s]-.5 for r in rows for s in ("L","R")):
            repair_pose=first_pose;repair_coords=[v.co.copy() for v in cloth.data.vertices];repair_reduction=reduction;break
        if not moves or iteration==8:break
        smooth=dict(moves)
        for i in {j for k in moves for j in adj[k]}-moves.keys():
            neighbors=[moves[j] for j in adj[i] if j in moves]
            smooth[i]=sum(neighbors,Vector())/len(neighbors)*.35
        for i,move in smooth.items():
            v=cloth.data.vertices[i];proposed=v.co+move
            offset=proposed-original[i]
            v.co=original[i]+offset.normalized()*.035 if offset.length>.035 else proposed
        cloth.data.update();cloth.update_tag();bpy.context.view_layer.update()
    repairs.append({"reduction_deg":reduction,"history":history,"technical_pass":repair_reduction==reduction})
    write({"source_sha256":PIN,"trials":results,"largest_accepted_reduction_deg":accepted,"cloth_fit_trials":repairs,"largest_repaired_reduction_deg":repair_reduction,"visual_approved":False,"publication_approved":False})
set_coords(original)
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
for name,pose in (("baseline",baseline_pose),("relaxed",accepted_pose),("cloth-refit",repair_pose)):
    set_coords(repair_coords if name=="cloth-refit" and repair_coords is not None else original)
    if pose is None:continue
    for p in bones:p.matrix_basis=pose[p.name]
    bpy.context.view_layer.update()
    scene.render.filepath=str(out/(name+".png"));bpy.ops.render.render(write_still=True)
write({"source_sha256":PIN,"trials":results,"largest_accepted_reduction_deg":accepted,"cloth_fit_trials":repairs,"largest_repaired_reduction_deg":repair_reduction,"views":{p.name:digest(p) for p in out.glob("*.png")},"visual_approved":False,"publication_approved":False})
if accepted is None:raise ValueError("No relaxed pose passes unchanged contact gates")
