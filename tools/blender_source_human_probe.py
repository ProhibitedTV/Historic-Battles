"""Native Blender import of a sealed sourced male anatomy candidate.
No procedural geometry, no automatic historical or artistic approval.
"""
import bpy,sys,json,math,hashlib,struct
from mathutils import Vector
from pathlib import Path
root=Path(sys.argv[sys.argv.index("--")+1])
source=root/"male-base.glb"
receipt=json.loads((root/"receipt.json").read_text())
digest=hashlib.sha256(source.read_bytes()).hexdigest()
if digest!=receipt["sha256"]:raise ValueError("Changed source")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source))
bpy.context.view_layer.update()
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
rigs=[o for o in bpy.context.scene.objects if o.type=="ARMATURE"]
# Blender may represent the source armature parent as an additional bone.
# Require every original joint name; only the exact non-joint source parent is allowed.
raw=source.read_bytes();length=struct.unpack_from("<I",raw,12)[0];gltf=json.loads(raw[20:20+length])
joints={gltf["nodes"][i]["name"] for i in gltf["skins"][0]["joints"]}
helpers={n["name"] for i,n in enumerate(gltf["nodes"]) if i not in gltf["skins"][0]["joints"] and "mesh" not in n and n.get("children")}
inventory={"source_joints":sorted(joints),"allowed_source_helpers":sorted(helpers),
           "rigs":[{"name":r.name,"bones":sorted(b.name for b in r.data.bones)} for r in rigs],
           "meshes":[{"name":m.name,"vertices":len(m.data.vertices)} for m in meshes]}
(root/"native-import-inventory.json").write_text(json.dumps(inventory,indent=2)+"\n")
print("NATIVE_SOURCE_INVENTORY",json.dumps(inventory),flush=True)
if len(rigs)!=1 or len(joints)!=163:raise ValueError("Wrong native anatomy inventory")
# Blender 5.0 creates a bone display Icosphere on GLB import. It is not source
# character geometry. Exclude only a verified custom-shape object, never a skin.
source_mesh_names={n["name"] for n in gltf["nodes"] if "mesh" in n}
source_meshes=[m for m in meshes if m.name in source_mesh_names]
custom_shapes={pb.custom_shape for pb in rigs[0].pose.bones if pb.custom_shape is not None}
extras=[m for m in meshes if m not in source_meshes]
if len(source_meshes)!=2 or any(m not in custom_shapes or any(mod.type=="ARMATURE" for mod in m.modifiers) for m in extras):
    raise ValueError("Unexpected imported non-source mesh")
inventory["excluded_display_helpers"]=[m.name for m in extras]
(root/"native-import-inventory.json").write_text(json.dumps(inventory,indent=2)+"\n")
meshes=source_meshes
for m in extras:m.hide_render=True
actual={b.name for b in rigs[0].data.bones}
if not joints<=actual or not actual-joints<=helpers:raise ValueError("Source joint identity changed")
points=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
lo=[min(v[i] for v in points) for i in range(3)];hi=[max(v[i] for v in points) for i in range(3)]
if not all(math.isfinite(x) for x in lo+hi):raise ValueError("Non-finite geometry")
height=hi[2]-lo[2]
if abs(height-1.79)>.025 or abs(lo[2])>.02:raise ValueError("Unexpected source scale or footing")
triangles=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in meshes)
if triangles!=109064:raise ValueError("Native geometry changed")
bones={b.name for b in rigs[0].data.bones}
weights=[]
compatibility=[]
for o in meshes:
    groups={g.index:g.name for g in o.vertex_groups}
    count=0;bad=0;maximum=0.0
    for v in o.data.vertices:
        values=[g.weight for g in v.groups if groups.get(g.group) in bones and g.weight>0]
        if values:
            count+=1;maximum=max(maximum,abs(sum(values)-1.0))
            if abs(sum(values)-1)>0.01:bad+=1
    # Compatibility keys are native-import specific. They prevent silently
    # assigning another topology's morphs, or another UV atlas's skin.
    topo=hashlib.sha256()
    for f in o.data.polygons:
        topo.update(struct.pack("<I",len(f.vertices)))
        for index in f.vertices:topo.update(struct.pack("<I",index))
    uv_hash={}
    for layer in o.data.uv_layers:
        h=hashlib.sha256()
        for loop in layer.data:h.update(struct.pack("<ff",*loop.uv))
        uv_hash[layer.name]=h.hexdigest()
    compatibility.append({"mesh":o.name,"vertices":len(o.data.vertices),"topology_sha256":topo.hexdigest(),"uv_sha256":uv_hash})
    weights.append({"mesh":o.name,"vertices":len(o.data.vertices),"weighted":count,"non_unit_weights":bad,"max_weight_sum_error":maximum,"armature_modifier":any(m.type=="ARMATURE" and m.object==rigs[0] for m in o.modifiers)})
