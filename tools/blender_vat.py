"""Blender evaluated fixed-topology sample exporter for generic ambient animation.
Run with Blender Python, e.g. blender -b --python-exit-code 1 --python ... -- ...
No automatic animation generation, historical staging or production approval.
"""
import argparse,sys,math,json
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import vat,studio,produce

def axis(v):
    # Blender Z-up right-handed to Godot Y-up right-handed.
    return (float(v.x),float(v.z),float(-v.y))

def sample_object(obj,frame):
    scene=bpy.context.scene
    scene.frame_set(frame);bpy.context.view_layer.update()
    evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=evaluated.to_mesh(preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get())
    try:
        mesh.calc_loop_triangles()
        matrix=evaluated.matrix_world.copy()
        normal_matrix=matrix.to_3x3().inverted().transposed()
        if matrix.to_3x3().determinant()<=0:raise ValueError("Negative or singular object transform")
        topology=[];positions=[];normals=[];uvs=[];colors=[]
        layer=mesh.uv_layers.active
        for triangle in mesh.loop_triangles:
            # Independent corners preserve UV seams, hard normals and material boundaries.
            # Reverse Blender CCW indices for Godot clockwise front-face convention.
            for loop_index in (triangle.loops[0],triangle.loops[2],triangle.loops[1]):
                loop=mesh.loops[loop_index]
                topology.append((int(loop.vertex_index),int(triangle.material_index)))
                positions.append(axis(matrix@mesh.vertices[loop.vertex_index].co))
                normals.append(axis((normal_matrix@mesh.corner_normals[loop_index].vector).normalized()))
                uv=layer.data[loop_index].uv if layer else Vector((0,0))
                uvs.append((float(uv.x),1.0-float(uv.y)))
                mat=mesh.materials[triangle.material_index] if triangle.material_index<len(mesh.materials) else None
                color=mat.diffuse_color if mat else (.45,.45,.45,1)
                colors.append(tuple(max(0.0,min(1.0,float(x))) for x in color))
        return topology,positions,normals,uvs,colors
    finally:evaluated.to_mesh_clear()

def sample_parts(objects,frame):
    topology=[];positions=[];normals=[];uvs=[];colors=[]
    for index,obj in enumerate(objects):
        t,p,n,u,c=sample_object(obj,frame)
        topology.extend((index,*item) for item in t)
        positions.extend(p);normals.extend(n);uvs.extend(u);colors.extend(c)
    return topology,positions,normals,uvs,colors

def export_parts(objects,out,start,end,fps,max_triangles,reduce=False):
    if not objects or len({obj.name for obj in objects})!=len(objects):raise ValueError("Expected unique mesh parts")
    if not 2<=end-start<=240 or not 1<=fps<=60 or not 1<=max_triangles<=2700:raise ValueError("Invalid clip range or triangle cap")
    scene=bpy.context.scene;scene.render.fps=fps;scene.render.fps_base=1.0
    scene.frame_set(start)
    if reduce:
        counts=[]
        for obj in objects:
            if obj.data.shape_keys:raise ValueError("Review shape-key reduction separately")
            obj.data.calc_loop_triangles()
            counts.append(len(obj.data.loop_triangles))
        total=sum(counts)
        if total>max_triangles:
            for obj,count in zip(objects,counts):
                decimate=obj.modifiers.new("VAT technical rest reduction","DECIMATE")
                decimate.ratio=max(.001,min(1.0,max_triangles/total*.94))
                obj.modifiers.move(len(obj.modifiers)-1,0)
    base=sample_parts(objects,start);topology,positions,normals,uvs,colors=base
    if len(topology)%3 or not 1<=len(topology)//3<=max_triangles:raise ValueError("Evaluated triangle budget exceeded")
    frames=[]
    for frame in range(start,end+1):
        current=sample_parts(objects,frame)
        if current[0]!=topology or current[3]!=uvs or current[4]!=colors:raise ValueError("Topology, material or UV changed during sampling")
        frames.append({"positions":current[1],"normals":current[2]})
    data={"vertices":positions,"normals":normals,"uvs":uvs,"colors":colors,"indices":list(range(len(positions))),"fps":fps,"frames":frames}
    compact,compaction=vat.compact_samples(data,topology)
    report=vat.bake(compact,out)
    if report["triangles"]!=compaction["triangles"]:raise ValueError("Compaction changed triangle count")
    midpoint=frames[len(frames)//2]["positions"]
    moved=sum(math.dist(a,b)>.001 for a,b in zip(positions,midpoint))
    parts=[]
    for index,obj in enumerate(objects):
        corners=[i for i,row in enumerate(topology) if row[0]==index]
        parts.append({"object":obj.name,"triangles":len(corners)//3,"moved_corners":sum(math.dist(positions[i],midpoint[i])>.001 for i in corners)})
    receipt={"status":"technical-sampled-asset","object":objects[0].name,"parts":parts,"blender":bpy.app.version_string,"clip_frames":[start,end],"fps":fps,"triangles":report["triangles"],"corner_vertices":len(positions),"unique_vertices":report["width"],"compaction":compaction,"texture_bytes":report["texture_bytes"],"midpoint_moved_corners":moved,"uvs_preserved":True,"corner_normals_preserved":True,"material_scope":"linear diffuse color only; no PBR texture bake","vat_sha256":studio.digest(out/"vat.json"),"publication_approved":False}
    produce.write_json(out/"blender-sampling.json",receipt);return receipt

def export(obj,out,start,end,fps,max_triangles,reduce=False):
    return export_parts([obj],out,start,end,fps,max_triangles,reduce)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True);p.add_argument("--mesh",required=True,action="append");p.add_argument("--out",type=Path,required=True)
    p.add_argument("--start",type=int,required=True);p.add_argument("--end",type=int,required=True);p.add_argument("--fps",type=int,default=30);p.add_argument("--max-triangles",type=int,default=1200);p.add_argument("--reduce",action="store_true")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if a.source.suffix.lower()==".blend":
        bpy.ops.wm.open_mainfile(filepath=str(a.source.resolve()))
    elif a.source.suffix.lower() in {".glb",".gltf"}:
        bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
        bpy.ops.import_scene.gltf(filepath=str(a.source.resolve()))
    else:raise ValueError("Expected existing .blend or glTF")
    objects=[bpy.data.objects.get(name) for name in a.mesh]
    if any(obj is None or obj.type!="MESH" for obj in objects):raise ValueError("Exact mesh names required")
    receipt=export_parts(objects,a.out.resolve(),a.start,a.end,a.fps,a.max_triangles,a.reduce)
    receipt["source_sha256"]=studio.digest(a.source);produce.write_json(a.out/"blender-sampling.json",receipt)
    print("NATIVE_BLENDER_VAT",json.dumps(receipt),flush=True)
if __name__=="__main__":main()
