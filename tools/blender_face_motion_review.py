"""Native close-up motion on the sealed AttentiveGlance character.
Preserve the original 9,000 strands, add a small scalp-conforming edge
transition, and reuse checked skin/eye assets. No production promotion.
"""
import bpy,sys,json,hashlib,struct,math,random
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
args=sys.argv[sys.argv.index("--")+1:]
source,out=map(Path,args[:2]);out.mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(Path(__file__).resolve().parent))
from blender_portrait_refinement import brow_undercoat,skin_response
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
PIN="125c17cd76ddf4caf77de580cc7731cba7a108b7ae493d237d211fc5d5d51375"
probe=len(args)==4 and args[3]=="probe"
if len(args) not in (3,4) or len(args)==4 and not probe or sha(source)!=PIN:raise ValueError("Changed exact glance source")
raw=source.read_bytes();length=struct.unpack_from("<I",raw,12)[0]
doc=json.loads(raw[20:20+length]);binary=raw[28+length:]
def array(index):
    a=doc["accessors"][index];v=doc["bufferViews"][a["bufferView"]]
    if a["componentType"]!=5126 or a["type"]!="VEC3" or v.get("byteStride",12)!=12:raise ValueError("Unexpected source POSITION layout")
    return np.frombuffer(binary,dtype="<f4",count=a["count"]*3,offset=v.get("byteOffset",0)+a.get("byteOffset",0)).reshape(-1,3)
mesh=next(m for m in doc["meshes"] if m["name"]=="ScalpRootedStrandHair")
strands=np.concatenate([array(p["attributes"]["POSITION"]).reshape(-1,8,4,3).mean(axis=2) for p in mesh["primitives"]])
if strands.shape!=(9000,8,3):raise ValueError("Unexpected original strand inventory")
roots=strands[:,0];front=[]
for x in np.arange(-.060,.061,.008):
    ids=np.where((np.abs(roots[:,0]-x)<.004)&(roots[:,2]>.075))[0]
    if len(ids)>12:
        limit=np.quantile(roots[ids,1],.08)
        front.extend(i for i in ids if roots[i,1]<=limit)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.render.fps=30;scene.render.fps_base=1
bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
rigs=[o for o in scene.objects if o.type=="ARMATURE"]
if len(rigs)!=1 or len(rigs[0].data.bones)!=163:raise ValueError("Changed rig")
rig=rigs[0];body=bpy.data.objects["MakeHumanBody"]
if len(body.data.vertices)!=14517:raise ValueError("Changed body correspondence")
def geometry_digest(obj):
    return hashlib.sha256(np.asarray([tuple(v.co) for v in obj.data.vertices],dtype='<f4').tobytes()).hexdigest()
preserved_names=("MakeHumanBody","SourceHighPolyEyes","ScalpRootedStrandHair","AnatomicalBrowFibers")
preserved_geometry={name:geometry_digest(bpy.data.objects[name]) for name in preserved_names}

# Existing CC0 cast-02 diffuse, selected after the cast-01 eye-area
# discoloration was visible in actual moving footage. Do not mix the
# previous identity's normal texture into this separate candidate.
diffuse=Path(args[2])
if sha(diffuse)!="32d33fab52bda1b6bc8cd134bb34f2980a77d2b51c9f048e8ea00c861b4da604":
    raise ValueError("Changed reviewed cast-02 diffuse")
