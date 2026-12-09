"""Native gravity audition of the existing rectangular-panel tunic on relaxed motion.

Independent candidate, never overwrites sealed actor/wrap or VAT. New panel
geometry has fixed triangle topology and authored UVs; cloth is free
except a narrow shoulder support. No historical or cinematic approval.
"""
import bpy,bmesh,sys,json,hashlib,math,struct
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

args=sys.argv[sys.argv.index("--")+1:]
if len(args) not in (2,4,6):raise ValueError("Expected source, output, optional verified diffuse and normal, optional gait and independent panel receipts")
source,out=map(Path,args[:2])
sys.path.insert(0,str(Path(__file__).resolve().parent))
out.mkdir(parents=True,exist_ok=False)
PIN="8d4fae684c5e46034babe71bbe943b35e9dece38a8c9222ff746364f5adda19c"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if sha(source)!=PIN:raise ValueError("Changed source")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.render.fps=30;scene.render.fps_base=1
bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
rigs=[o for o in scene.objects if o.type=="ARMATURE"]
if len(rigs)!=1 or len(rigs[0].data.bones)!=163:raise ValueError("Changed rig")
rig=rigs[0];body=bpy.data.objects["MakeHumanBody"];old=bpy.data.objects["IndependentTwoPanelTunic"]
bones=rig.pose.bones
action=rig.animation_data.action
raw=source.read_bytes();length=struct.unpack_from("<I",raw,12)[0]
doc=json.loads(raw[20:20+length])
if len(doc["animations"])!=1:raise ValueError("Unexpected clip inventory")
inputs=[doc["accessors"][s["input"]] for s in doc["animations"][0]["samplers"]]
start,end=round(min(a["min"][0] for a in inputs)*30),round(max(a["max"][0] for a in inputs)*30)
(out/"source-clock.json").write_text(json.dumps({"fps":scene.render.fps,"imported_action_range":list(action.frame_range),"source_frames":[start,end]},indent=2)+"\n")
if (start,end)!=(1,145) or max(abs(action.frame_range[0]-start),abs(action.frame_range[1]-end))>.1:
    raise ValueError("Imported action does not match exact sealed source clock")
gait_mode=len(args)==6
# Combined motion starts from the accepted standing fit, moves the wearer
# gradually into the first walking pose, then holds a full 120-frame settle.
settle=255 if gait_mode else 120;first=settle+1;last=first+end-start
def point(name):return rig.matrix_world@bones[name].head
def surface(obj):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.data;m.calc_loop_triangles()
    return [ev.matrix_world@v.co for v in m.vertices],[tuple(t.vertices) for t in m.loop_triangles]
def tree(obj):
    v,t=surface(obj);return v,t,BVHTree.FromPolygons(v,t,all_triangles=True)
def angles():
    return {s:math.degrees((point("lowerarm01."+s)-point("upperarm01."+s)).angle(Vector((0,0,-1)))) for s in ("L","R")}
poses=[];pose_rows=[]
if gait_mode:
    from panel_gait_input import load_gait
    gait,expected_joints,gait_receipt=load_gait(Path(args[4]),Path(args[5]),PIN,[p.name for p in bones])
# Reproduce the accepted relaxed standing pose before clearing the source
# action. The combined gait is still exactly the independently measured
# pose cache; only non-playback dressing/settling poses are new.
def relaxed_source_pose(frame):
    scene.frame_set(frame);bpy.context.view_layer.update()
    before=angles();feet={s:point("foot."+s).copy() for s in ("L","R")}
    for s in ("L","R"):
        upper=bones["upperarm01."+s]
        axis=(point("lowerarm01."+s)-point("upperarm01."+s)).normalized()
        full=axis.rotation_difference(Vector((0,0,-1)))
        delta=Quaternion(full.axis,min(full.angle,math.radians(12)))
        world=rig.matrix_world@upper.matrix;pivot=world.translation
        upper.matrix=rig.matrix_world.inverted()@Matrix.Translation(pivot)@delta.to_matrix().to_4x4()@Matrix.Translation(-pivot)@world
        bpy.context.view_layer.update()
    after=angles()
    drift=max((point("foot."+s)-feet[s]).length for s in feet)
    if drift>.001 or any(after[s]>before[s]-.5 for s in before):raise ValueError("Relaxed posture gate")
    return {p.name:p.matrix_basis.copy() for p in bones},{"source_frame":frame,"before_deg":before,"after_deg":after,"foot_drift_m":drift}

