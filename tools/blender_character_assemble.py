"""Blender modular character assembly. Reviewed compatible parts only; no automatic rigging."""
import argparse,hashlib,json,sys
from pathlib import Path
import bpy

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

def load(path):
    before=set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    return [x for x in bpy.context.scene.objects if x not in before]

def skeleton(arm):
    return {b.name:(b.parent.name if b.parent else None,tuple(round(v,5) for row in b.matrix_local for v in row)) for b in arm.data.bones}

def inspect(objects):
    arms=[o for o in objects if o.type=="ARMATURE"]
    meshes=[o for o in objects if o.type=="MESH"]
    if len(arms)!=1 or not meshes:raise ValueError("Require one armature and skinned mesh")
    arm=arms[0];bones=set(arm.data.bones.keys())
    for mesh in meshes:
        mods=[m for m in mesh.modifiers if m.type=="ARMATURE" and m.object==arm]
        if len(mods)!=1 or not mesh.data.materials:raise ValueError("Missing skin or material")
        for v in mesh.data.vertices:
            weights=[g.weight for g in v.groups if mesh.vertex_groups[g.group].name in bones and g.weight>0]
            if not weights or abs(sum(weights)-1)>0.02:raise ValueError("Invalid deform weights")
    return arm,meshes

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--recipe",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    recipe=json.loads(a.recipe.read_text(encoding="utf-8"))
    if recipe["schema"]!=1 or recipe["status"]!="reviewed-compatible" or not recipe["reviewer"].strip():raise ValueError("Reviewed recipe required")
    parts=recipe["parts"]
    if [x["kind"] for x in parts]!=["body","head","wardrobe"]:raise ValueError("Expected body, head and wardrobe")
    if any(x["family"]!=recipe["family"] or not x["rights"].strip() for x in parts):raise ValueError("Family or rights mismatch")
    if a.out.exists():raise ValueError("Output already exists")
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    target=None;signature=None
    meshes=[]
    for item in parts:
        src=(a.recipe.parent/item["file"]).resolve()
        if not src.is_relative_to(a.recipe.parent.resolve()) or digest(src)!=item["sha256"]:raise ValueError("Part identity mismatch")
        objects=load(src);arm,skin=inspect(objects)
        sig=skeleton(arm)
        if target is None:
            target=arm;signature=sig
        else:
            if signature!=sig or any(abs(x-y)>1e-5 for row,other in zip(arm.matrix_world,target.matrix_world) for x,y in zip(row,other)):
                raise ValueError("Incompatible rest skeleton or scale")
            for mesh in skin:
                matrix=mesh.matrix_world.copy()
                mesh.parent=target
                mesh.matrix_world=matrix
                for mod in mesh.modifiers:
                    if mod.type=="ARMATURE":mod.object=target
            for obj in objects:
                if obj not in skin:bpy.data.objects.remove(obj,do_unlink=True)
        meshes.extend(skin)
    bpy.context.view_layer.update()
    # World-space scale; note Blender import maps glTF Y-up to Z-up.
    points=[obj.matrix_world @ v.co for obj in meshes for v in obj.data.vertices]
    height=max(v.z for v in points)-min(v.z for v in points)
    if not 1.35<=height<=2.15:raise ValueError("Human scale outside review envelope")
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    for mesh in meshes:mesh.select_set(True)
    bpy.context.view_layer.objects.active=target
    a.out.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(a.out.resolve()),export_format="GLB",use_selection=True,export_animations=True)
    a.out.with_suffix(".json").write_text(json.dumps({"status":"candidate","recipe_sha256":digest(a.recipe),"sha256":digest(a.out),"height_m":height,"bones":len(signature),"parts":parts,"blender":bpy.app.version_string,"review_required":["neck seam","clothing penetration","skin/material continuity","pose and animation deformation","historical evidence"]},indent=2))
if __name__=="__main__":main()
