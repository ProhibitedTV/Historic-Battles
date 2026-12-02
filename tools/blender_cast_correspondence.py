"""Match original MakeHuman geometry and UVs before applying acquired skin or morphs.
Never mutate sealed input GLB or VAT assets. Clothed portrait candidates only.
"""
import bpy,sys,json,zipfile,hashlib,math
from pathlib import Path
from mathutils import Vector
from mathutils.kdtree import KDTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
import blender_human_core as core
source,glb,assets,out=map(Path,sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=False)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,value):(out/name).write_text(json.dumps(value,indent=2)+"\n")
PIN="0e10ab23b8f83d62c5c89e8f78e3ef9736233ad3e2733567d4de5f837c78c972"
if digest(glb)!=PIN:raise ValueError("Changed fitted control")
from source_human import git_blob,FILES
if git_blob((source/"base.obj").read_bytes())!=FILES["makehuman/data/3dobjs/base.obj"]:raise ValueError("Changed original topology")
verts,uvs,faces,_=core.parse_obj(source/"base.obj")
used=sorted({v for f in faces for v,_ in f})
ground=min(verts[i].y*.1 for i in used)
points={i:Vector((verts[i].x*.1,-verts[i].z*.1,verts[i].y*.1-ground)) for i in used}
tree=KDTree(len(used))
for i in used:tree.insert(points[i],i)
tree.balance()
src_uv={i:set() for i in used};src_faces={i:set() for i in used}
for j,face in enumerate(faces):
    for i,u in face:
        src_uv[i].add(uvs[u]);src_faces[i].add(j)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(glb))
body=bpy.data.objects["MakeHumanBody"];rigs=[x for x in bpy.context.scene.objects if x.type=="ARMATURE"]
# Native review 15629189705 exposes the same opaque corneal-shell bug
# previously corrected in Godot character_study.gd. Preserve the embedded
# atlas and eye geometry; make the source alpha-zero shell transparent.
eyes=[m for m in bpy.data.materials if "Sourced brown eye candidate" in m.name]
if len(eyes)!=1:raise ValueError("Missing exact sourced eye material")
eye=eyes[0];nodes=eye.node_tree.nodes;links=eye.node_tree.links
eye_bsdf=[n for n in nodes if n.type=="BSDF_PRINCIPLED"]
eye_images=[n for n in nodes if n.type=="TEX_IMAGE" and n.image]
if len(eye_bsdf)!=1 or len(eye_images)!=1:raise ValueError("Unexpected eye material inventory")
eye_bsdf=eye_bsdf[0];eye_tex=eye_images[0];image=eye_tex.image
if not image.packed_file or image.channels!=4:raise ValueError("Missing embedded RGBA eye atlas")
eye_hash=hashlib.sha256(bytes(image.packed_file.data)).hexdigest()
# Blender RNA pixel arrays do not support extended slice steps.
from array import array
rgba=array("f",[0.0])*(image.size[0]*image.size[1]*4)
image.pixels.foreach_get(rgba)
pixels=rgba[3::4];transparent=sum(a<.5 for a in pixels);opaque=len(pixels)-transparent
if not transparent or not opaque:raise ValueError("No source alpha separation")
# Match native Godot alpha scissor at 0.5. A shader mix works in Cycles
# independently of Blender's viewport blend-method settings.
threshold=nodes.new("ShaderNodeMath");threshold.operation="GREATER_THAN";threshold.inputs[1].default_value=.499999
links.new(eye_tex.outputs["Alpha"],threshold.inputs[0])
mix=nodes.new("ShaderNodeMixShader");clear=nodes.new("ShaderNodeBsdfTransparent")
output=[n for n in nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output]
if len(output)!=1:raise ValueError("Missing eye output")
for link in list(output[0].inputs["Surface"].links):links.remove(link)
links.new(threshold.outputs[0],mix.inputs[0]);links.new(clear.outputs[0],mix.inputs[1]);links.new(eye_bsdf.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],output[0].inputs["Surface"])
eye_bsdf.inputs["Roughness"].default_value=.28
eye_bsdf.inputs["Coat Weight"].default_value=.25
eye_bsdf.inputs["Coat Roughness"].default_value=.12
eye_witness={"embedded_atlas_sha256":eye_hash,"transparent_pixels":transparent,"opaque_pixels":opaque,"alpha_threshold":.5,"geometry_changed":False,"visual_approved":False}
write("eye-alpha-review.json",eye_witness)

