"""Matched native comparison of existing authored ceramic jar and refined surface.
No new historical identification or exact ancient dimensions claimed.
"""
import bpy,bmesh,math,hashlib,json,struct,sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import prop_export_evidence
root,maps,out=map(Path,sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=False)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
    b=p.read_bytes();return hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
source=root/"jar_lod0.obj"
if blob(source)!="027cd07faa55044108a42179ebc741b92c5e2fad":raise ValueError("Changed original jar")
meta=json.loads((root/"candidate.json").read_text())
if meta["reference"]["object_id"]!="179BHS89[325]<871>":raise ValueError("Changed reference")
record=json.loads((maps/"maps.json").read_text())
for name,d in record["files"].items():
    if sha(maps/name)!=d:raise ValueError("Changed map")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def make(name,v,f):
    m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update()
    if m.validate(verbose=False):raise ValueError("Invalid geometry")
    bm=bmesh.new();bm.from_mesh(m)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if any(not e.is_manifold for e in bm.edges) or bm.calc_volume(signed=True)<=0:raise ValueError("Jar not outward closed manifold")
    bm.to_mesh(m);bm.free();m.update()
    o=bpy.data.objects.new(name,m);scene.collection.objects.link(o)
    for p in m.polygons:p.use_smooth=True
    return o
verts=[];faces=[]
for line in source.read_text().splitlines():
    words=line.split()
    if not words:continue
    if words[0]=="v":
        x,y,z=map(float,words[1:]);verts.append((x,-z,y))
    if words[0]=="f":faces.append(tuple(int(i)-1 for i in words[1:]))
