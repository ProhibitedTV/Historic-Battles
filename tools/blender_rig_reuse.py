"""Blender exact-skeleton animation reuse for reviewed historical rig candidates.
Rejects incompatible bone topology/rest pose rather than claiming general retargeting."""
import argparse,json,sys,hashlib
from pathlib import Path
import bpy

def load(path):
    before=set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    return [o for o in bpy.context.scene.objects if o not in before]

def signature(arm):
    return {b.name:{"parent":b.parent.name if b.parent else None,
                    "rest":[round(v,5) for row in b.matrix_local for v in row]}
            for b in arm.data.bones}

def check(objects):
    arms=[o for o in objects if o.type=="ARMATURE"]
    if len(arms)!=1:raise ValueError("Exactly one armature required")
    arm=arms[0]
    meshes=[o for o in objects if o.type=="MESH" and any(m.type=="ARMATURE" and m.object==arm for m in o.modifiers)]
    if not meshes:raise ValueError("No skinned mesh")
    for mesh in meshes:
        if not mesh.vertex_groups:raise ValueError("No vertex weights")
        if any(not v.groups for v in mesh.data.vertices):raise ValueError("Unweighted vertices")
    return arm,meshes

def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("target",type=Path);p.add_argument("donor",type=Path);p.add_argument("output",type=Path)
p.add_argument("--action",required=True)
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
target=load(a.target);arm,meshes=check(target)
before=set(bpy.data.actions)
donor=load(a.donor);source,_=check(donor)
if signature(arm)!=signature(source):raise ValueError("Incompatible rest pose or bone hierarchy: author retarget mapping separately")
if any(abs(x-y)>1e-5 for x,y in zip(arm.scale,source.scale)):raise ValueError("Armature scale mismatch")
actions=[action for action in bpy.data.actions if action not in before and (action.name==a.action or action.name.startswith(a.action+"."))]
if len(actions)!=1:raise ValueError("Missing or ambiguous donor animation")
action=actions[0]
# Remove donor geometry while retaining the action datablock.
action.use_fake_user=True
for obj in donor:bpy.data.objects.remove(obj,do_unlink=True)
arm.animation_data_clear()
arm.animation_data_create();arm.animation_data.action=action
bpy.ops.object.select_all(action="DESELECT")
for obj in target:obj.select_set(True)
bpy.context.view_layer.objects.active=arm
a.output.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(a.output.resolve()),export_format="GLB",use_selection=True,export_animations=True)
a.output.with_suffix(".json").write_text(json.dumps({"status":"candidate","target_sha256":hash_file(a.target),"donor_sha256":hash_file(a.donor),"output_sha256":hash_file(a.output),"blender":bpy.app.version_string,"bones":len(arm.data.bones),"action":action.name,"method":"exact rest-skeleton reuse; no automatic retargeting"},indent=2))
