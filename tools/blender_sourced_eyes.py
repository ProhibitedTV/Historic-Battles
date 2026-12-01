"""Source-matched high-poly eyes for the unmodified MakeHuman base.
An independent full-detail comparison, not a reviewed gaze or facial performance.
"""
import math,json,hashlib
from pathlib import Path
import bpy
from mathutils import Vector
def build(source,arm,ground,height):
    receipt=json.loads((source/"eyes.json").read_text())
    if receipt["license"]!="CC0-1.0" or any(hashlib.sha256((source/n).read_bytes()).hexdigest()!=h for n,h in receipt["files"].items()):raise ValueError("Eye source mismatch")
    points=[];uvs=[];faces=[]
    for line in (source/"high-poly.obj").read_text().splitlines():
        row=line.split()
        if not row:continue
        if row[0]=="v":
            x,y,z=map(float,row[1:4]);points.append(Vector((x*.1,-z*.1,y*.1-ground)))
        elif row[0]=="vt":uvs.append(tuple(map(float,row[1:3])))
        elif row[0]=="f":faces.append([tuple(int(n)-1 for n in x.split("/")[:2]) for x in row[1:]])
    if not points or not faces or any(p.z<height*.87 or p.z>height for p in points):raise ValueError("Eye source outside head")
    mesh=bpy.data.meshes.new("SourceHighPolyEyes");mesh.from_pydata(points,[],[[v for v,_ in f] for f in faces]);mesh.update()
    if mesh.validate():raise ValueError("Eye topology invalid")
    obj=bpy.data.objects.new("SourceHighPolyEyes",mesh);bpy.context.collection.objects.link(obj)
    uv=mesh.uv_layers.new(name="EyeUV")
    for poly,face in zip(mesh.polygons,faces):
        poly.use_smooth=True
        for loop,(_,i) in zip(poly.loop_indices,face):uv.data[loop].uv=uvs[i]
    groups={name:obj.vertex_groups.new(name=name) for name in ("eye.L","eye.R")}
    centers={name:arm.data.bones[name].head_local for name in groups}
    assigned={name:[] for name in groups}
    for i,p in enumerate(points):
        name=min(centers,key=lambda n:(p-centers[n]).length_squared)
        if (p-centers[name]).length>.045:raise ValueError("Eye vertex too far from authored socket bone")
        groups[name].add([i],1.0,"REPLACE");assigned[name].append(p)
    bounds={}
    for name,rows in assigned.items():
        if len(rows)<100:raise ValueError("Incomplete bilateral eye mesh")
        size=[max(p[i] for p in rows)-min(p[i] for p in rows) for i in range(3)]
        if not all(.012<=v<=.045 for v in size):raise ValueError("Unexpected eyeball dimensions")
        bounds[name]={"vertices":len(rows),"size_m":size}
    obj.parent=arm;modifier=obj.modifiers.new("EyeSkin","ARMATURE");modifier.object=arm
    mat=bpy.data.materials.new("Sourced brown eye candidate");mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get("Principled BSDF");bsdf.inputs["Roughness"].default_value=.24
    bsdf.inputs["Coat Weight"].default_value=.25;bsdf.inputs["Coat Roughness"].default_value=.12
    image=bpy.data.images.load(str(source/"brown_eye.png"));image.pack()
    node=mat.node_tree.nodes.new("ShaderNodeTexImage");node.image=image
    mat.node_tree.links.new(node.outputs["Color"],bsdf.inputs["Base Color"])
    mesh.materials.append(mat)
    return obj,{"source":receipt,"sockets":bounds,"faces":len(faces),"visual_approved":False}