standing_cache=None;standing_error=None
if gait_mode:
    standing,standing_row=relaxed_source_pose(start)
    with np.load(Path(args[5])/"panel-deformation.npz",allow_pickle=False) as z:
        if list(z["bone_names"])!=[p.name for p in bones] or z["positions"].shape!=(145,3554,3) or z["triangles"].shape!=(6904,3):
            raise ValueError("Unexpected accepted standing deformation")
        standing_cache={k:z[k].copy() for k in ("positions","triangles","uv","joints")}
    standing_error=float(np.linalg.norm(np.asarray([tuple(point(p.name)) for p in bones])-standing_cache["joints"][0],axis=1).max())
    if standing_error>1e-5:raise ValueError("Standing dressing pose differs from accepted physical witness")
    rig.animation_data_clear()
    for index,pose in enumerate(gait):
        for j,p in enumerate(bones):p.matrix_basis=Matrix(pose[j].tolist())
        bpy.context.view_layer.update()
        actual=np.asarray([tuple(point(p.name)) for p in bones])
        error=float(np.linalg.norm(actual-expected_joints[index],axis=1).max())
        if error>1e-5:raise ValueError("Walking replay differs from measured native joints")
        poses.append({p.name:p.matrix_basis.copy() for p in bones})
        pose_rows.append({"source_frame":index+1,"gait_replay_error_m":error})
else:
    for frame in range(start,end+1):
        pose,row=relaxed_source_pose(frame);poses.append(pose);pose_rows.append(row)
rig.animation_data_clear()
for p in bones:p.rotation_mode="QUATERNION"
def blend_pose(a,b,t):
    t=t*t*(3-2*t)
    result={}
    for name in a:
        la,ra,sa=a[name].decompose();lb,rb,sb=b[name].decompose()
        result[name]=Matrix.LocRotScale(la.lerp(lb,t),ra.slerp(rb,t),sa.lerp(sb,t))
    return result
if gait_mode:
    lead=[(1,standing),(45,standing)]
    lead.extend((frame,blend_pose(standing,poses[0],(frame-45)/90)) for frame in range(46,136))
    lead.append((first-1,poses[0]))
else:
    lead=[(1,poses[0]),(first-1,poses[0])]
for frame,pose in lead+[(first+i,p) for i,p in enumerate(poses)]:
    for p in bones:
        p.matrix_basis=pose[p.name]
        for channel in ("location","rotation_quaternion","scale"):p.keyframe_insert(data_path=channel,frame=frame,group=p.name)
rig.animation_data.action.name="Relaxed shoulder tunic audition"
scene.frame_start=1;scene.frame_end=last
scene.frame_set(1);bpy.context.view_layer.update()
# New cut: two broad, open rectangular-derived panels with an unsewn
# neckline, shoulder seams and side seams only below the arm openings.
# The metric rest shape is a fitted starting condition for native gravity,
# not an asserted ancient pattern or a skinned procedural fold.
from blender_panel_pattern import build_panel_pattern
bv,bt,bodytree=tree(body)
vertices,faces,uvs,support,pattern=build_panel_pattern(np.asarray([tuple(v) for v in bv]))
mesh=bpy.data.meshes.new("Open neck two panel candidate")
mesh.from_pydata(vertices,[],faces);mesh.update()
# Blender recomputes loop-triangle diagonals of deforming quads. Freeze
# triangle connectivity before fitting and simulation; retain the exact
# vertex numbering and audit all frames against these authored faces.
bm=bmesh.new();bm.from_mesh(mesh)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method="FIXED",ngon_method="EAR_CLIP")
bm.to_mesh(mesh);bm.free();mesh.update()
if len(mesh.vertices)!=len(vertices) or any((v.co-Vector(vertices[v.index])).length>1e-6 for v in mesh.vertices):
    raise ValueError("Triangulation changed panel vertex correspondence")
