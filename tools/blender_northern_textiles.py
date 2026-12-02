"""Matched native Blender material comparison on the unchanged draped textile OBJ."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
root,mesh,out=map(Path,sys.argv[sys.argv.index("--")+1:])
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads((root/"receipt.json").read_text())
out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=str(mesh.resolve()))
objects=[o for o in bpy.context.scene.objects if o.type=="MESH"]
if len(objects)!=1:raise ValueError("Expected original textile mesh")
cloth=objects[0];cloth.data.calc_loop_triangles()
if len(cloth.data.loop_triangles)!=7536 or not cloth.data.uv_layers:raise ValueError("Changed textile topology or UV")
points=[cloth.matrix_world@v.co for v in cloth.data.vertices]
lo=Vector(tuple(min(p[i] for p in points) for i in range(3)));hi=Vector(tuple(max(p[i] for p in points) for i in range(3)));center=(lo+hi)/2
scene=bpy.context.scene
scene.world=bpy.data.worlds.new("Neutral review world");scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.22
for offset,energy,size in [((-.6,-.7,.55),22,.45),((.7,.6,.7),12,.5),((0,.3,-.35),4,.55)]:
    bpy.ops.object.light_add(type="AREA",location=center+Vector(offset))
    o=bpy.context.object;o.data.energy=energy;o.data.size=size;o.rotation_euler=(center-o.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.object.camera_add(location=center+Vector((.6,-.8,.7)))
camera=bpy.context.object;camera.rotation_euler=(center-camera.location).to_track_quat("-Z","Y").to_euler()
camera.data.type="ORTHO";camera.data.ortho_scale=max(hi-lo)*1.55;scene.camera=camera
scene.render.engine="CYCLES";scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.render.resolution_x=1280;scene.render.resolution_y=720;scene.render.resolution_percentage=100
records=[]
for row in receipt["candidates"]:
    folder=root/row["id"]
    for name,pin in row["files"].items():
        if digest(folder/name)!=pin:raise ValueError("Changed material map")
    mat=bpy.data.materials.new(row["id"]);mat.use_nodes=True
    nodes=mat.node_tree.nodes;links=mat.node_tree.links
    bsdf=nodes.get("Principled BSDF");bsdf.inputs["Metallic"].default_value=0;bsdf.inputs["Sheen Weight"].default_value=.25
    bsdf.inputs["Sheen Roughness"].default_value=.55
    uv=nodes.new("ShaderNodeTexCoord");scale=nodes.new("ShaderNodeVectorMath");scale.operation="MULTIPLY"
    scale.inputs[1].default_value=(.28/row["tile_m"],.5708407044966674/row["tile_m"],1)
    links.new(uv.outputs["UV"],scale.inputs[0])
    for name,target in [("albedo.png","Base Color"),("roughness.png","Roughness"),("normal.png","Normal")]:
        tex=nodes.new("ShaderNodeTexImage");tex.image=bpy.data.images.load(str(folder/name))
        if name!="albedo.png":tex.image.colorspace_settings.name="Non-Color"
        links.new(scale.outputs[0],tex.inputs["Vector"])
        if name=="normal.png":
            norm=nodes.new("ShaderNodeNormalMap");norm.inputs["Strength"].default_value=1.4;links.new(tex.outputs["Color"],norm.inputs["Color"]);links.new(norm.outputs["Normal"],bsdf.inputs[target])
        else:links.new(tex.outputs["Color"],bsdf.inputs[target])
    cloth.data.materials.clear();cloth.data.materials.append(mat)
    dest=out/(row["id"]+".png");scene.render.filepath=str(dest);bpy.ops.render.render(write_still=True)
    records.append({"id":row["id"],"render_sha256":digest(dest),"source_material_maps":row["files"],"visual_approved":False})
(out/"review.json").write_text(json.dumps({"mesh_sha256":digest(mesh),"material_receipt_sha256":digest(root/"receipt.json"),"reviews":records,"publication_approved":False},indent=2)+"\n")
