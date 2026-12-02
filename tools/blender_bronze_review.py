"""Refine the existing sealed domestic vessel, then review the exported GLB itself.
Original materials, no museum photograph or measured ancient alloy.
"""
import bpy,sys,json,hashlib,struct,math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import prop_export_evidence
src,maps,out=map(Path,sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=False)
PIN="a301fe46f7c317079632cdc3cc4c6d03d4ce7b35caa3f9db5e059c7b5d9fa7f9"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if sha(src)!=PIN:raise ValueError("Changed vessel source")
record=json.loads((maps/"maps.json").read_text())
for name,d in record["files"].items():
    if sha(maps/name)!=d:raise ValueError("Changed material map")
bpy.ops.wm.read_factory_settings(use_empty=True)
def load(path):
    before=set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    return [o for o in bpy.context.scene.objects if o not in before and o.type=="MESH"]
parts=load(src)
def triangles(parts):
    total=0
    for o in parts:o.data.calc_loop_triangles();total+=len(o.data.loop_triangles)
    return total
if len(parts)!=4 or triangles(parts)!=9440:raise ValueError("Changed original vessel geometry")
scene=bpy.context.scene
# Matched lighting and a neutral matte support, not a historical scene.
scene.world=bpy.data.worlds.new("Neutral studio");scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.22
target=Vector((.06,0,.04))
for offset,power,size in (((-.45,-.55,.65),34,.32),((.4,.15,.35),18,.18),((-.15,.45,.22),12,.28)):
    bpy.ops.object.light_add(type="AREA",location=target+Vector(offset))
    light=bpy.context.object;light.data.energy=power;light.data.size=size
    light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.mesh.primitive_plane_add(size=2,location=(0,0,.007))
floor=bpy.context.object;floor.name="Neutral review surface"
mat=bpy.data.materials.new("Matte studio");mat.use_nodes=True
bsdf=mat.node_tree.nodes.get("Principled BSDF");bsdf.inputs["Base Color"].default_value=(.08,.075,.065,1);bsdf.inputs["Roughness"].default_value=.86
floor.data.materials.append(mat)
bpy.ops.object.camera_add()
cam=bpy.context.object;scene.camera=cam;cam.data.type="ORTHO"
scene.render.engine="CYCLES";scene.cycles.samples=48;scene.cycles.use_denoising=True
scene.render.resolution_x=1600;scene.render.resolution_y=1200;scene.render.resolution_percentage=100
views=[]
def render(label,loc,center,span):
    cam.location=loc;cam.rotation_euler=(Vector(center)-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.ortho_scale=span
    path=out/(label+".png");scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);views.append({"path":path.name,"sha256":sha(path)})
for tag,loc,tgt,span in (("overall",(.38,-.55,.48),(.07,0,.035),.44),("detail",(.03,-.38,.25),(.015,0,.045),.245)):
    render("baseline-"+tag,loc,tgt,span)
# Reparameterize the existing authored bowl profile in arc length rather
# than projecting straight through near-vertical rim surfaces. Each side
# occupies an overlapping circular UV disc (intentional shared wear map).
# The authored digital profile is not a recovered ancient measurement.
bowl=next(o for o in parts if "Shallow bronze bowl" in o.name)
if bowl.data.uv_layers:raise ValueError("Unexpected original bowl UVs")
profile=[(0,.008),(.053,.008),(.061,.012),(.068,.021),(.100,.032),(.118,.050),(.120,.060),(.117,.064),(.112,.060),(.112,.052),(.094,.036),(.064,.024),(0,.021)]
split=7
dist=[0.]
for a,b in zip(profile,profile[1:]):dist.append(dist[-1]+math.dist(a,b))
radial=[.48*(dist[i]/dist[split] if i<=split else (dist[-1]-dist[i])/(dist[-1]-dist[split])) for i in range(len(profile))]
uv=bowl.data.uv_layers.new(name="Vessel profile arc length")
for loop in bowl.data.loops:
    p=bowl.matrix_world@bowl.data.vertices[loop.vertex_index].co
    r=math.hypot(p.x,p.y)
    i=min(range(len(profile)),key=lambda j:math.dist((r,p.z),profile[j]))
    if math.dist((r,p.z),profile[i])>.0001:raise ValueError("Changed authored profile ring")
    angle=math.atan2(p.y,p.x)
    uv.data[loop.index].uv=(.5+radial[i]*math.cos(angle),.5+radial[i]*math.sin(angle))
