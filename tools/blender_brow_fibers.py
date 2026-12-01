"""Separate geometric eyebrows projected onto the actual rest face.
Preserves the independent 9000-strand scalp asset and source eye mesh."""
import math,random
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def build(body,arm):
    mesh=body.data;mesh.calc_loop_triangles()
    tree=BVHTree.FromPolygons([v.co for v in mesh.vertices],[tuple(t.vertices) for t in mesh.loop_triangles],all_triangles=True)
    eye=arm.data.bones["eye.L"].head_local
    rng=random.Random(39297)
    verts=[];faces=[];counts={};max_root=0.0
    def surface(x,z):
        p,n,_,_=tree.ray_cast(Vector((x,-.35,z)),Vector((0,1,0)),.35)
        if p is None or n.y>-.3:raise ValueError("Brow ray missed frontal anatomy")
        return p,n.normalized()
    for side in (-1,1):
        for j in range(320):
            t=(j+rng.random())/320
            dx=-.019+t*.041
            x=side*(abs(eye.x)+dx)
            z=eye.z+.020+.004*math.exp(-((dx+.005)/.015)**2)+rng.uniform(-.0024,.0024)*(1-.65*t)
            p,n=surface(x,z)
            nearest,_,_,error=tree.find_nearest(p)
            if nearest is None or error>.0005:raise ValueError("Brow root off face")
            max_root=max(max_root,error)
            start=len(verts)
            length=rng.uniform(.0022,.0054)*(1-.48*t)
            radius=rng.uniform(.000045,.000095)
            for k in range(5):
                a=k/4
                target_x=x+side*length*a*(.4+.5*t)
                target_z=z+length*a*(.7-.85*t)
                pos,norm=surface(target_x,target_z)
                pos+=norm*(.00012+.0004*math.sin(math.pi*a))
                axis=Vector((side*(.4+.5*t),0,.7-.85*t))
                u=axis.cross(norm).normalized();v=axis.cross(u).normalized()
                for corner in range(4):
                    angle=math.tau*corner/4
                    verts.append(pos+radius*(1-.9*a)*(u*math.cos(angle)+v*math.sin(angle)))
            for k in range(4):
                for corner in range(4):
                    i=start+k*4+corner;next_i=start+k*4+(corner+1)%4
                    faces.append((i,next_i,next_i+4,i+4))
        counts[str(side)]=320
    data=bpy.data.meshes.new("AnatomicalBrowFibers");data.from_pydata(verts,[],faces);data.update()
    if data.validate():raise ValueError("Invalid brow mesh")
    obj=bpy.data.objects.new("AnatomicalBrowFibers",data);bpy.context.collection.objects.link(obj)
    mat=bpy.data.materials.new("Anatomical eyebrow fibers");mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get("Principled BSDF");bsdf.inputs["Base Color"].default_value=(.033,.020,.012,1);bsdf.inputs["Roughness"].default_value=.43
    data.materials.append(mat)
    for poly in data.polygons:poly.use_smooth=True
    group=obj.vertex_groups.new(name="head");group.add(list(range(len(verts))),1.0,"REPLACE")
    obj.parent=arm;mod=obj.modifiers.new("BrowSkin","ARMATURE");mod.object=arm
    return obj,{"fibers":sum(counts.values()),"per_side":counts,"triangles":len(faces)*2,"maximum_root_error_m":max_root,"visual_approved":False}