if any(len(p.vertices)!=3 for p in mesh.polygons):raise ValueError("Nontriangle panel topology")
pattern["fixed_triangles"]=len(mesh.polygons)
if gait_mode:
    mesh.calc_loop_triangles()
    authored=np.asarray([tuple(t.vertices) for t in mesh.loop_triangles])
    if not np.array_equal(authored,standing_cache["triangles"]) or not np.array_equal(np.asarray(uvs,dtype=np.float32),standing_cache["uv"]):
        raise ValueError("Standing garment topology or UV correspondence changed")
    # Start with the *actual settled* standing cloth, not the envelope
    # guessed around bent arms and legs of the first walking pose.
    for v,p in zip(mesh.vertices,standing_cache["positions"][0]):v.co=Vector(p)
    mesh.update()
    pattern["initial_geometry"]="accepted settled standing frame 0"

for material in old.data.materials:mesh.materials.append(material)
for poly in mesh.polygons:poly.use_smooth=True
uv=mesh.uv_layers.new(name="Panel textile")
for loop in mesh.loops:uv.data[loop.index].uv=uvs[loop.vertex_index]
cloth=bpy.data.objects.new("GravityDrapedPanelTunic",mesh);scene.collection.objects.link(cloth)
(out/"pattern.json").write_text(json.dumps(pattern,indent=2)+"\n")
old.hide_render=True;old.hide_set(True)
if len(args)>=4:
    diffuse,normal=map(Path,args[2:4])
    if sha(diffuse)!="268ee6d1ea9665f8050d040c7b47971884428628021418ae52f68912859f5e60" or sha(normal)!="2bf3632a4bfb1631d9ae15568c7de5c7254c780e5168f1546827f32d50f5212d":
        raise ValueError("Changed correspondence-reviewed skin maps")
    skin=bpy.data.materials.new("Verified cast-01 skin");skin.use_nodes=True
    nt=skin.node_tree;bsdf=nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value=.55
    bsdf.inputs["Subsurface Weight"].default_value=.08
    for path,kind in ((diffuse,"albedo"),(normal,"normal")):
        tex=nt.nodes.new("ShaderNodeTexImage");tex.image=bpy.data.images.load(str(path.resolve()))
        if kind=="albedo":nt.links.new(tex.outputs["Color"],bsdf.inputs["Base Color"])
        else:
            tex.image.colorspace_settings.name="Non-Color"
            detail=nt.nodes.new("ShaderNodeNormalMap");detail.inputs["Strength"].default_value=.45
            nt.links.new(tex.outputs["Color"],detail.inputs["Color"]);nt.links.new(detail.outputs["Normal"],bsdf.inputs["Normal"])
    body.data.materials.clear();body.data.materials.append(skin)
    # Preserve source eye atlas, use its alpha instead of opaque cornea.
    eyes=[m for m in bpy.data.materials if "Sourced brown eye candidate" in m.name]
    if len(eyes)!=1:raise ValueError("Missing reviewed eye material")
    eye=eyes[0];nodes=eye.node_tree.nodes;links=eye.node_tree.links
    eye_bsdf=[n for n in nodes if n.type=="BSDF_PRINCIPLED"]
    eye_images=[n for n in nodes if n.type=="TEX_IMAGE" and n.image]
    outputs=[n for n in nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output]
    if len(eye_bsdf)!=1 or len(eye_images)!=1 or len(outputs)!=1:raise ValueError("Eye inventory changed")
    threshold=nodes.new("ShaderNodeMath");threshold.operation="GREATER_THAN";threshold.inputs[1].default_value=.499999
    links.new(eye_images[0].outputs["Alpha"],threshold.inputs[0])
    mix=nodes.new("ShaderNodeMixShader");clear=nodes.new("ShaderNodeBsdfTransparent")
    links.new(threshold.outputs[0],mix.inputs[0]);links.new(clear.outputs[0],mix.inputs[1]);links.new(eye_bsdf[0].outputs[0],mix.inputs[2])
    links.new(mix.outputs[0],outputs[0].inputs["Surface"])