# Every triangle must support finite tangents, including both poles.
bowl.data.calc_loop_triangles()
for t in bowl.data.loop_triangles:
    a,b,c=[uv.data[i].uv for i in t.loops]
    if abs((b-a).cross(c-a))<1e-10:raise ValueError("Degenerate bowl UV triangle")
bronze=bpy.data.materials.new("Original in-use bronze PBR");bronze.use_nodes=True
nodes=bronze.node_tree.nodes;links=bronze.node_tree.links;bsdf=nodes.get("Principled BSDF")
def image(name,linear):
    n=nodes.new("ShaderNodeTexImage");n.image=bpy.data.images.load(str((maps/name).resolve()))
    if linear:n.image.colorspace_settings.name="Non-Color"
    n.image.pack();return n
base=image("basecolor.png",False);links.new(base.outputs["Color"],bsdf.inputs["Base Color"])
mr=image("metalrough.png",True);sep=nodes.new("ShaderNodeSeparateColor")
links.new(mr.outputs["Color"],sep.inputs["Color"]);links.new(sep.outputs["Green"],bsdf.inputs["Roughness"]);links.new(sep.outputs["Blue"],bsdf.inputs["Metallic"])
normal=image("normal.png",True);n=nodes.new("ShaderNodeNormalMap");n.inputs["Strength"].default_value=1.0
links.new(normal.outputs["Color"],n.inputs["Color"]);links.new(n.outputs["Normal"],bsdf.inputs["Normal"])
for o in parts:
    if not o.data.uv_layers:raise ValueError("Missing part UV")
    o.data.materials.clear();o.data.materials.append(bronze)
bpy.ops.object.select_all(action="DESELECT")
for o in parts:o.select_set(True)
bpy.context.view_layer.objects.active=bowl
dest=out/"bronze-vessel-photographic.glb"
bpy.ops.export_scene.gltf(filepath=str(dest),export_format="GLB",use_selection=True,export_tangents=True)
raw=dest.read_bytes();length,kind=struct.unpack_from("<II",raw,12)
doc=json.loads(raw[20:20+length])
materials=doc["materials"]
for m in materials:
    p=m["pbrMetallicRoughness"]
    if "baseColorTexture" not in p or "metallicRoughnessTexture" not in p or "normalTexture" not in m:raise ValueError("PBR maps lost during export")
if any("TEXCOORD_0" not in p["attributes"] or "TANGENT" not in p["attributes"] for m in doc["meshes"] for p in m["primitives"]):raise ValueError("UV or tangent lost")
for o in parts:bpy.data.objects.remove(o,do_unlink=True)
reimport=load(dest)
if len(reimport)!=4 or triangles(reimport)!=9440:raise ValueError("Changed exported topology")
export_evidence=prop_export_evidence.inspect(dest,maps,9440)
for tag,loc,tgt,span in (("overall",(.38,-.55,.48),(.07,0,.035),.44),("detail",(.03,-.38,.25),(.015,0,.045),.245)):
    render("exported-"+tag,loc,tgt,span)
(out/"receipt.json").write_text(json.dumps({"source_sha256":PIN,"export_evidence":export_evidence,"glb_sha256":sha(dest),"maps":record,"triangles":9440,"parts":4,"embedded_images":len(doc["images"]),"native_export_reimport":True,"views":views,"historical_approved":False,"visual_approved":False,"publication_approved":False},indent=2)+"\n")
