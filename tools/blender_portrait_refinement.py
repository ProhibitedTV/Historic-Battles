"""Additive portrait material/groom audition; never alter source anatomy or motion."""
import math, random
import bpy
import numpy as np
from mathutils import Vector

def brow_undercoat(body_tree, source_brow, rig):
    """Use actual source brow root/flow positions, not a painted eyebrow stripe."""
    evaluated=source_brow.evaluated_get(bpy.context.evaluated_depsgraph_get())
    vertices=np.asarray([tuple(evaluated.matrix_world@v.co) for v in evaluated.data.vertices])
    if vertices.shape!=(12800,3):raise ValueError('Changed original 640-fibre brow correspondence')
    centers=vertices.reshape(640,5,4,3).mean(axis=2)
    rng=random.Random(904302);points=[];faces=[];root_clearances=[]
    for strand in centers:
        original_root=Vector(strand[0]);direction=Vector(strand[-1]-strand[0])
        length=direction.length
        if not .0005<length<.01:raise ValueError('Unexpected source brow fibre length')
        for _ in range(2):
            proposed=original_root+Vector((rng.uniform(-.00045,.00045),0,rng.uniform(-.0007,.0007)))
            root,normal,_,distance=body_tree.find_nearest(proposed)
            if root is None or distance>.0025 or normal.y>-.3:raise ValueError('Brow undercoat detached from frontal skin')
            flow=direction-normal*direction.dot(normal)
            if flow.length<.0002:raise ValueError('No source brow tangent')
            flow.normalize();extent=length*rng.uniform(.75,1.05);radius=rng.uniform(.000035,.000065)
            start=len(points)
            for j in range(5):
                t=j/4;surface,n,_,d=body_tree.find_nearest(root+flow*extent*t)
                if surface is None or d>.003:raise ValueError('Brow undercoat leaves source skin')
                center=surface+n*(.00012+.00025*math.sin(math.pi*t))
                if j==0:root_clearances.append(float((center-surface).length))
                a=flow.cross(n).normalized();b=flow.cross(a).normalized()
                for k in range(4):
                    angle=math.pi*k/2
                    points.append(tuple(center+radius*(1-.92*t)*(a*math.cos(angle)+b*math.sin(angle))))
            for j in range(4):
                for k in range(4):
                    a=start+j*4+k;b=start+j*4+(k+1)%4
                    faces.extend(((a,b,b+4),(a,b+4,a+4)))
    mesh=bpy.data.meshes.new('Source-flow fine brow undercoat');mesh.from_pydata(points,[],faces);mesh.update()
    if mesh.validate():raise ValueError('Invalid brow undercoat')
    obj=bpy.data.objects.new('Additive brow undercoat candidate',mesh);bpy.context.scene.collection.objects.link(obj)
    material=bpy.data.materials.new('Matte fine brown brow undercoat');material.use_nodes=True
    bsdf=material.node_tree.nodes['Principled BSDF'];bsdf.inputs['Base Color'].default_value=(.024,.014,.008,1)
    bsdf.inputs['Roughness'].default_value=.68;bsdf.inputs['Specular IOR Level'].default_value=.20
    mesh.materials.append(material)
    for face in mesh.polygons:face.use_smooth=True
    group=obj.vertex_groups.new(name='head');group.add(list(range(len(points))),1.,'REPLACE')
    modifier=obj.modifiers.new('Original head skeleton','ARMATURE');modifier.object=rig
    return {'source_fibres_preserved':640,'new_fibres':len(root_clearances),'new_triangles':len(faces),
            'maximum_root_clearance_m':max(root_clearances),'visual_approved':False}

def skin_response(body,rig,material):
    """Illustrative local surface response; keep source diffuse and anatomy intact."""
    eye=rig.data.bones['eye.L'].head_local
    attribute=body.data.attributes.new(name='PortraitSkinRoughness',type='FLOAT',domain='POINT')
    values=[]
    for vertex in body.data.vertices:
        x,y,z=vertex.co
        front=max(0.,min(1.,(-y-.07)/.06))
        nose=math.exp(-(x/.014)**4-((z-(eye.z-.017))/.035)**4)*front
        forehead=math.exp(-(x/.052)**4-((z-(eye.z+.060))/.030)**4)*front
        cheek=math.exp(-((abs(x)-.043)/.024)**2-((z-(eye.z-.034))/.024)**2)*front
        value=max(.42,min(.60,.54-.10*nose-.055*forehead+.045*cheek))
        attribute.data[vertex.index].value=value;values.append(value)
    nodes=material.node_tree.nodes;node=nodes.new('ShaderNodeAttribute');node.attribute_name=attribute.name
    material.node_tree.links.new(node.outputs['Fac'],nodes['Principled BSDF'].inputs['Roughness'])
    nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.28
    return {'policy':'illustrative-local-roughness-v1','range':[min(values),max(values)],
            'source_diffuse_preserved':True,'anatomy_changed':False,'photographic_scan':False}