# No collision against the retired rigid garment.
bv,bt,bodytree=tree(body)
original=[v.co.copy() for v in mesh.vertices]
adj=[set() for _ in original]
for e in mesh.edges:
    a,b=e.vertices;adj[a].add(b);adj[b].add(a)
def audit():
    v,t,ct=tree(cloth);_,_,b=tree(body)
    selfhits={(min(i,j),max(i,j)) for i,j in ct.overlap(ct) if i!=j and not set(t[i]).intersection(t[j])}
    near=np.array([b.find_nearest(p)[3] for p in v])
    return {"body_intersections":len(b.overlap(ct)),"self_intersections":len(selfhits),
            "median_body_distance_m":float(np.median(near)),"near_body_fraction":float(np.mean(near<=.012)),
            "minimum_unsigned_clearance_m":float(near.min())},v,t
def write(report):(out/"tunic-simulation.json").write_text(json.dumps(report,indent=2)+"\n")
report={"source_sha256":PIN,"fps":30,"source_frames":[start,end],"motion_start":first,"motion_end":last,
        "posture_samples":pose_rows,"pattern":pattern,"standing_dressing_joint_error_m":standing_error,"dressing_transition_frames":[46,135] if gait_mode else None,"reviewed_skin_applied":len(args)>=4,"gait_mode":gait_mode,"gait_receipt_sha256":sha(Path(args[4])/"walking.json") if gait_mode else None,"independent_panel_receipt_sha256":sha(Path(args[5])/"tunic-simulation.json") if gait_mode else None,"fit_samples":[],"samples":[],"technical_pass":False,
        "visual_approved":False,"historical_approved":False,"publication_approved":False}
write(report)
# Fit only the newly independent cloth to the more relaxed posed body.
# Smooth local corrections and cap displacement; do not inflate entire shell.
for iteration in range(24):
    row,points,tri=audit();report["fit_samples"].append(row);write(report)
    if not row["body_intersections"] and not row["self_intersections"] and row["minimum_unsigned_clearance_m"]>=.006:break
    moves=[]
    for i,p in enumerate(points):
        q,n,_,d=bodytree.find_nearest(p)
        signed=(p-q).dot(n)
        correction=max(0.,.010-signed) if d<.060 else 0.
        moves.append(n*min(.006,correction))
    for i,v in enumerate(mesh.vertices):
        correction=moves[i]*.75+sum((moves[j] for j in adj[i]),Vector())*(.25/max(1,len(adj[i])))
        delta=v.co+correction-original[i]
        v.co=original[i]+(delta.normalized()*.045 if delta.length>.045 else delta)
    mesh.update();cloth.update_tag();bpy.context.view_layer.update()
else:raise ValueError("Initial relaxed tunic fit failed; retain diagnostics")
row,rest,tri=audit()
# Narrow shoulder support only. Transfer source skin weights via nearest
# body vertices and inverse-bind so the first fit does not jump.
pins=cloth.vertex_groups.new(name="Shoulder seam support")
top=max(v.z for v in rest)
indices=support
if not 3<=len(indices)<len(rest)//8:raise ValueError("Unexpected shoulder support inventory")
kd=KDTree(len(bv))
for i,p in enumerate(bv):kd.insert(p,i)
kd.balance()
for i in indices:
    _,index,_=kd.find(rest[i]);weights={}
    for g in body.data.vertices[index].groups:
        name=body.vertex_groups[g.group].name
        if name in bones:weights[name]=g.weight
    total=sum(weights.values())
    if total<=0:raise ValueError("Unbound shoulder")
    blend=Matrix(((0.,0.,0.,0.),)*4)
    for name,w in weights.items():
        w/=total
        group=cloth.vertex_groups.get(name) or cloth.vertex_groups.new(name=name)
        group.add([i],w,"REPLACE")
        bone=bones[name];blend+=(bone.matrix@bone.bone.matrix_local.inverted())*w
    transform=rig.matrix_world@blend@rig.matrix_world.inverted()
    if abs(transform.determinant())<1e-6:raise ValueError("Singular shoulder bind")
    mesh.vertices[i].co=transform.inverted()@mesh.vertices[i].co
