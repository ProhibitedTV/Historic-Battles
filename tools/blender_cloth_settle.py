"""Gravity-settled wool wrap on exact existing clothed engineering control.

Candidate only. No historical costume approval, new body, or production VAT changes.
Preserve source bytes. Native Blender cloth simulation, sequential frame evaluation,
strict intersection audit; export a deformation cache only on technical acceptance.
"""
import bpy,sys,json,math,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree

source,wrap_file,out=map(Path,sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=False)
PINS={"motion":"8d4fae684c5e46034babe71bbe943b35e9dece38a8c9222ff746364f5adda19c",
      "wrap":"2836b45f631a97ebc29e2d6de129496ad4b7753bbb0c9765906c28a7ab9846df"}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(report):(out/"simulation.json").write_text(json.dumps(report,indent=2)+"\n")
if digest(source)!=PINS["motion"] or digest(wrap_file)!=PINS["wrap"]:raise ValueError("Changed sealed source")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps=30;bpy.context.scene.render.fps_base=1
bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
scene=bpy.context.scene
rigs=[o for o in scene.objects if o.type=="ARMATURE"]
if len(rigs)!=1 or len(rigs[0].data.bones)!=163:raise ValueError("Changed rig")
rig=rigs[0];body=bpy.data.objects["MakeHumanBody"];under=bpy.data.objects["IndependentTwoPanelTunic"]
action=rig.animation_data.action if rig.animation_data else None
if action is None:raise ValueError("Missing exact performance")
scene.render.fps=30;scene.render.fps_base=1
start,end=map(round,action.frame_range)
if not 140<=end-start<=147:raise ValueError("Unexpected native action duration")
def evaluated(obj):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.data;m.calc_loop_triangles()
    return [ev.matrix_world@v.co for v in m.vertices],[tuple(p.vertices) for p in m.loop_triangles]
def trees(obj):
    v,t=evaluated(obj);return v,t,BVHTree.FromPolygons(v,t,all_triangles=True)
def audit(obj):
    v,t,tree=trees(obj);_,_,bt=trees(body);_,_,ut=trees(under)
    self_hits={(min(i,j),max(i,j)) for i,j in tree.overlap(tree) if i!=j and not set(t[i]).intersection(t[j])}
    distances=np.asarray([ut.find_nearest(p)[3] for p in v])
    contact_regions={}
    for name,other in (("body",bt),("underlayer",ut)):
        ids={j for _,j in other.overlap(tree)}
        centers=[sum((v[k] for k in t[j]),Vector())/3 for j in ids]
        if centers:contact_regions[name]={"min":[min(p[a] for p in centers) for a in range(3)],"max":[max(p[a] for p in centers) for a in range(3)]}
    return {"contact_regions":contact_regions,"body_intersections":len(bt.overlap(tree)),"underlayer_intersections":len(ut.overlap(tree)),
            "self_intersections":len(self_hits),"minimum_unsigned_clearance_m":float(distances.min()),
            "median_underlayer_distance_m":float(np.median(distances)),
            "near_underlayer_fraction":float(np.mean(distances<=.012))},v,t
scene.frame_set(start);bpy.context.view_layer.update()
def bone_positions():
    return {p.name:(rig.matrix_world@p.matrix).translation.copy() for p in rig.pose.bones}
pose_first=bone_positions()
scene.frame_set(end);bpy.context.view_layer.update();pose_last=bone_positions()
mid=start+(end-start)//2;scene.frame_set(mid);bpy.context.view_layer.update();pose_mid=bone_positions()
scene.frame_set(start);bpy.context.view_layer.update()
# Retain the imported exact action in a shifted NLA strip with a held lead-in.
# No source keyframes are rewritten; verify mapped poses against the original.
settle=120;motion_start=1+settle;motion_end=motion_start+end-start
ad=rig.animation_data;slot=ad.action_slot
ad.action=None
track=ad.nla_tracks.new();track.name="Sealed motion after gravity settle"
strip=track.strips.new("Sealed quiet breathing",motion_start,action)
if slot is not None:strip.action_slot=slot
strip.action_frame_start=start;strip.action_frame_end=end
strip.frame_start=motion_start;strip.frame_end=motion_end
strip.extrapolation="HOLD";strip.blend_type="REPLACE";strip.blend_in=0;strip.blend_out=0
for frame,expected in ((1,pose_first),(motion_start,pose_first),(motion_start+mid-start,pose_mid),(motion_end,pose_last)):
    scene.frame_set(frame);bpy.context.view_layer.update()
    actual=bone_positions()
    if max((actual[k]-p).length for k,p in expected.items())>.0001:raise ValueError("Shifted motion does not match original pose")