if not any(w["weighted"]>1000 and w["armature_modifier"] for w in weights):raise ValueError("No skinned body")
rig=rigs[0]
hierarchy=[(b.name,b.parent.name if b.parent else None) for b in rig.data.bones]
rig_hash=hashlib.sha256(json.dumps(hierarchy,separators=(",",":")).encode()).hexdigest()
required=[f"{n}.{side}" for side in ("L","R") for n in ("upperarm01","lowerarm01","wrist","foot")]
if any(n not in rig.pose.bones for n in required):raise ValueError("Missing known arm and foot chain")
# Author a short neutral idle on the imported rig; no locomotion or contact with props.
# Rotate the upper arm around its own head toward a world-space resting direction.
# Do not change topology, bind matrices, weights, or the original file.
def world_head(name):return rig.matrix_world@rig.pose.bones[name].head
def world_tail(name):return rig.matrix_world@rig.pose.bones[name].tail
initial_wrist={s:world_head("wrist."+s) for s in ("L","R")}
initial_feet={s:world_head("foot."+s) for s in ("L","R")}
upper={s:rig.pose.bones["upperarm01."+s] for s in ("L","R")}
initial={s:upper[s].matrix.copy() for s in upper}
for side in ("L","R"):
    sign=1 if (initial_wrist[side]-world_head("upperarm01."+side)).x>0 else -1
    pb=upper[side]
    old=(pb.tail-pb.head).normalized()
    desired_world=Vector((sign*.14,.025,-1)).normalized()
    desired=(rig.matrix_world.to_3x3().inverted()@desired_world).normalized()
    q=old.rotation_difference(desired)
    mat=(q.to_matrix().to_4x4()@pb.matrix)
    mat.translation=pb.head
    pb.matrix=mat
    bpy.context.view_layer.update()
for side in ("L","R"):
    pb=upper[side]
    pb.rotation_mode="QUATERNION"
    # Set the solved matrix again after changing mode to retain the pose.
    matrix=pb.matrix.copy();pb.matrix=matrix
bpy.context.view_layer.update()
rest={s:upper[s].rotation_quaternion.copy() for s in upper}
samples=[]
for frame,angle in ((1,0),(31,.012),(61,0),(91,-.012),(121,0)):
    bpy.context.scene.frame_set(frame)
    for side in ("L","R"):
        from mathutils import Quaternion
        pb=upper[side];pb.rotation_quaternion=rest[side]@Quaternion((0,1,0),angle)
        pb.keyframe_insert("rotation_quaternion",frame=frame,group=pb.name)
    bpy.context.view_layer.update()
    row={}
    for side in ("L","R"):
        wrist=world_head("wrist."+side);shoulder=world_head("upperarm01."+side)
        if wrist.z>=shoulder.z-.20 or wrist.z>=initial_wrist[side].z-.10:raise ValueError("Resting arm did not lower sufficiently")
        if (world_head("foot."+side)-initial_feet[side]).length>.001:raise ValueError("Unintended foot motion")
        row[side]={"wrist_m":list(wrist),"shoulder_m":list(shoulder),"wrist_drop_m":initial_wrist[side].z-wrist.z}
    samples.append({"frame":frame,"arms":row})
bpy.context.scene.render.fps=30;bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=121
if rig.animation_data and rig.animation_data.action:rig.animation_data.action.name="SourcedNeutralRestCandidate"
bpy.context.scene.frame_set(1)
output=root/"neutral-rest-candidate.glb"
bpy.ops.object.select_all(action="DESELECT")
for obj in meshes+[rig]:obj.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=str(output),export_format="GLB",export_animations=True,use_selection=True)
report={"compatibility":compatibility,"rig_hierarchy_sha256":rig_hash,"rest_candidate":{"samples":samples,"output_sha256":hashlib.sha256(output.read_bytes()).hexdigest(),"approved":False},"source_sha256":digest,"blender":bpy.app.version_string,"height_m":height,"ground_m":lo[2],"bounds_m":[lo,hi],"triangles":triangles,"bones":len(actual),"source_joints":163,"importer_helpers":sorted(actual-joints),"meshes":weights,"source_actions":0,"candidate_actions":len(bpy.data.actions),"image_count":len(bpy.data.images),"rig_native_imported":True,"animation_approved":False,"material_approved":False,"historical_approved":False,"publication_approved":False}
(root/"native-import.json").write_text(json.dumps(report,indent=2)+"\n")
print("NATIVE_SOURCED_MALE",json.dumps(report))
