"""Blender-only metric normalization; preserve imported rig and animation.
Landmarks are explicit reviewed vertex indices. No bounding-box-as-shoulder shortcut.
"""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
root=Path(sys.argv[sys.argv.index("--")+1]);job=json.loads((root/"order.json").read_text());row=job["source"];spec=job["scale"]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root/"original.glb"))
scene=bpy.context.scene;scene.unit_settings.system="METRIC";scene.unit_settings.scale_length=1
objects=list(scene.objects);meshes=[o for o in objects if o.type=="MESH"];rigs=[o for o in objects if o.type=="ARMATURE"]
if not meshes or not rigs or not bpy.data.actions:raise ValueError("Require imported rig and animation")
if not any(m.image and m.image.size[0]>0 for mat in bpy.data.materials if mat.use_nodes for m in mat.node_tree.nodes if m.type=="TEX_IMAGE"):raise ValueError("Missing photographic texture candidate")
# Clear evaluated animation at reference measurement, without deleting actions.
scene.frame_set(0)
for rig in rigs:rig.data.pose_position="REST"
bpy.context.view_layer.update()
def point(name):
    w=row["landmarks"][name];o=bpy.data.objects.get(w["mesh"])
    if o not in meshes or w["vertex"]>=len(o.data.vertices):raise ValueError("Invalid reviewed vertex "+name)
    return o.matrix_world@o.data.vertices[w["vertex"]].co
pts={name:point(name) for name in row["landmarks"]}
direction={"+X":Vector((1,0,0)),"-X":Vector((-1,0,0)),"+Y":Vector((0,1,0)),"-Y":Vector((0,-1,0))}[row["forward"]]
front,back=("bill_tip","tail_tip") if spec["metric"]=="bill_tail_length" else ("nose","rump")
length=(pts[front]-pts[back]).dot(direction)
if length<=0:raise ValueError("Forward witness inconsistent")
metric=spec["metric"];dimension=pts["shoulder"].z-pts["ground"].z if metric=="shoulder_height" else length
if not math.isfinite(dimension) or dimension<=0:raise ValueError("Invalid reference dimension")
scale=spec["target_m"]/dimension;length_m=length*scale
if not spec["length_range_m"][0]<=length_m<=spec["length_range_m"][1]:raise ValueError("Anatomical proportions outside sourced range")
if not .0001<=scale<=10000:raise ValueError("Unreasonable scale")
# Rotate to Blender +Y forward (Godot -Z after glTF coordinate conversion), center at
# horizontal body midpoint and measured ground. Single root preserves skin transforms.
mid=(pts[front]+pts[back])*.5;origin=Vector((mid.x,mid.y,pts["ground"].z))
angle=math.pi/2-math.atan2(direction.y,direction.x)
transform=Matrix.Scale(scale,4)@Matrix.Rotation(angle,4,"Z")@Matrix.Translation(-origin)
parent=bpy.data.objects.new("WildlifeMetricRoot",None);scene.collection.objects.link(parent)
for obj in objects:
    if obj.parent is None:
        world=obj.matrix_world.copy();obj.parent=parent;obj.matrix_world=world
parent.matrix_world=transform
bpy.context.view_layer.update()
points={name:point(name) for name in row["landmarks"]}
after=points["shoulder"].z-points["ground"].z if metric=="shoulder_height" else (points[front]-points[back]).y
if abs(after-spec["target_m"])>.0001 or abs(points["ground"].z)>.0001:raise ValueError("Normalization verification failed")
tris=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes)
if not 500<=tris<=300000:raise ValueError("Outside candidate geometry budget")
for rig in rigs:rig.data.pose_position="POSE"
bpy.context.view_layer.update()
output=root/"normalized.glb";bpy.ops.export_scene.gltf(filepath=str(output),export_format="GLB",export_animations=True)
report={"taxon":row["taxon"],"scale_factor":scale,"reference_metric":metric,"measured_m":after,"body_length_m":length_m,"triangles":tris,"armatures":len(rigs),"actions":sorted(a.name for a in bpy.data.actions),"ground_reference_m":points["ground"].z,"orientation":"Blender +Y, glTF -Z","output_sha256":hashlib.sha256(output.read_bytes()).hexdigest(),"terrain_contact_approved":False,"locomotion_approved":False,"visual_approved":False,"publication_approved":False}
(root/"measurement.json").write_text(json.dumps(report,indent=2)+"\n")