scene.frame_set(1);bpy.context.view_layer.update()
before=set(scene.objects)
bpy.ops.import_scene.gltf(filepath=str(wrap_file.resolve()))
new=[o for o in scene.objects if o not in before and o.type=="MESH"]
if len(new)!=1:raise ValueError("Unexpected independent wrap inventory")
wrap=new[0];wrap.name="SimulatedNorthernWoolCandidate"
if len(wrap.data.vertices)!=3321:raise ValueError("Changed wrap topology")
# Apply object transforms only to the candidate, preserving geometry in world metres.
bpy.ops.object.select_all(action="DESELECT");wrap.select_set(True);bpy.context.view_layer.objects.active=wrap
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
bpy.context.view_layer.update()
base,rest,tri=audit(wrap)
if len(tri)!=6400 or any(base[k] for k in ("body_intersections","underlayer_intersections","self_intersections")) or base["minimum_unsigned_clearance_m"]<.009:
    raise ValueError("Original static fit gate not reproduced")
# Contact-fit audition: reshape the independent wrap before gravity, not
# the sealed wearer. A collision-free envelope is not proof of drape.
# Preserve the shoulder support, topology, UVs and original cloth metric
# within a bounded engineering strain budget. Reject each unsafe trial.
original_rest=[p.copy() for p in rest]
zmax=max(v.z for v in rest)
protected={i for i,v in enumerate(rest) if v.z>=zmax-.032 and abs(v.x)<.23}
edges=[tuple(e.vertices) for e in wrap.data.edges]
adj=[set() for _ in rest]
for a,b in edges:adj[a].add(b);adj[b].add(a)
lengths=np.asarray([(rest[a]-rest[b]).length for a,b in edges])
if np.any(lengths<1e-7):raise ValueError("Degenerate source cloth edge")
_,_,under_tree=trees(under)
def apply_fit(points):
    for v,p in zip(wrap.data.vertices,points):v.co=p
    wrap.data.update();wrap.update_tag();bpy.context.view_layer.update()
def fit_score(row):
    return row["median_underlayer_distance_m"]
fit_history=[]
current=[p.copy() for p in rest];current_row=base
for iteration in range(12):
    raw=[]
    for i,p in enumerate(current):
        q,normal,_,distance=under_tree.find_nearest(p)
        move=Vector()
        if i not in protected and q is not None and distance>.018:
            # Move toward the actual evaluated underlayer, leaving solver
            # margin. The fit is an initial condition, never animated pins.
            move=(q-p).normalized()*min(.006,(distance-.018)*.45)
        raw.append(move)
    moves=[Vector() if i in protected else raw[i]*.65+sum((raw[j] for j in adj[i]),Vector())*(.35/max(1,len(adj[i]))) for i in range(len(current))]
    accepted=False
    for scale in (1.,.5,.25,.125):
        trial=[]
        for i,p in enumerate(current):
            delta=p+moves[i]*scale-original_rest[i]
            trial.append(original_rest[i]+(delta.normalized()*.055 if delta.length>.055 else delta))
        new_lengths=np.asarray([(trial[a]-trial[b]).length for a,b in edges])
        strain=float(np.max(np.abs(new_lengths/lengths-1)))
        if strain>.18:continue
        apply_fit(trial)
        row,points,faces=audit(wrap)
        if faces!=tri:raise ValueError("Contact fit changed topology")
        if any(row[k] for k in ("body_intersections","underlayer_intersections","self_intersections")) or row["minimum_unsigned_clearance_m"]<.009 or fit_score(row)>=fit_score(current_row)-1e-5:
            continue
        current=[p.copy() for p in points];current_row=row
        fit_history.append({"iteration":iteration,"scale":scale,"maximum_edge_strain":strain,**row})
        accepted=True
        break
    if not accepted:
        apply_fit(current)
        break
apply_fit(current)
fit_baseline,rest,fit_faces=audit(wrap)
if fit_faces!=tri or any(fit_baseline[k] for k in ("body_intersections","underlayer_intersections","self_intersections")) or fit_baseline["minimum_unsigned_clearance_m"]<.009:
    raise ValueError("Contact-fit initial condition failed unchanged clearance")
fit_report={"source_artifact":15653635455,"initial":base,"fitted":fit_baseline,"accepted_steps":fit_history,
            "maximum_rest_displacement_m":max((p-q).length for p,q in zip(rest,original_rest)),
            "candidate_only":True}
