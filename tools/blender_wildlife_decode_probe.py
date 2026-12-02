"""Native Blender decode audit for all six source-derived wildlife LODs."""
import bpy,sys,json,hashlib,math
from pathlib import Path
root=Path(sys.argv[sys.argv.index("--")+1])
for species in ("roe-deer","red-fox"):
    for lod in range(3):
        folder=root/species/f"lod{lod}";p=folder/"decoded.glb"
        receipt=json.loads((folder/"receipt.json").read_text())
        if hashlib.sha256(p.read_bytes()).hexdigest()!=receipt["decoded_sha256"]:raise ValueError("Changed derivative")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(p))
        bpy.context.view_layer.update()
        meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
        rigs=[o for o in bpy.context.scene.objects if o.type=="ARMATURE"]
        if len(rigs)!=1 or len(rigs[0].data.bones)!=receipt["joints"]:raise ValueError("Changed rig")
        tris=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in meshes)
        if tris!=receipt["triangles"]:raise ValueError("Changed triangles")
        images=[{"name":im.name,"size":list(im.size)} for im in bpy.data.images if im.size[0]>0 and im.size[1]>0]
        if len(images)<3:raise ValueError("Missing decoded photographic texture slots")
        actions=sorted(a.name for a in bpy.data.actions)
        if not all(any(n==a or n in a for a in actions) for n in receipt["actions"]):raise ValueError("Missing imported animation")
        if species=="red-fox" and any("graze" in a.lower() for a in actions):raise ValueError("Inappropriate animation retained")
        pts=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
        bounds=[[fn(v[i] for v in pts) for i in range(3)] for fn in (min,max)]
        if not all(math.isfinite(x) for v in bounds for x in v):raise ValueError("Nonfinite anatomy")
        report={"decoded_sha256":receipt["decoded_sha256"],"blender":bpy.app.version_string,"triangles":tris,"bones":len(rigs[0].data.bones),"images":images,"actions":actions,"bounds_m":bounds,"native_imported":True,"anatomy_approved":False,"terrain_contact_approved":False,"locomotion_approved":False,"visual_approved":False,"publication_approved":False}
        (folder/"native-import.json").write_text(json.dumps(report,indent=2)+"\n")
        print("NATIVE_WILDLIFE_IMPORT",json.dumps(report),flush=True)
