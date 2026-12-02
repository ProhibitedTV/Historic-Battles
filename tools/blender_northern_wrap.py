"""Independent northern wool upper-body wrap audition on a sealed clothed engineering rig.
Not a reconstruction of the exact Lønne Hede garment or a Cheruscan costume.
No changes to the control's geometry, animations, or existing VAT.
"""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from wrap_envelope import regularize,metrics

src,materials,out=map(Path,sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=False)
PIN="2ec79672f7ea538d05bddb0883a6292392cbbaf4b10d33b36fc00b5dbb59bae5"
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,value):(out/name).write_text(json.dumps(value,indent=2)+"\n")
if digest(src)!=PIN:raise ValueError("Changed engineering fit control")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(src.resolve()))
scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
rigs=[o for o in scene.objects if o.type=="ARMATURE"]
if len(rigs)!=1 or len(rigs[0].data.bones)!=163:raise ValueError("Changed fit-control rig")
control=[bpy.data.objects[n] for n in ("MakeHumanBody","IndependentTwoPanelTunic")]
def surface(obj):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.data;m.calc_loop_triangles()
    v=[ev.matrix_world@p.co for p in m.vertices];t=[tuple(f.vertices) for f in m.loop_triangles]
    return v,t
def tree(obj):
    v,t=surface(obj);return BVHTree.FromPolygons(v,t,all_triangles=True)