(out/"contact-fit.json").write_text(json.dumps(fit_report,indent=2)+"\n")
# Pin a narrow upper rear/shoulder band; these constraints represent a
# hypothetical supported wrap, not an inferred historic clasp. No full-shell pin.
zmax=max(v.z for v in rest)
pins=wrap.vertex_groups.new(name="Hypothetical shoulder support")
indices=[i for i,v in enumerate(rest) if v.z>=zmax-.032 and abs(v.x)<.23]
if not 3<=len(indices)<len(rest)//10:raise ValueError("Unexpected shoulder support inventory")
pins.add(indices,1.0,"REPLACE")
# Supported vertices must follow their wearer, not remain fixed in world space.
# Transfer only existing skeletal weights; inverse-bind against the exact first
# evaluated source pose so introducing this modifier does not move the fit.
body_points,_,_=trees(body)
kd=KDTree(len(body_points))
for i,p in enumerate(body_points):kd.insert(p,i)
kd.balance()
body_groups={g.index:g.name for g in body.vertex_groups}
for i in indices:
    point=rest[i]
    nearest=kd.find_n(point,3);weights={};total=sum(1/max(d,.0001) for _,_,d in nearest)
    for _,index,d in nearest:
        influence=(1/max(d,.0001))/total
        for group in body.data.vertices[index].groups:
            name=body_groups[group.group]
            if name in rig.pose.bones:weights[name]=weights.get(name,0)+influence*group.weight
    mass=sum(weights.values())
    if mass<=0:raise ValueError("No source skin weights at cloth support")
    blend=Matrix(((0.,0.,0.,0.),)*4)
    for name,value in weights.items():
        value/=mass
        group=wrap.vertex_groups.get(name) or wrap.vertex_groups.new(name=name)
        group.add([i],value,"REPLACE")
        bone=rig.pose.bones[name]
        blend+=(bone.matrix@bone.bone.matrix_local.inverted())*value
    transform=wrap.matrix_world.inverted()@rig.matrix_world@blend@rig.matrix_world.inverted()@wrap.matrix_world
    if abs(transform.determinant())<1e-6:raise ValueError("Singular cloth binding")
    wrap.data.vertices[i].co=transform.inverted()@wrap.data.vertices[i].co
wrap.data.update()
follow=wrap.modifiers.new("Sealed wearer support motion","ARMATURE");follow.object=rig;follow.vertex_group=pins.name
bpy.context.view_layer.update()
bound,_,_=trees(wrap)
binding_error=max((a-b).length for a,b in zip(bound,rest))
if binding_error>.00001:raise ValueError("Support binding changed original cloth fit")
for obj in (body,under):
    obj.modifiers.new("Native fabric contact","COLLISION")
    obj.collision.thickness_outer=.008
    obj.collision.thickness_inner=.002
    obj.collision.cloth_friction=5.0
# Illustrative wool response, not measured archaeological textile properties.
mod=wrap.modifiers.new("Gravity settled wool","CLOTH")
s=mod.settings;s.quality=32;s.mass=.22;s.tension_stiffness=15;s.compression_stiffness=15
s.shear_stiffness=8;s.bending_stiffness=.16;s.tension_damping=5;s.compression_damping=5
s.shear_damping=5;s.bending_damping=.5;s.air_damping=2
s.vertex_group_mass=pins.name
c=mod.collision_settings;c.use_collision=True;c.distance_min=.003;c.collision_quality=12
c.use_self_collision=True;c.self_distance_min=.004;c.self_friction=5
scene.gravity=(0,0,-9.81);scene.frame_start=1;scene.frame_end=motion_end
mod.point_cache.frame_start=1;mod.point_cache.frame_end=motion_end
report={"sources":PINS,"blender":bpy.app.version_string,"baseline":base,"contact_fit":fit_report,"fps":30,
        "settle_frames":settle,"motion_start":motion_start,"motion_end":motion_end,
        "pin_vertices":len(indices),"support_follows_sealed_rig":True,"binding_max_error_m":binding_error,
        "solver_quality":s.quality,"collision_quality":c.collision_quality,"samples":[],"visual_approved":False,
        "historical_approved":False,"publication_approved":False,"technical_pass":False}