if len(rigs)!=1 or len(rigs[0].data.bones)!=163:raise ValueError("Changed fitted source rig")
rig=rigs[0];scene=bpy.context.scene
bpy.context.view_layer.update()
uv=body.data.uv_layers.active
if uv is None:raise ValueError("Missing native atlas")
native_uv={v.index:[] for v in body.data.vertices}
for loop in body.data.loops:native_uv[loop.vertex_index].append(uv.data[loop.index].uv.copy())
mapping={};max_pos=0.;max_uv=0.;ambiguous=[]
for v in body.data.vertices:
    position=body.matrix_world@v.co
    matches=[]
    for _,i,dist in tree.find_range(position,.0002):
        error=max(min(math.hypot(u.x-s[0],u.y-s[1]) for s in src_uv[i]) for u in native_uv[v.index])
        if error<.00002:matches.append((i,dist,error))
    if len(matches)!=1:
        ambiguous.append({"native_vertex":v.index,"source_candidates":[x[0] for x in matches]})
        continue
    i,dist,error=matches[0];mapping[v.index]=i;max_pos=max(max_pos,dist);max_uv=max(max_uv,error)
write("correspondence.json",{"native_vertices":len(body.data.vertices),"mapped":len(mapping),"source_vertices":len(used),"ambiguous":ambiguous[:200],"max_position_error_m":max_pos,"max_uv_error":max_uv,"source_sha256":digest(source/"base.obj"),"control_sha256":PIN})
if ambiguous or set(mapping.values())!=set(used):raise ValueError("Cannot establish exact source-vertex correspondence")
covered=set()
for poly in body.data.polygons:
    ids=[mapping[i] for i in poly.vertices]
    common=set.intersection(*(src_faces[i] for i in ids))
    if len(common)!=1:raise ValueError("Native face does not correspond to unique original face")
    covered.update(common)
if len(covered)!=len(faces):raise ValueError("Missing original UV face coverage")
write("correspondence.json",{"native_vertices":len(body.data.vertices),"mapped":len(mapping),"source_vertices":len(used),"source_faces":len(faces),"covered_faces":len(covered),"max_position_error_m":max_pos,"max_uv_error":max_uv,"source_sha256":digest(source/"base.obj"),"control_sha256":PIN,"uv_correspondence":True})
def checked_pack(name,pin):
    p=assets/name/"original.zip"
    if digest(p)!=pin:raise ValueError("Changed source pack")
    return zipfile.ZipFile(p)