pins.add(indices,1.,"REPLACE")
mesh.update()
arm=cloth.modifiers.new("Animated shoulder support","ARMATURE");arm.object=rig;arm.vertex_group=pins.name
bpy.context.view_layer.update()
_,bound,_=audit()
bind_error=max((p-q).length for p,q in zip(bound,rest))
if bind_error>1e-5:raise ValueError("Shoulder binding shifted fit")
body.modifiers.new("Native body collision","COLLISION")
body.collision.thickness_outer=.005;body.collision.thickness_inner=.002;body.collision.cloth_friction=5
mod=cloth.modifiers.new("Free gravity cloth","CLOTH");s=mod.settings
s.quality=32;s.mass=.18;s.tension_stiffness=15;s.compression_stiffness=15;s.shear_stiffness=8;s.bending_stiffness=.12
s.vertex_group_mass=pins.name
c=mod.collision_settings;c.use_collision=True;c.distance_min=.003;c.collision_quality=12;c.use_self_collision=True;c.self_distance_min=.003
scene.gravity=(0,0,-9.81);mod.point_cache.frame_start=1;mod.point_cache.frame_end=last
report.update({"vertices":len(rest),"triangles":len(tri),"support_vertices":len(indices),"binding_error_m":bind_error})
write(report)
cache=[];joints=[];previous=None
for frame in range(1,last+1):
    scene.frame_set(frame);bpy.context.view_layer.update()
    row,verts,faces=audit()
    if faces!=tri:raise ValueError("Changed physical panel topology")
    pos=np.asarray([tuple(v) for v in verts],dtype=np.float32)
    if not np.isfinite(pos).all():raise ValueError("Nonfinite cloth")
    speeds=np.linalg.norm((pos-previous)*30,axis=1) if previous is not None else np.zeros(len(pos))
    row.update({"frame":frame,"rms_velocity_m_s":float(np.sqrt(np.mean(speeds**2))),"maximum_velocity_m_s":float(speeds.max())})
    report["samples"].append(row);previous=pos
    if frame>=first:
        sample=[tuple(point(p.name)) for p in bones]
        if gait_mode:
            error=float(np.linalg.norm(np.asarray(sample)-expected_joints[frame-first],axis=1).max())
            if error>1e-5:raise ValueError("Baked cloth simulation changed independent measured gait")
        cache.append(pos);joints.append(sample)
    if frame%10==0 or frame==last:write(report)
settled=report["samples"][first-13:first-1]
motion=report["samples"][first-1:]
report["settling_pass"]=len(settled)==12 and all(r["rms_velocity_m_s"]<=.03 and r["maximum_velocity_m_s"]<=.12 for r in settled)
if gait_mode:
    report["dressing_transition_max_body_intersections"]=max(r["body_intersections"] for r in report["samples"][:first-1])
    report["dressing_transition_max_self_intersections"]=max(r["self_intersections"] for r in report["samples"][:first-1])
    report["settling_pass"]=report["settling_pass"] and all(not r["body_intersections"] and not r["self_intersections"] for r in settled)