surfaces=[tree(o) for o in control]
body,_=surface(control[0]);zmin=min(v.z for v in body);h=max(v.z for v in body)-zmin
if abs(h-1.66589)>.015:raise ValueError("Unexpected fit-control scale")
# A single open rectangular UV grid; the shape is a deliberately conservative
# authored drape audition, not a physical cloth solve or an excavated pattern.
# Outer surfaces are queried only for clearance, not used as topology.
def build(ease):
    nu,nv=80,40;verts=[];faces=[];samples=[];radii_grid=[]
    for j in range(nv+1):
        v=j/nv
        samples.append([]);radii_grid.append([])
        for i in range(nu+1):
            u=i/nu
            angle=.55+u*(math.tau-1.10)
            # Upper shoulder arc and asymmetric hanging ends. Do not bridge
            # the front opening or imply a recovered clasp.
            z=zmin+h*(.835-.23*v)+.018*math.cos(angle)*v
            direction=Vector((math.sin(angle),-math.cos(angle),0))
            center=Vector((0,-.035,z))
            origin=center+direction*h
            radii=[]
            for b in surfaces:
                hit,_,_,_=b.ray_cast(origin,-direction,h)
                if hit is not None:radii.append((hit-center).dot(direction))
            # Continuous authored envelope; outward-only fitting to the
            # existing control, plus smooth folds. No skin-derived mesh.
            authored=.24+.085*math.sin(math.pi*v*.90)+.025*math.cos(angle*2)
            fold=.013*math.sin(u*math.tau*7+v*.7)*(.35+.65*v)
            radius=max(authored,max(radii,default=0.)+ease)+max(0.,fold)
            samples[-1].append((center,direction));radii_grid[-1].append(radius)
    conditioned=regularize(radii_grid)
    witness=metrics(radii_grid,conditioned)
    for row,radii in zip(samples,conditioned):
        for (center,direction),radius in zip(row,radii):verts.append(tuple(center+direction*radius))
    for j in range(nv):
        for i in range(nu):
            a=j*(nu+1)+i;faces.append((a,a+nu+1,a+nu+2,a+1))
    mesh=bpy.data.meshes.new("NorthernOpenWrap");mesh.from_pydata(verts,[],faces);mesh.update()
    if mesh.validate(verbose=False):raise ValueError("Invalid wrap topology")
    obj=bpy.data.objects.new("NorthernOpenWrap",mesh);scene.collection.objects.link(obj)
    uv=mesh.uv_layers.new(name="WovenPanel")
    for poly in mesh.polygons:
        poly.use_smooth=True
        for i in poly.loop_indices:
            k=mesh.loops[i].vertex_index
            uv.data[i].uv=(42*(k%(nu+1))/nu,13*(k//(nu+1))/nv)
    return obj,witness
def measure(obj):
    v,t=surface(obj);cloth=BVHTree.FromPolygons(v,t,all_triangles=True)
    self_hits={(min(a,b),max(a,b)) for a,b in cloth.overlap(cloth) if a!=b and not set(t[a]).intersection(t[b])}
    minimum=min(b.find_nearest(p)[3] for b in surfaces for p in v)
    return {"body_intersections":len(surfaces[0].overlap(cloth)),"underlayer_intersections":len(surfaces[1].overlap(cloth)),"self_intersections":len(self_hits),"minimum_unsigned_clearance_m":minimum,"vertices":len(v),"triangles":len(t)}
trials=[];obj=None
for ease in (.025,.04,.06,.08):
    trial,witness=build(ease);bpy.context.view_layer.update();row=measure(trial);row["ease_m"]=ease;row["envelope"]=witness
    row["technical_pass"]=all(row[k]==0 for k in ("body_intersections","underlayer_intersections","self_intersections")) and row["minimum_unsigned_clearance_m"]>=.009
    trials.append(row);write("fit.json",{"source_sha256":PIN,"trials":trials,"visual_approved":False,"historical_approved":False})
    if row["technical_pass"]:obj=trial;break
    bpy.data.objects.remove(trial,do_unlink=True)
if obj is None:raise ValueError("No wrap cleared the sealed control; fit diagnostics retained")
receipt=json.loads((materials/"receipt.json").read_text())
row=next(r for r in receipt["candidates"] if r["id"]=="wool-striped-shawl")
folder=materials/row["id"]
mat=bpy.data.materials.new("Illustrative striped 2/2 wool");mat.use_nodes=True
nodes=mat.node_tree.nodes;links=mat.node_tree.links;bsdf=nodes.get("Principled BSDF")
bsdf.inputs["Sheen Weight"].default_value=.16
uv=nodes.new("ShaderNodeTexCoord")
# UV repetition is baked into authored UVs for GLB export. It is an
# audition, not a measured historic yarn density.
for name,target in (("albedo.png","Base Color"),("roughness.png","Roughness"),("normal.png","Normal")):
    if digest(folder/name)!=row["files"][name]:raise ValueError("Changed material map")
    tex=nodes.new("ShaderNodeTexImage");tex.image=bpy.data.images.load(str(folder/name))
    if name!="albedo.png":tex.image.colorspace_settings.name="Non-Color"
    links.new(uv.outputs["UV"],tex.inputs["Vector"])
    if name=="normal.png":
        n=nodes.new("ShaderNodeNormalMap");links.new(tex.outputs["Color"],n.inputs["Color"]);links.new(n.outputs["Normal"],bsdf.inputs[target])
    else:links.new(tex.outputs["Color"],bsdf.inputs[target])
obj.data.materials.append(mat)
# Export only the separate wrap, not the engineering character. Static fit
# study: skinning, cloth dynamics and wearer-specific fit are separate gates.
bpy.ops.object.select_all(action="DESELECT");obj.select_set(True);bpy.context.view_layer.objects.active=obj
bpy.ops.export_scene.gltf(filepath=str((out/"northern-wrap.glb").resolve()),export_format="GLB",use_selection=True,export_animations=False)
# Inspect silhouette on the actual clothed control, using no external images.
scene.world=bpy.data.worlds.new("Review world");scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.35
target=Vector((0,-.035,zmin+h*.73))
for offset,power in [((-2,-3,3),350),((2,2,2),270),((0,-1,3),120)]:
    bpy.ops.object.light_add(type="AREA",location=target+Vector(offset))
    light=bpy.context.object;light.data.energy=power;light.data.size=2.5
    light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
scene.render.engine="CYCLES";scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.render.resolution_x=1280;scene.render.resolution_y=720;scene.render.resolution_percentage=100
views=[]
for name,offset in (("front",(.28,-2.6,.12)),("back",(-.36,2.6,.12))):
    bpy.ops.object.camera_add(location=target+Vector(offset));camera=bpy.context.object
    camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type="ORTHO";camera.data.ortho_scale=1.25;scene.camera=camera
    dest=out/(name+".png");scene.render.filepath=str(dest);bpy.ops.render.render(write_still=True);views.append({"path":dest.name,"sha256":digest(dest)})
write("receipt.json",{"source_sha256":PIN,"material_receipt_sha256":digest(materials/"receipt.json"),"glb_sha256":digest(out/"northern-wrap.glb"),"fit":trials[-1],"views":views,"historical_approved":False,"visual_approved":False,"animation_approved":False,"publication_approved":False})