skins=checked_pack("male-skins","1613f1ef3afca53094511d26620ed7cf1d2dedc29ed3d384d60bdebe250698ae")
morphs=checked_pack("nose-morphs","21ab5bbd05ec3f1ccad44ff2d7a679cf8f2d8e8b368f5b7367ba00c7701db906")
skin_meta=json.loads(skins.read("packs/skins02.json"));morph_meta=json.loads(morphs.read("packs/nose01.json"))
original=[v.co.copy() for v in body.data.vertices];inverse=body.matrix_world.to_3x3().inverted()
variants=[]
for id,skin_id,morph_id in (("cast-01","mindfront_aksel_skin",None),("cast-02","toigo_light_skin_male_freckles","elvs_bulbous_nose_1"),("cast-03","onlytheghosts_old_eurasian_male","elvs_nose_widening_1")):
    if skin_meta[skin_id]["license"]!="CC0":raise ValueError("Skin license hold")
    material_name=f"skins/{skin_id}/{skin_id}.mhmat"
    mat_text=skins.read(material_name).decode("utf-8-sig")
    if "AGPL" in mat_text or "CC-BY" in mat_text:raise ValueError("Conflicting embedded license")
    refs={}
    for line in mat_text.splitlines():
        parts=line.strip().split(maxsplit=1)
        if len(parts)==2 and parts[0] in ("diffuseTexture","normalmapTexture"):refs[parts[0]]=str(Path(material_name).parent/parts[1])
    mat=bpy.data.materials.new(id+" sourced skin");mat.use_nodes=True
    nt=mat.node_tree;bsdf=nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value=.55
    bsdf.inputs["Subsurface Weight"].default_value=.08
    image_info={}
    for kind,member in refs.items():
        raw=skins.read(member);p=out/(id+"-"+kind+".png");p.write_bytes(raw)
        im=bpy.data.images.load(str(p));im.pack()
        if max(im.size)>8192 or min(im.size)<256:raise ValueError("Unexpected source texture dimensions")
        tex=nt.nodes.new("ShaderNodeTexImage");tex.image=im
        if kind=="diffuseTexture":nt.links.new(tex.outputs["Color"],bsdf.inputs["Base Color"])
        else:
            im.colorspace_settings.name="Non-Color";normal=nt.nodes.new("ShaderNodeNormalMap");normal.inputs["Strength"].default_value=.45
            nt.links.new(tex.outputs["Color"],normal.inputs["Color"]);nt.links.new(normal.outputs["Normal"],bsdf.inputs["Normal"])
        image_info[kind]={"member":member,"sha256":digest(p),"dimensions":list(im.size)}
    if "diffuseTexture" not in image_info:raise ValueError("No diffuse map")
    body.data.materials.clear();body.data.materials.append(mat)
    for v,p in zip(body.data.vertices,original):v.co=p
    morph_info=None
    if morph_id:
        if morph_meta[morph_id]["license"]!="CC0":raise ValueError("Morph license hold")
        member="targets/nose/"+morph_id+".target";raw=morphs.read(member)
        delta={}
        for line in raw.decode("utf-8-sig").splitlines():
            if not line.strip() or line.lstrip().startswith("#"):continue
            i,x,y,z=line.split();i=int(i);v=Vector((float(x),-float(z),float(y)))*.05
            if i not in points or i in delta or v.length>.020 or points[i].z<1.4 or abs(points[i].x)>.08:raise ValueError("Morph affects non-reviewed facial region")
            delta[i]=v
        if not delta:raise ValueError("Empty morph")
        for v in body.data.vertices:
            if mapping[v.index] in delta:v.co+=inverse@delta[mapping[v.index]]
        morph_info={"member":member,"sha256":hashlib.sha256(raw).hexdigest(),"source_vertices":len(delta),"strength":.5,"max_displacement_m":max(v.length for v in delta.values()),"author":morph_meta[morph_id]["author"]}
    body.data.update();bpy.context.view_layer.update()
    scene.frame_set(1)
    if id=="cast-01":
        scene.render.engine="CYCLES";scene.cycles.samples=24;scene.cycles.use_denoising=True
        scene.render.resolution_x=960;scene.render.resolution_y=720;scene.render.resolution_percentage=100
        scene.world=bpy.data.worlds.new("Neutral review");scene.world.use_nodes=True
        scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.4
        target=Vector((0,0,1.49))
        bpy.ops.object.camera_add(location=(.35,-2.2,1.56));camera=bpy.context.object;scene.camera=camera
        camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler();camera.data.type="ORTHO";camera.data.ortho_scale=.65
        for loc,power in (((-1,-2,2.6),250),((1,1,2.2),180)):
            bpy.ops.object.light_add(type="AREA",location=loc);light=bpy.context.object;light.data.energy=power;light.data.size=1.3
            light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
    for o in bpy.context.scene.objects:
        if o.type=="MESH" and o in {p.custom_shape for p in rig.pose.bones}:o.hide_render=True
    scene.render.filepath=str(out/(id+".png"));bpy.ops.render.render(write_still=True)
    variants.append({"id":id,"skin_source":skin_meta[skin_id],"maps":image_info,"morph":morph_info,"portrait_sha256":digest(out/(id+".png")),"visual_approved":False,"historical_approved":False})
    write("receipt.json",{"control_sha256":PIN,"correspondence_sha256":digest(out/"correspondence.json"),"variants":variants,"publication_approved":False,"new_rig_exported":False,"eye_alpha_witness":eye_witness})