if len(verts)!=1666 or len(faces)!=3328:raise ValueError("Changed original inventory")
old=make("Sealed illustrative jar",verts,faces)
base=bpy.data.materials.new("Uniform clay control");base.use_nodes=True
bsdf=base.node_tree.nodes.get("Principled BSDF");bsdf.inputs["Base Color"].default_value=(.10,.095,.09,1);bsdf.inputs["Roughness"].default_value=.82
old.data.materials.append(base)
scene.world=bpy.data.worlds.new("Review environment");scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
target=Vector((0,0,.06))
for offset,power,size in (((-.25,-.35,.35),9,.18),((.30,.15,.22),5,.12),((0,.25,.35),7,.22)):
    bpy.ops.object.light_add(type="AREA",location=target+Vector(offset))
    l=bpy.context.object;l.data.energy=power;l.data.size=size;l.rotation_euler=(target-l.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.mesh.primitive_plane_add(size=1,location=(0,0,-.0001))
floor=bpy.context.object
fm=bpy.data.materials.new("Neutral matte support");fm.use_nodes=True
fm.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(.12,.105,.085,1)
floor.data.materials.append(fm)
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.type="ORTHO"
scene.render.engine="CYCLES";scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.render.resolution_x=1600;scene.render.resolution_y=1200;scene.render.resolution_percentage=100
views=[]
def render(label,loc,tgt,span):
    cam.location=loc;cam.rotation_euler=(Vector(tgt)-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.ortho_scale=span
    p=out/(label+".png");scene.render.filepath=str(p);bpy.ops.render.render(write_still=True);views.append({"path":p.name,"sha256":sha(p)})
cameras=(("overall",(.23,-.32,.24),(0,0,.055),.19),("rim",(.08,-.22,.25),(0,0,.092),.13))
for tag,loc,tgt,span in cameras:render("baseline-"+tag,loc,tgt,span)
bpy.data.objects.remove(old,do_unlink=True)
# Reuse authored profile; densify in radius/height, rounding corners
# with two bounded Chaikin passes. No copied excavation geometry.
profile=[(0.,0.)]+[tuple(x) for x in meta["profile_m"]]+[(0.,.009)]
orig=profile[:]
for _ in range(2):
    q=[profile[0]]
    for a,b in zip(profile,profile[1:]):
        q.extend((tuple(.75*x+.25*y for x,y in zip(a,b)),tuple(.25*x+.75*y for x,y in zip(a,b))))
    q.append(profile[-1]);profile=q
# keep the base and inner floor planar; rounding is original art.
# Fine radial variation deliberately small relative to authored wall.
N=128;v=[];f=[];rings=[];uvs=[];arc=[0.]
for a,b in zip(profile,profile[1:]):arc.append(arc[-1]+math.dist(a,b))
for k,(r,z) in enumerate(profile):
    rings.append([])
    if r<1e-9:
        rings[-1].append(len(v));v.append((0,0,z));uvs.append((0,arc[k]/arc[-1]))
        continue
    for j in range(N):
        theta=math.tau*j/N
        shift=min(.00028,r*.015)*(math.sin(3*theta+.4)+.35*math.sin(9*theta+z*100))/1.35
        rings[-1].append(len(v));v.append(((r+shift)*math.cos(theta),(r+shift)*math.sin(theta),z));uvs.append((j/N,arc[k]/arc[-1]))
for a,b in zip(rings,rings[1:]):
    for j in range(N):
        l=(j+1)%N
        if len(a)==1:f.append((a[0],b[l],b[j]))
        elif len(b)==1:f.append((a[j],a[l],b[0]))
        else:f.extend(((a[j],a[l],b[l]),(a[j],b[l],b[j])))
jar=make("Refined illustrative greyware",v,f)
# bmesh does not change vertex order in this normal-only operation.
uv=jar.data.uv_layers.new(name="Arc-length pottery UV")
for poly in jar.data.polygons:
    loops=list(poly.loop_indices);ids=[jar.data.loops[i].vertex_index for i in loops]
    values=[list(uvs[i]) for i in ids]
    nonpole=[j for j,i in enumerate(ids) if math.hypot(v[i][0],v[i][1])>1e-9]
    if max(values[j][0] for j in nonpole)-min(values[j][0] for j in nonpole)>.5:
        for j in nonpole:
            if values[j][0]<.5:values[j][0]+=1
    for j in set(range(len(ids)))-set(nonpole):values[j][0]=sum(values[k][0] for k in nonpole)/len(nonpole)
    for i,q in zip(loops,values):uv.data[i].uv=q
jar.data.calc_loop_triangles()
for t in jar.data.loop_triangles:
    a,b,c=[uv.data[i].uv for i in t.loops]
    if abs((b-a).cross(c-a))<1e-12:raise ValueError("Degenerate refined UV")
bpy.context.view_layer.update()
dims=jar.dimensions.copy()
if abs(dims.z-.110)>.002 or abs(max(dims.x,dims.y)-.135)>.002:raise ValueError("Refinement left original scale envelope")
clay=bpy.data.materials.new("Original unglazed greyware");clay.use_nodes=True
nodes=clay.node_tree.nodes;links=clay.node_tree.links;bsdf=nodes.get("Principled BSDF")
def tex(name,linear):
    t=nodes.new("ShaderNodeTexImage");t.image=bpy.data.images.load(str((maps/name).resolve()))
    if linear:t.image.colorspace_settings.name="Non-Color"
    t.image.pack();return t
links.new(tex("basecolor.png",False).outputs["Color"],bsdf.inputs["Base Color"])
sep=nodes.new("ShaderNodeSeparateColor");links.new(tex("metalrough.png",True).outputs["Color"],sep.inputs["Color"])
links.new(sep.outputs["Green"],bsdf.inputs["Roughness"]);links.new(sep.outputs["Blue"],bsdf.inputs["Metallic"])
normal=nodes.new("ShaderNodeNormalMap");links.new(tex("normal.png",True).outputs["Color"],normal.inputs["Color"]);links.new(normal.outputs["Normal"],bsdf.inputs["Normal"])
jar.data.materials.append(clay)
bpy.ops.object.select_all(action="DESELECT");jar.select_set(True);bpy.context.view_layer.objects.active=jar
dest=out/"ceramic-photographic.glb"
bpy.ops.export_scene.gltf(filepath=str(dest),export_format="GLB",use_selection=True,export_tangents=True)
raw=dest.read_bytes();length,kind=struct.unpack_from("<II",raw,12);doc=json.loads(raw[20:20+length])
for m in doc["materials"]:
    p=m["pbrMetallicRoughness"]
    if "baseColorTexture" not in p or "metallicRoughnessTexture" not in p or "normalTexture" not in m:raise ValueError("Lost PBR maps")
if any("TEXCOORD_0" not in p["attributes"] or "TANGENT" not in p["attributes"] for m in doc["meshes"] for p in m["primitives"]):raise ValueError("Lost UV or tangent")
count=len(jar.data.loop_triangles);bpy.data.objects.remove(jar,do_unlink=True)
before=set(scene.objects);bpy.ops.import_scene.gltf(filepath=str(dest));new=[o for o in scene.objects if o not in before and o.type=="MESH"]
if len(new)!=1:raise ValueError("Unexpected GLB inventory")
new[0].data.calc_loop_triangles()
if len(new[0].data.loop_triangles)!=count:raise ValueError("Lost triangles")
export_evidence=prop_export_evidence.inspect(dest,maps,count)
for tag,loc,tgt,span in cameras:render("exported-"+tag,loc,tgt,span)
(out/"receipt.json").write_text(json.dumps({"source_sha256":sha(source),"source_blob":blob(source),"reference":meta["reference"],"source_triangles":3328,"candidate_triangles":count,"dimensions_m":list(dims),"export_evidence":export_evidence,"glb_sha256":sha(dest),"maps":record,"views":views,"historical_approved":False,"visual_approved":False,"publication_approved":False},indent=2)+"\n")
