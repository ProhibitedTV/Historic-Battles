"""Fit existing independent tunic to exact sourced anatomy/idle, not a new body.
No replacement of sealed human or VAT assets; candidate output only.
"""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import blender_panel_tunic as panel
root,out=map(Path,sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=False)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,obj): (out/name).write_text(json.dumps(obj,indent=2)+"\n")
source=root/"rigged-male-base/neutral-rest-candidate.glb"
receipt=json.loads((source.parent/"native-import.json").read_text())
PIN="1ea200852ba9ca9bea09dee29a1245fda8f82756c2703eed5f4c238761f25507"
if digest(source)!=PIN or receipt["rest_candidate"]["output_sha256"]!=PIN:raise ValueError("Changed validated resting derivative")
bpy.ops.wm.read_factory_settings(use_empty=True)
# glTF timestamps become Blender frames at import time. Preserve the sealed
# 30 fps source before any nine-pose clearance survey or export.
bpy.context.scene.render.fps=30;bpy.context.scene.render.fps_base=1
bpy.ops.import_scene.gltf(filepath=str(source))
body=bpy.data.objects["base_male_body"];detail=bpy.data.objects["base_male_body.high-poly"]
rigs=[o for o in bpy.context.scene.objects if o.type=="ARMATURE"]
if len(rigs)!=1 or len(rigs[0].data.bones)!=163:raise ValueError("Wrong sourced rig")
arm=rigs[0];scene=bpy.context.scene
source_meshes=[body,detail]
if sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in source_meshes)!=109064:raise ValueError("Changed native source triangles")
for o in bpy.context.scene.objects:
    if o.type=="MESH" and o not in source_meshes:
        if o not in {p.custom_shape for p in arm.pose.bones}:raise ValueError("Unexpected source mesh")
        o.hide_render=True
if not arm.animation_data or not arm.animation_data.action:raise ValueError("Missing validated resting action")
# The existing panel clearance solver operates in shared local metre coordinates.
# Refuse transformed imports rather than accidentally comparing different spaces.
for o in [body,arm]:
    if max(abs(o.matrix_world[i][j]-Matrix.Identity(4)[i][j]) for i in range(4) for j in range(4))>.0001:
        raise ValueError("Source object transform not in common authored metre frame")
height=receipt["height_m"]
material=bpy.data.materials.new("Illustrative undyed wool candidate");material.use_nodes=True
bsdf=material.node_tree.nodes.get("Principled BSDF")
bsdf.inputs["Base Color"].default_value=(.28,.19,.12,1)
bsdf.inputs["Roughness"].default_value=.88
bsdf.inputs["Sheen Weight"].default_value=.22
trials=[];chosen=None;garment=None
# Measure the actual source in nine evaluated poses, before building any cloth.
# Keep this witness on failed trials as well as accepted ones.
survey={}
for frame in (1,16,31,46,61,76,91,106,121):
    scene.frame_set(frame);bpy.context.view_layer.update()
    mesh=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    coords=[v.co.copy() for v in mesh.vertices]
    bands=[]
    scale=height/1.66589
    for low,high in ((.08,.12),(.12,.16),(.16,.20),(.20,.24),(.24,.28)):
        points=[p for p in coords if low*scale<=abs(p.x)<high*scale and p.z>1.20*scale and p.z<1.58*scale]
        bands.append({'lateral_band_m':[low*scale,high*scale],'samples':len(points),'max_z_m':max((p.z for p in points),default=None),'min_y_m':min((p.y for p in points),default=None),'max_y_m':max((p.y for p in points),default=None)})
    survey[str(frame)]=bands
