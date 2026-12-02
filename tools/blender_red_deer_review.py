"""Native isolated red deer review; original source mesh only, no inferred rig."""
import bpy,sys,hashlib,json,math
from pathlib import Path
from mathutils import Vector
root=Path(sys.argv[sys.argv.index("--")+1]);p=root/"red-deer-stag.glb";receipt=json.loads((root/"receipt.json").read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if digest(p)!=receipt["sha256"]:raise ValueError("Changed source")
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p));bpy.context.view_layer.update()
rigs=[o for o in bpy.context.scene.objects if o.type=="ARMATURE"]
helpers={b.custom_shape for r in rigs for b in r.pose.bones if b.custom_shape is not None}
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH" and o not in helpers]
for o in helpers:o.hide_render=True
pts=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
if not pts or not all(math.isfinite(v) for p in pts for v in p):raise ValueError("Invalid native geometry")
lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)])
tri=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes)
if tri!=receipt["triangles"]:raise ValueError("Native triangle count changed")
centre=(lo+hi)*.5;extent=max(hi-lo)
if not .5<extent<4:raise ValueError("Unexpected animal extent")
scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.samples=24;scene.cycles.use_denoising=True
scene.render.resolution_x=1280;scene.render.resolution_y=720;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Neutral review");scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.4
bpy.ops.object.camera_add();camera=bpy.context.object;scene.camera=camera;camera.data.type="ORTHO";camera.data.ortho_scale=extent*1.95
for offset,power in (((-2,-3,4),300),((3,1,2),180)):
    bpy.ops.object.light_add(type="AREA",location=centre+Vector(offset)*extent);light=bpy.context.object;light.data.energy=power*extent**2;light.data.size=extent*2
    light.rotation_euler=(centre-light.location).to_track_quat("-Z","Y").to_euler()
stills={}
for i,offset in enumerate(((3,-4,1.4),(-3,4,1.4)),1):
    camera.location=centre+Vector(offset)*extent;camera.rotation_euler=(centre-camera.location).to_track_quat("-Z","Y").to_euler()
    dest=root/f"review-{i}.png";scene.render.filepath=str(dest);bpy.ops.render.render(write_still=True);stills[dest.name]=digest(dest)
(root/"native-review.json").write_text(json.dumps({"source_sha256":receipt["sha256"],"triangles":tri,"bounds_m":[list(lo),list(hi)],"source_rigs":len(rigs),"images":[{"name":i.name,"size":list(i.size)} for i in bpy.data.images if i.size[0]>0],"review_frames":stills,"locomotion_approved":False,"anatomy_approved":False,"visual_approved":False,"publication_approved":False},indent=2)+"\n")