save(report)
# Sequential evaluation (never jump forward through an uncached cloth solve).
# Audit every frame used for playback; settle frames are retained as diagnostics.
cache=[];review={};previous_pos=None;rest_array=np.asarray([tuple(p) for p in rest],dtype=np.float32)
review_frames={1,motion_start,motion_start+(motion_end-motion_start)//2,motion_end}
for frame in range(1,motion_end+1):
    scene.frame_set(frame);bpy.context.view_layer.update()
    row,vertices,faces=audit(wrap)
    if faces!=tri:raise ValueError("Changed simulation topology")
    pos=np.asarray([tuple(p) for p in vertices],dtype=np.float32)
    if not np.isfinite(pos).all():raise ValueError("Nonfinite simulated cloth")
    speeds=np.linalg.norm((pos-previous_pos)*30,axis=1) if previous_pos is not None else np.zeros(len(pos))
    row["rms_velocity_m_s"]=float(np.sqrt(np.mean(speeds**2)))
    row["maximum_velocity_m_s"]=float(speeds.max())
    previous_pos=pos.copy()
    row["frame"]=frame
    row["maximum_displacement_m"]=float(np.linalg.norm(pos-rest_array,axis=1).max())
    report["samples"].append(row)
    if frame>=motion_start:cache.append(pos)
    if frame in review_frames:review[frame]=pos.copy()
    if frame%10==0 or frame==motion_end:save(report)
motion_rows=[r for r in report["samples"] if r["frame"]>=motion_start]
settled_rows=[r for r in report["samples"] if motion_start-12<=r["frame"]<motion_start]
# Quiet-breathing commissioning limits, not ancient textile measurements.
report["settling_gate"]={"window_frames":12,"maximum_rms_velocity_m_s":.03,"maximum_vertex_velocity_m_s":.12}
report["settling_pass"]=len(settled_rows)==12 and all(r["rms_velocity_m_s"]<=.03 and r["maximum_velocity_m_s"]<=.12 for r in settled_rows)
report["technical_pass"]=report["settling_pass"] and all(not any(r[k] for k in ("body_intersections","underlayer_intersections","self_intersections")) for r in motion_rows)
report["maximum_motion_contacts"]={k:max(r[k] for r in motion_rows) for k in ("body_intersections","underlayer_intersections","self_intersections")}
report["settled_median_underlayer_distance_m"]=motion_rows[0]["median_underlayer_distance_m"]
report["settled_near_underlayer_fraction"]=motion_rows[0]["near_underlayer_fraction"]
report["cache_exported"]=False
if report["technical_pass"]:
    # Portable, exact world-space vertex samples and topology. Import/playback
    # adapter in Godot remains a separate validation gate.
    cache_path=out/"cloth-deformation.npz"
    # GLB import splits UV seams into distinct vertices; refuse ambiguous UVs.
    uv_layer=wrap.data.uv_layers.active
    if uv_layer is None:raise ValueError("Missing cloth UVs")
    uv=np.full((len(rest),2),np.nan,dtype=np.float32)
    for loop in wrap.data.loops:
        i=loop.vertex_index;value=np.asarray(uv_layer.data[loop.index].uv,dtype=np.float32)
        if np.isfinite(uv[i]).all() and not np.allclose(uv[i],value,atol=1e-6,rtol=0):raise ValueError("Ambiguous cloth UV seam")
        uv[i]=value
    if not np.isfinite(uv).all():raise ValueError("Missing cloth UV vertex")
    np.savez_compressed(cache_path,positions=np.stack(cache),triangles=np.asarray(tri,dtype=np.uint32),uv=uv,
                        frames=np.arange(motion_start,motion_end+1,dtype=np.int32),fps=np.asarray([30]))
    report["cache_exported"]=True;report["cache_sha256"]=digest(cache_path)
save(report)
# Matched stills from the actual simulated vertex samples, including failed
# candidates for diagnosis. Remove simulation only from this in-memory copy.
# Cached positions already include both support skinning and cloth physics.
# Remove both modifiers before replay, otherwise pinned vertices are skinned twice.
for modifier in list(wrap.modifiers):wrap.modifiers.remove(modifier)
render_errors={}
scene.world=bpy.data.worlds.new("Neutral cloth review");scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.22
target=Vector((0,0,1.15))
for offset,power in (((-2,-3,1.2),220),((2,1,2.0),130)):
    bpy.ops.object.light_add(type="AREA",location=target+Vector(offset))
    light=bpy.context.object;light.data.energy=power;light.data.size=1.7
    light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.object.camera_add(location=(.3,-3.5,1.36));camera=bpy.context.object
camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler();camera.data.type="ORTHO";camera.data.ortho_scale=1.48;scene.camera=camera
scene.render.engine="CYCLES";scene.cycles.samples=24;scene.cycles.use_denoising=True
scene.render.resolution_x=960;scene.render.resolution_y=960;scene.render.resolution_percentage=100
for frame,pos in sorted(review.items()):
    scene.frame_set(frame)
    for v,p in zip(wrap.data.vertices,pos):v.co=Vector(p)
    wrap.data.update();bpy.context.view_layer.update()
    actual,actual_faces=evaluated(wrap)
    error=max((point-Vector(expected)).length for point,expected in zip(actual,pos))
    if actual_faces!=tri or error>1e-6:raise ValueError("Still replay changed sampled cloth")
    render_errors[str(frame)]=error
    scene.render.filepath=str(out/f"frame-{frame:04d}.png");bpy.ops.render.render(write_still=True)
report["render_replay_max_error_m"]=render_errors
report["views"]={p.name:digest(p) for p in out.glob("*.png")}
save(report)
print("CLOTH_SIMULATION_REVIEW",json.dumps({"technical_pass":report["technical_pass"],"cache_exported":report["cache_exported"],"maximum_motion_contacts":report["maximum_motion_contacts"]}),flush=True)
# A rejected audition is valid diagnostic work; it exports no playable cache.