write('source-shoulder-survey.json',{'source_sha256':PIN,'height_m':height,'poses':survey,'publication_approved':False})
POSES=(1,16,31,46,61,76,91,106,121)
# Actual artifact 15628016470: all six prior candidates failed, with 376–589
# body contacts, chiefly shoulder-neck; local corrections saturated at 45 mm.
# Keep the narrower successful width range, change the authored upper seam and
# neckline geometry instead of weakening collision thresholds or hiding anatomy.
# Each candidate is a separate hypothesis; none is production approved.
# Exact-head trial 15647215540: the first pattern has zero body/self contacts
# and >=13.999 mm neckline clearance in all nine poses. Its 599.702 mm upper
# width alone exceeds the unchanged 589.426 mm scaled gate. Narrow each
# authored half-panel by 6 mm, then rerun the complete fit and width audit.
for ease,opening,reduction,cap,rise,neck,depth in ((.085,.46,.060,.274,.055,.125,.025),(.085,.46,.060,.280,.080,.135,.035),(.085,.46,.060,.280,.105,.145,.045),(.080,.48,.050,.286,.080,.145,.035),(.090,.45,.065,.278,.105,.135,.045),(.080,.48,.065,.278,.065,.145,.055)):
    scene.frame_set(1);bpy.context.view_layer.update()
    garment,pattern=panel.build(body,arm,material,height,ease,True,True,armhole_fraction=opening,upper_reduction=reduction,panel_cap=cap,shoulder_rise=rise,neck_halfwidth=neck,neck_depth_extra=depth)
    original=[v.co.copy() for v in garment.data.vertices]
    rows,history=panel.fit_panel(body,garment,arm,height,original,frames=POSES)
    # Recheck the entire four-second idle at nine poses, not just the first half.
    rows={}
    for frame in (1,16,31,46,61,76,91,106,121):
        scene.frame_set(frame);bpy.context.view_layer.update()
        rows[str(frame)]=panel.measure(body,garment,height)
    width=max(v.co.x for v in garment.data.vertices)-min(v.co.x for v in garment.data.vertices)
    upper=[v.co.x for v in garment.data.vertices if v.co.z>1.20*height/1.66589]
    accepted=panel.valid_fit(rows) and width<=.63*height/1.66589 and max(upper)-min(upper)<=.55*height/1.66589
    trial={"shoulder_rise_m":rise*height/1.66589,"neck_halfwidth_m":neck*height/1.66589,"neck_depth_extra_m":depth*height/1.66589,"armhole_fraction":opening,"upper_reduction":reduction,"panel_cap":cap,"pattern":pattern,"poses":rows,"width_m":width,"upper_width_m":max(upper)-min(upper),"fit_history":history,"accepted":accepted}
    trials.append(trial);write("fit.json",{"source_sha256":PIN,"trials":trials,"visual_approved":False})
    print("NATIVE_SOURCED_WARDROBE_TRIAL",json.dumps({k:v for k,v in trial.items() if k!="fit_history"}),flush=True)
    if accepted:chosen=trial;break
    bpy.data.objects.remove(garment,do_unlink=True);garment=None
if chosen is None:raise ValueError("No sourced-body garment passed existing clearance thresholds")
# The nine-pose fitting survey is followed by a complete export-time audit.
# Do not let an intermediate pose penetrate simply because endpoints clear.
all_frames={}
for frame in range(1,122):
    scene.frame_set(frame);bpy.context.view_layer.update()
    all_frames[str(frame)]=panel.measure(body,garment,height)
write("all-frame-clearance.json",{"source_sha256":PIN,"fps":30,"frames":all_frames,"publication_approved":False})
if not panel.valid_fit(all_frames):raise ValueError("Full idle garment clearance failed")
print("NATIVE_SOURCED_WARDROBE_ALL_FRAMES",len(all_frames),"zero intersections",flush=True)
# A material-only wardrobe palette audition. Identical anatomy, same rig and
# validated pattern, no claim that these are distinct identities or recovered dyes.
scene.frame_set(1);bpy.context.view_layer.update()
bpy.ops.object.select_all(action="DESELECT")
for o in [body,detail,arm,garment]:o.select_set(True)
bpy.context.view_layer.objects.active=arm
scene.render.fps=30;scene.frame_start=1;scene.frame_end=121
variants=[]
for name,color in (("undyed-brown",(.28,.19,.12,1)),("undyed-grey",(.24,.23,.20,1)),("muted-red-study",(.28,.09,.055,1))):
    bsdf.inputs["Base Color"].default_value=color
    p=out/(name+".glb")
    bpy.ops.export_scene.gltf(filepath=str(p),export_format="GLB",use_selection=True,export_animations=True)
    variants.append({"name":name,"sha256":digest(p),"color_linear":list(color),"skin_texture_approved":False,"dye_approved":False})
# No unrelated naked anatomy imagery. Render upper-body clothed framing.
scene.render.engine="CYCLES";scene.cycles.samples=24;scene.cycles.use_denoising=True
scene.render.resolution_x=1280;scene.render.resolution_y=720;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Review world");scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.35
target=Vector((0,0,1.33))
bpy.ops.object.camera_add(location=(2.1,-3.7,1.65));camera=bpy.context.object;scene.camera=camera
camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler();camera.data.type="ORTHO";camera.data.ortho_scale=1.42
for loc,power in (((-2,-3,3),650),((2,1,2.5),400)):
    bpy.ops.object.light_add(type="AREA",location=loc);light=bpy.context.object;light.data.energy=power;light.data.size=2
    light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
for v in variants:
    bsdf.inputs["Base Color"].default_value=v["color_linear"]
    scene.render.filepath=str(out/(v["name"]+".png"));bpy.ops.render.render(write_still=True)
    v["review_sha256"]=digest(out/(v["name"]+".png"))
write("receipt.json",{"source_sha256":PIN,"fit_sha256":digest(out/"fit.json"),"all_frame_clearance_sha256":digest(out/"all-frame-clearance.json"),"variants":variants,"source_triangles":109064,"source_joints":163,"selected":chosen,"material_approved":False,"historical_approved":False,"visual_approved":False,"publication_approved":False})
