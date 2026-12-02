"""Native Blender decode audit for all six source-derived wildlife LODs."""
import bpy,sys,json,hashlib,math,struct
from mathutils import Vector
from pathlib import Path
root=Path(sys.argv[sys.argv.index("--")+1])
for species in ("roe-deer","red-fox"):
    for lod in range(3):
        folder=root/species/f"lod{lod}";p=folder/"decoded.glb"
        receipt=json.loads((folder/"receipt.json").read_text())
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=receipt["decoded_sha256"]:raise ValueError("Changed derivative")
        gltf=json.loads(raw[20:20+struct.unpack_from("<I",raw,12)[0]])
        joint_names={gltf["nodes"][i]["name"] for i in gltf["skins"][0]["joints"]}
        source_mesh_names={n["name"] for n in gltf["nodes"] if "mesh" in n}
        helpers={n["name"] for i,n in enumerate(gltf["nodes"]) if i not in gltf["skins"][0]["joints"] and "mesh" not in n and n.get("children")}
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(p))
        bpy.context.view_layer.update()
        meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
        rigs=[o for o in bpy.context.scene.objects if o.type=="ARMATURE"]
        inventory={"meshes":[{"name":o.name,"triangles":sum(len(f.vertices)-2 for f in o.data.polygons)} for o in meshes],
                   "rigs":[{"name":o.name,"bones":sorted(b.name for b in o.data.bones)} for o in rigs]}
        (folder/"native-inventory.json").write_text(json.dumps(inventory,indent=2)+"\n")
        print("NATIVE_WILDLIFE_INVENTORY",species,lod,json.dumps(inventory),flush=True)
        if len(rigs)!=1 or len(joint_names)!=receipt["joints"]:raise ValueError("Changed rig")
        actual={b.name for b in rigs[0].data.bones}
        if not joint_names<=actual or not actual-joint_names<=helpers:raise ValueError("Changed source joint identity")
        shapes={b.custom_shape for b in rigs[0].pose.bones if b.custom_shape is not None}
        source_meshes=[m for m in meshes if m.name in source_mesh_names]
        extras=[m for m in meshes if m not in source_meshes]
        if len(source_meshes)!=len(source_mesh_names) or any(m not in shapes or any(x.type=="ARMATURE" for x in m.modifiers) for m in extras):raise ValueError("Unexpected non-source geometry")
        for m in extras:m.hide_render=True
        meshes=source_meshes
        if not all(any(x.type=="ARMATURE" and x.object==rigs[0] for x in m.modifiers) for m in meshes):raise ValueError("Unbound source mesh")
        tris=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in meshes)
        if tris!=receipt["triangles"]:raise ValueError("Changed triangles")
        used={n.image for m in meshes for mat in m.data.materials if mat and mat.use_nodes for n in mat.node_tree.nodes if n.type=="TEX_IMAGE" and n.image}
        images=[{"name":im.name,"size":list(im.size)} for im in sorted(used,key=lambda x:x.name)]
        if sorted(tuple(x["size"]) for x in images)!=sorted((x["width"],x["height"]) for x in receipt["textures"]):raise ValueError("Missing or changed decoded material texture inventory")
        actions=sorted(a.name for a in bpy.data.actions)
        if not all(any(n==a or n in a for a in actions) for n in receipt["actions"]):raise ValueError("Missing imported animation")
        if species=="red-fox" and any("graze" in a.lower() for a in actions):raise ValueError("Inappropriate animation retained")
        pts=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
        bounds=[[fn(v[i] for v in pts) for i in range(3)] for fn in (min,max)]
        if not all(math.isfinite(x) for v in bounds for x in v):raise ValueError("Nonfinite anatomy")
        report={"decoded_sha256":receipt["decoded_sha256"],"blender":bpy.app.version_string,"triangles":tris,"bones":len(actual),"source_joint_count":len(joint_names),"importer_helpers":sorted(actual-joint_names),"excluded_display_helpers":[m.name for m in extras],"images":images,"actions":actions,"bounds_m":bounds,"native_imported":True,"anatomy_approved":False,"terrain_contact_approved":False,"locomotion_approved":False,"visual_approved":False,"publication_approved":False}
        if lod==0:
            # Render the original skinned animal, not an invented substitute.
            # Camera and lights are scaled to measured native bounds; this is an
            # isolated material/shape audition, not a terrain or locomotion approval.
            scene=bpy.context.scene
            centre=Vector([(bounds[0][i]+bounds[1][i])/2 for i in range(3)])
            extent=max(bounds[1][i]-bounds[0][i] for i in range(3))
            if extent<=0:raise ValueError("Degenerate animal")
            for im in range(2):
                if im==0:
                    bpy.ops.object.camera_add()
                    camera=bpy.context.object;scene.camera=camera;camera.data.type="ORTHO";camera.data.ortho_scale=extent*1.35
                    scene.render.engine="CYCLES";scene.cycles.samples=16;scene.cycles.use_denoising=True
                    scene.render.resolution_x=960;scene.render.resolution_y=540;scene.render.resolution_percentage=100
                    scene.world=bpy.data.worlds.new("Neutral review");scene.world.use_nodes=True
                    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=.35
                    for offset,power in (((-2,-3,4),1000),((3,1,2),600)):
                        bpy.ops.object.light_add(type="AREA",location=centre+Vector(offset)*extent)
                        light=bpy.context.object;light.data.energy=power*extent**2;light.data.shape="DISK";light.data.size=extent*2
                        light.rotation_euler=(centre-light.location).to_track_quat("-Z","Y").to_euler()
                camera.location=centre+Vector((3,-4,1.5) if im==0 else (-3,4,1.3))*extent
                camera.rotation_euler=(centre-camera.location).to_track_quat("-Z","Y").to_euler()
                scene.render.filepath=str(folder/f"review-{im+1}.png")
                bpy.ops.render.render(write_still=True)
            report["review_frames"]={f"review-{i}.png":hashlib.sha256((folder/f"review-{i}.png").read_bytes()).hexdigest() for i in (1,2)}
        (folder/"native-import.json").write_text(json.dumps(report,indent=2)+"\n")
        print("NATIVE_WILDLIFE_IMPORT",json.dumps(report),flush=True)
