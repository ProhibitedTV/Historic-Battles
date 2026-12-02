"""Record exact sealed actor joint poses for integer-frame cloth synchronization.
No motion edits, resampling, cast promotion or local production launch.
"""
import bpy,sys,json,hashlib,struct,math
from pathlib import Path
source,root=map(Path,sys.argv[sys.argv.index('--')+1:])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((root/'simulation.json').read_text())
if not r.get('technical_pass') or not r.get('cache_exported') or sha(source)!=r['sources']['motion']:
    raise ValueError('Accepted exact-source cloth simulation required')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.render.fps=30;scene.render.fps_base=1
bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
rigs=[o for o in scene.objects if o.type=='ARMATURE']
if len(rigs)!=1 or len(rigs[0].data.bones)!=163:raise ValueError('Changed actor rig')
rig=rigs[0];action=rig.animation_data.action
start,end=map(round,action.frame_range)
if end-start!=r['motion_end']-r['motion_start']:raise ValueError('Actor/cloth duration mismatch')
names=[b.name for b in rig.pose.bones];samples=[]
for frame in range(start,end+1):
    scene.frame_set(frame);bpy.context.view_layer.update();row=[]
    for name in names:
        p=(rig.matrix_world@rig.pose.bones[name].matrix).translation
        row.append([p.x,p.z,-p.y])
    samples.append(row)
raw=source.read_bytes();length,_=struct.unpack_from('<II',raw,12);doc=json.loads(raw[20:20+length])
if len(doc.get('animations',[]))!=1:raise ValueError('Expected one exact source animation')
inputs=[doc['accessors'][s['input']] for s in doc['animations'][0]['samplers']]
first=min(a['min'][0] for a in inputs);last=max(a['max'][0] for a in inputs)
if not math.isfinite(first) or not math.isfinite(last) or abs(last-first-(end-start)/30)>1e-6:
    raise ValueError('Unexpected source timestamp range')
out={'source_start_seconds':first,'source_end_seconds':last,'schema':1,'source_sha256':sha(source),'simulation_sha256':sha(root/'simulation.json'),
     'source_frame_start':start,'source_frame_end':end,'fps':30,'bone_names':names,
     'joints_godot_m':samples,'publication_approved':False}
(root/'actor-samples.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
print('CLOTH_ACTOR_SAMPLES',len(samples),len(names),flush=True)
