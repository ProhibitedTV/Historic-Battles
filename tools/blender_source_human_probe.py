"""Native Blender import of a sealed sourced male anatomy candidate.
No procedural geometry, no automatic historical or artistic approval.
"""
import bpy,sys,json,math,hashlib
from pathlib import Path
root=Path(sys.argv[sys.argv.index("--")+1])
source=root/"male-base.glb"
receipt=json.loads((root/"receipt.json").read_text())
digest=hashlib.sha256(source.read_bytes()).hexdigest()
if digest!=receipt["sha256"]:raise ValueError("Changed source")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source))
bpy.context.view_layer.update()
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
rigs=[o for o in bpy.context.scene.objects if o.type=="ARMATURE"]
if len(rigs)!=1 or len(rigs[0].data.bones)!=163 or len(meshes)!=2:raise ValueError("Wrong native anatomy inventory")
points=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
lo=[min(v[i] for v in points) for i in range(3)];hi=[max(v[i] for v in points) for i in range(3)]
if not all(math.isfinite(x) for x in lo+hi):raise ValueError("Non-finite geometry")
height=hi[2]-lo[2]
if abs(height-1.79)>.025 or abs(lo[2])>.02:raise ValueError("Unexpected source scale or footing")
triangles=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in meshes)
if triangles!=109064:raise ValueError("Native geometry changed")
bones={b.name for b in rigs[0].data.bones}
weights=[]
for o in meshes:
    groups={g.index:g.name for g in o.vertex_groups}
    count=0;bad=0;maximum=0.0
    for v in o.data.vertices:
        values=[g.weight for g in v.groups if groups.get(g.group) in bones and g.weight>0]
        if values:
            count+=1;maximum=max(maximum,abs(sum(values)-1.0))
            if abs(sum(values)-1)>0.01:bad+=1
    weights.append({"mesh":o.name,"vertices":len(o.data.vertices),"weighted":count,"non_unit_weights":bad,"max_weight_sum_error":maximum,"armature_modifier":any(m.type=="ARMATURE" and m.object==rigs[0] for m in o.modifiers)})
if not any(w["weighted"]>1000 and w["armature_modifier"] for w in weights):raise ValueError("No skinned body")
report={"source_sha256":digest,"blender":bpy.app.version_string,"height_m":height,"ground_m":lo[2],"bounds_m":[lo,hi],"triangles":triangles,"bones":163,"meshes":weights,"actions":len(bpy.data.actions),"image_count":len(bpy.data.images),"rig_native_imported":True,"animation_approved":False,"material_approved":False,"historical_approved":False,"publication_approved":False}
(root/"native-import.json").write_text(json.dumps(report,indent=2)+"\n")
print("NATIVE_SOURCED_MALE",json.dumps(report))
