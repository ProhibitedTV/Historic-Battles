"""Run inside Blender: generate static mesh LOD candidates with explicit scale.
Never decimate rigged characters. No automatic promotion."""
import argparse,json,sys
from pathlib import Path
import bpy

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("source",type=Path);p.add_argument("output",type=Path)
p.add_argument("--height-metres",type=float,required=True)
p.add_argument("--ratio",type=float,default=0.5)
p.add_argument("--roughness",type=float,default=0.8)
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
if not 0<a.ratio<=1 or not 0<a.height_metres<=100 or not 0<=a.roughness<=1:raise ValueError("Invalid scale/material/LOD")
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(a.source.resolve()))
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
if not meshes or any(o.type=="ARMATURE" for o in bpy.context.scene.objects):raise ValueError("Static mesh only")
from mathutils import Vector
corners=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
height=max(v.z for v in corners)-min(v.z for v in corners)
if height<=0:raise ValueError("Degenerate bounds")
factor=a.height_metres/height
for o in bpy.context.scene.objects:
    if o.parent is None:o.scale*=factor;o.location*=factor
for o in meshes:
    bpy.context.view_layer.objects.active=o
    mod=o.modifiers.new("LOD candidate","DECIMATE");mod.ratio=a.ratio
    bpy.ops.object.modifier_apply(modifier=mod.name)
    # Preserve existing textures and authored material channels; adjust only default/unlinked roughness.
    for mat in o.data.materials:
        if mat and mat.use_nodes:
            for node in mat.node_tree.nodes:
                if node.type=="BSDF_PRINCIPLED" and not node.inputs["Roughness"].is_linked:
                    node.inputs["Roughness"].default_value=a.roughness
a.output.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(a.output.resolve()),export_format="GLB")
a.output.with_suffix(".json").write_text(json.dumps({"status":"candidate","blender":bpy.app.version_string,"height_metres":a.height_metres,"ratio":a.ratio,"roughness":a.roughness,"source":str(a.source)},indent=2))
