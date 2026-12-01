"""Original local pigmentation candidate, based on the inspected pinned anatomical mesh.
Vertex colors multiply the existing skin microdetail; no new UV or topology required."""
import math
def smooth(a,b,x):
    t=max(0.0,min(1.0,(x-a)/(b-a)))
    return t*t*(3-2*t)
def apply(body,arm,height):
    mesh=body.data
    layer=mesh.color_attributes.new(name="FacialPigmentation",type="FLOAT_COLOR",domain="POINT")
    mesh.color_attributes.active_color=layer
    center=arm.data.bones["head"].head_local
    eye=arm.data.bones["eye.L"].head_local
    counts={"scalp":0,"brow":0,"lip":0,"cheek":0}
    for v in mesh.vertices:
        x,y,z=v.co;ax=abs(x)
        front=smooth(.07,.115,-y)
        rear=max(0.0,min(1.0,(y-center.y+.025)/.075))
        hairline=height-.065-.09*rear
        scalp=smooth(hairline-.004,hairline+.006,z)*smooth(-.31,-.12,v.normal.z)
        # Coordinates measured against the commissioned 1.66589m source
        # mesh and native eye centers. Scale vertically with source height.
        dx=ax-abs(eye.x)
        brow_z=eye.z+.020+.004*math.exp(-((dx+.005)/.015)**2)
        brow=front*math.exp(-((z-brow_z)/.0038)**2)*smooth(.026,.018,abs(dx))
        lip_z=eye.z-.067
        lip=front*smooth(.030,.022,ax)*math.exp(-((z-lip_z)/.0085)**4)*smooth(.135,.149,-y)
        cheek=front*math.exp(-((ax-.047)/.017)**2-((z-(eye.z-.039))/.022)**2)*.23
        rgb=[1.0,1.0,1.0]
        for key,weight,tint in (("cheek",cheek,(1.0,.78,.75)),("lip",lip,(.83,.56,.55)),("scalp",scalp,(.12,.085,.055)),("brow",brow,(.29,.20,.14))):
            if weight>.35 if key!="cheek" else weight>.12:counts[key]+=1
            for i in range(3):rgb[i]*=1+(tint[i]-1)*weight
        layer.data[v.index].color=(*rgb,1.0)
    if any(n<8 for n in counts.values()):raise ValueError("Incomplete anatomical pigmentation coverage: "+str(counts))
    mat=mesh.materials[0];mat.use_nodes=True
    node=mat.node_tree.nodes.new("ShaderNodeVertexColor");node.layer_name=layer.name
    mat.node_tree.links.new(node.outputs["Color"],mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
    return {"policy":"anatomically-localized-pigmentation-v2","vertices":len(mesh.vertices),"coverage":counts,"topology_changed":False,"visual_approved":False}