skin=bpy.data.materials.new("Verified cast-02 freckled skin");skin.use_nodes=True
nt=skin.node_tree;bsdf=nt.nodes.get("Principled BSDF")
bsdf.inputs["Roughness"].default_value=.53
bsdf.inputs["Subsurface Weight"].default_value=.075
bsdf.inputs["Subsurface Scale"].default_value=.004
tex=nt.nodes.new("ShaderNodeTexImage");tex.image=bpy.data.images.load(str(diffuse.resolve()))
nt.links.new(tex.outputs["Color"],bsdf.inputs["Base Color"])
# Fine neutral procedural skin relief, not claimed as a scanned normal.
coordnode=nt.nodes.new("ShaderNodeTexCoord")
noise=nt.nodes.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=1800;noise.inputs["Detail"].default_value=2
nt.links.new(coordnode.outputs["Object"],noise.inputs["Vector"])
bump=nt.nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.22;bump.inputs["Distance"].default_value=.00012
nt.links.new(noise.outputs["Fac"],bump.inputs["Height"]);nt.links.new(bump.outputs["Normal"],bsdf.inputs["Normal"])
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
# Work in the original bind/rest space and skin the new edge fibres only
# to the existing head bone. Do not move or delete any existing strand.
rig.data.pose_position="REST";bpy.context.view_layer.update()
verts=[body.matrix_world@v.co for v in body.data.vertices]
body.data.calc_loop_triangles()
faces=[tuple(t.vertices) for t in body.data.loop_triangles]
tree=BVHTree.FromPolygons(verts,faces,all_triangles=True)
source_brow=bpy.data.objects["AnatomicalBrowFibers"]
brow_refinement=brow_undercoat(tree,source_brow,rig)
skin_refinement=skin_response(body,rig,skin)
def coord(v):return Vector((float(v[0]),-float(v[2]),float(v[1])))
rng=random.Random(9042);positions=[];triangles=[];root_errors=[];rejections=0
# Two distinct fine edge fibres per original front root. Alternate
# offset directions and widths to break up the straight hairline.
for index in [i for i in sorted(set(front)) for _ in range(2)]:
    root=coord(roots[index]);nearest,normal,_,dist=tree.find_nearest(root)
    if dist>.004 or normal.y>-.20:rejections+=1;continue
    down=Vector((0,0,-1));tangent=(down-normal*down.dot(normal)).normalized()
    across=normal.cross(tangent).normalized()
    proposed=nearest+tangent*rng.uniform(.001,.010)+across*rng.uniform(-.0025,.0025)
    p,n,_,d=tree.find_nearest(proposed)
    if d>.004 or n.y>-.20 or p.z<1.588:rejections+=1;continue
    origin=p+n*.00012
    flow=coord(strands[index,1])-root
    flow=(flow-n*flow.dot(n)).normalized()
    if flow.length<.9:rejections+=1;continue
    extent=rng.uniform(.004,.012);radius=rng.uniform(.000020,.000042)
    centers=[]
    for j in range(6):
        t=j/5
        q,qn,_,qd=tree.find_nearest(p+flow*extent*t)
        if qd>.006:break
        centers.append(q+qn*(.00012+.0008*math.sin(math.pi*t/2)))
    if len(centers)!=6:rejections+=1;continue
    # Verify all generated centerline samples remain outside the scalp.
    if any((c-tree.find_nearest(c)[0]).dot(tree.find_nearest(c)[1])<.00009 for c in centers):
        rejections+=1;continue
    base=len(positions)
    for j,c in enumerate(centers):
        direction=(centers[min(j+1,5)]-centers[max(0,j-1)]).normalized()
        a=direction.cross(n).normalized();b=direction.cross(a).normalized()
        width=radius*(1-.88*j/5)
        for k in range(4):
            theta=math.pi*k/2;positions.append(tuple(c+(a*math.cos(theta)+b*math.sin(theta))*width))
    for j in range(5):
        for k in range(4):
            a=base+4*j+k;b=base+4*j+(k+1)%4
            triangles.extend(((a,b,b+4),(a,b+4,a+4)))
    root_errors.append(float((origin-tree.find_nearest(origin)[0]).length))