report["technical_pass"]=report["settling_pass"] and len(motion)==145 and all(not r["body_intersections"] and not r["self_intersections"] for r in motion)
write(report)
# Keep rejected motion diagnostic evidence separate; never export a playable
# candidate when any frame intersects or the pre-roll has not settled.
if report["technical_pass"]:
    np.savez_compressed(out/"panel-deformation.npz",positions=np.stack(cache),triangles=np.asarray(tri,dtype=np.uint32),uv=np.asarray(uvs,dtype=np.float32),joints=np.asarray(joints),bone_names=np.asarray([p.name for p in bones]),frames=np.arange(first,last+1),fps=np.asarray([30]))
    report["cache_sha256"]=sha(out/"panel-deformation.npz");write(report)
# Render moving diagnostic samples from evaluated native geometry. No second
# skinning. Sample every third source frame at 10 fps for bounded hosted cost.
for m in list(cloth.modifiers):cloth.modifiers.remove(m)
scene.world=bpy.data.worlds.new("Soft daylight review");scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.45
target=Vector((0,0,1.0))
for offset,power in (((-2,-3,2.0),180),((2,1,2.0),70)):
    bpy.ops.object.light_add(type="AREA",location=target+Vector(offset));light=bpy.context.object;light.data.energy=power;light.data.size=2.5
    light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.object.camera_add(location=(.5,-3.8,1.25));camera=bpy.context.object
camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler();camera.data.type="ORTHO";camera.data.ortho_scale=2.25;scene.camera=camera
scene.render.engine="CYCLES";scene.cycles.samples=8;scene.cycles.use_denoising=True
scene.render.resolution_x=480;scene.render.resolution_y=480;scene.render.resolution_percentage=100
frames=out/"frames";frames.mkdir()
for index in range(0,len(cache),3):
    scene.frame_set(first+index)
    for v,p in zip(mesh.vertices,cache[index]):v.co=Vector(p)
    mesh.update();bpy.context.view_layer.update()
    actual,_=surface(cloth)
    if max((p-Vector(q)).length for p,q in zip(actual,cache[index]))>1e-6:raise ValueError("Replay residual")
    if gait_mode:
        displacement=Vector(joints[index][list(bones.keys()).index("root")])-Vector(joints[0][list(bones.keys()).index("root")])
        camera.location=Vector((.5,-3.8,1.25))+displacement
    scene.render.filepath=str(frames/f"frame-{index//3:04d}.png");bpy.ops.render.render(write_still=True)
report["native_diagnostic_frames"]={p.name:sha(p) for p in sorted(frames.glob("*.png"))}
write(report)
if report["technical_pass"]:
    # Rebuild the *same* measured pose matrices at the source clock, omit the
    # retired rigid garment and physical mesh from GLB (cloth cache is separate).
    rig.animation_data_clear()
    for frame,pose in enumerate(poses,1):
        for p in bones:
            p.matrix_basis=pose[p.name]
            for channel in ("location","rotation_quaternion","scale"):
                p.keyframe_insert(data_path=channel,frame=frame,group=p.name)
    rig.animation_data.action.name="Physical panel measured performance"
    scene.frame_start=1;scene.frame_end=145;scene.frame_set(1)
    bpy.context.view_layer.update()
    # Compare every rekeyed pose with the original simulated witness before
    # export; Godot independently compares the exported animation afterwards.
    for index in range(145):
        scene.frame_set(index+1);bpy.context.view_layer.update()
        error=max((point(p.name)-Vector(q)).length for p,q in zip(bones,joints[index]))
        if error>1e-5:raise ValueError("Rekeyed pose changed measured cloth wearer")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in (rig,body,bpy.data.objects["SourceHighPolyEyes"],bpy.data.objects["ScalpRootedStrandHair"],bpy.data.objects["AnatomicalBrowFibers"]):obj.select_set(True)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.export_scene.gltf(filepath=str(out/"measured-actor.glb"),export_format="GLB",use_selection=True,export_animations=True,export_frame_range=True,export_force_sampling=True,export_animation_mode="ACTIVE_ACTIONS")
    report["actor_sha256"]=sha(out/"measured-actor.glb");write(report)
print("NATIVE_PANEL_TUNIC",json.dumps({"technical_pass":report["technical_pass"],"frames":len(motion),"images":len(report["native_diagnostic_frames"])}))
