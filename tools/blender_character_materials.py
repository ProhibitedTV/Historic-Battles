"""Blender authored material assignment by explicit slot name; preserve existing texture maps."""
import argparse,json,sys,hashlib
from pathlib import Path
import bpy
p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("output",type=Path)
p.add_argument("--cloth-slot",required=True);p.add_argument("--armor-slot",required=True)
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
if a.cloth_slot==a.armor_slot:raise ValueError("Distinct material slots required")
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(a.source.resolve()))
for name,roughness,metallic in ((a.cloth_slot,0.85,0.0),(a.armor_slot,0.43,1.0)):
    mat=bpy.data.materials.get(name)
    if mat is None or not mat.use_nodes:raise ValueError("Material slot missing: "+name)
    nodes=[n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED"]
    if len(nodes)!=1:raise ValueError("Expected one Principled BSDF")
    node=nodes[0]
    for key,value in (("Roughness",roughness),("Metallic",metallic)):
        if not node.inputs[key].is_linked:node.inputs[key].default_value=value
a.output.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(a.output.resolve()),export_format="GLB",export_animations=True)
a.output.with_suffix(".json").write_text(json.dumps({"status":"candidate","source_sha256":hashlib.sha256(a.source.read_bytes()).hexdigest(),"output_sha256":hashlib.sha256(a.output.read_bytes()).hexdigest(),"cloth":a.cloth_slot,"armor":a.armor_slot,"note":"Initial material response; existing maps preserved; not texture generation or historical approval"},indent=2))