if len(root_errors)<30:raise ValueError("Insufficient scalp-supported edge fibres")
hair=bpy.data.meshes.new("Fine transition fibres");hair.from_pydata(positions,[],triangles);hair.update()
obj=bpy.data.objects.new("Fine scalp hairline transition",hair);scene.collection.objects.link(obj)
mat=bpy.data.materials.new("Fine brown edge fibres");mat.use_nodes=True
bsdf=mat.node_tree.nodes.get("Principled BSDF");bsdf.inputs["Base Color"].default_value=(.032,.019,.011,1);bsdf.inputs["Roughness"].default_value=.64
hair.materials.append(mat)
for p in hair.polygons:p.use_smooth=True
group=obj.vertex_groups.new(name="head");group.add(list(range(len(positions))),1.,"REPLACE")
arm=obj.modifiers.new("Exact existing head rig","ARMATURE");arm.object=rig
# Use actual sourced eyebrow geometry and soften its specular response.
for m in bpy.data.materials:
    if "Anatomical eyebrow fibers" in m.name:
        b=m.node_tree.nodes.get("Principled BSDF")
        if b:
            b.inputs["Roughness"].default_value=.65
            b.inputs["Base Color"].default_value=(.018,.011,.007,1)
            b.inputs["Specular IOR Level"].default_value=.24
# Preserve every original brow and scalp strand. Reduce the overly
# reflective hair response observed in the 57-frame control.
for m in bpy.data.materials:
    if m.name.startswith("Strand hair fiber"):
        b=m.node_tree.nodes.get("Principled BSDF")
        if b:
            b.inputs["Roughness"].default_value=.70
            b.inputs["Specular IOR Level"].default_value=.18
if any(geometry_digest(bpy.data.objects[name])!=digest for name,digest in preserved_geometry.items()):
    raise ValueError("Portrait refinement changed original source geometry")
rig.data.pose_position="POSE";bpy.context.view_layer.update()
# Head-only review: crop the retired collar out rather than misrepresent
# this shot as a new clothed performance. The separate panel owns drape.
for o in scene.objects:
    if o.name.startswith("IndependentTwoPanelTunic"):o.hide_render=True
scene.world=bpy.data.worlds.new("Diffuse daylight portrait");scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.12
target=Vector((0,-.04,1.550))
for offset,power,size in (((-.6,-1.1,.65),62,.9),((.7,-.5,.25),6,1.0),((.3,.7,.5),12,.8)):
    bpy.ops.object.light_add(type="AREA",location=target+Vector(offset));light=bpy.context.object;light.data.energy=power;light.data.size=size
    light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.object.camera_add(location=target+Vector((.11,-.74,.04)));cam=bpy.context.object
cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.type="PERSP";cam.data.lens=95;cam.data.sensor_width=36;scene.camera=cam
scene.render.engine="CYCLES";scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.render.resolution_x=720;scene.render.resolution_y=720
scene.view_settings.view_transform="AgX";scene.view_settings.exposure=-.3;scene.render.resolution_percentage=100
frames=out/"frames";frames.mkdir()
report={"source_sha256":PIN,"original_strands":9000,"new_edge_fibres":len(root_errors),"max_root_clearance_m":max(root_errors),"rejected_proposals":rejections,"joints":163,"reviewed_skin":True,"skin_id":"cast-02","diffuse_sha256":sha(diffuse),"microrelief":"procedural candidate","head_only_review":True,"visual_approved":False,"historical_approved":False,"publication_approved":False,"frames":[]}
report.update({"probe_only":probe,"brow_undercoat":brow_refinement,"skin_surface_response":skin_refinement,
               "camera":{"projection":"perspective","lens_mm":95,"sensor_width_mm":36},"source_anatomy_changed":False,"preserved_mesh_geometry_sha256":preserved_geometry})
def save():(out/"portrait.json").write_text(json.dumps(report,indent=2)+"\n")
save()
selected=[1,85,169] if probe else list(range(1,170,3))
for index,frame in enumerate(selected):
    scene.frame_set(frame);bpy.context.view_layer.update()
    dest=frames/f"frame-{index:04d}.png";scene.render.filepath=str(dest);bpy.ops.render.render(write_still=True)
    report["frames"].append({"source_frame":frame,"sha256":sha(dest)});save()
print("NATIVE_FACE_MOTION",len(report["frames"]),len(root_errors),flush=True)
