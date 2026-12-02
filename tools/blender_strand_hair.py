"""Original scalp-rooted geometric short hair study; not a historical hairstyle claim."""
import math,random,bisect
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scalp_hairline import boundary,edge_factor

def build(body,arm,height):
    rng=random.Random(701832)
    mesh=body.data
    mesh.calc_loop_triangles()
    # The source faces forward along -Y. Keep the front hairline high, allow a
    # lower rear/side hairline. Sample actual source scalp triangles by area.
    center=arm.data.bones["head"].head_local
    candidates=[];cumulative=[];area=0.0;weighted_area=0.0
    for tri in mesh.loop_triangles:
        pts=[mesh.vertices[i].co.copy() for i in tri.vertices]
        c=sum(pts,Vector())/3
        margins=[p.z-boundary(p.x-center.x,p.y-center.y,height) for p in pts]
        if min(margins)<0 or tri.normal.z<-.28:continue
        if max(abs(p.x) for p in pts)>.12 or max(p.z for p in pts)>height+.002:continue
        if tri.area<=1e-10:continue
        area+=tri.area
        # Prefer crown/front coverage, where the native close-up exposed scalp.
        frontal=max(0.0,min(1.0,(center.y-c.y+.035)/.085))
        crown=max(0.0,min(1.0,(c.z-(height-.09))/.09))
        edge=edge_factor(c.z-boundary(c.x-center.x,c.y-center.y,height))
        weighted_area+=tri.area*(1.0+.85*frontal+.45*crown)*(.45+.55*edge)
        cumulative.append(weighted_area);candidates.append((pts,tri.normal.copy()))
    if area<.005 or len(candidates)<20:raise ValueError("Insufficient sampled scalp")
    tree=BVHTree.FromPolygons([v.co for v in mesh.vertices],[tuple(t.vertices) for t in mesh.loop_triangles],all_triangles=True)
    verts=[];faces=[];material_ids=[];max_root=0.0;min_z=height;max_z=0.0
    strands=9000;segments=7;sides=4
    front_roots=0;max_lift=0.0;edge_roots=0;minimum_margin=math.inf
    for strand in range(strands):
        pts,normal=candidates[min(len(candidates)-1,bisect.bisect_left(cumulative,weighted_area*(strand+rng.random())/strands))]
        # Nonlinear boundary can cross a triangle interior even when its
        # corners are accepted. Check each barycentric sample explicitly.
        for retry in range(32):
            a=math.sqrt(rng.random());b=rng.random()
            root=pts[0]*(1-a)+pts[1]*(a*(1-b))+pts[2]*(a*b)
            margin=root.z-boundary(root.x-center.x,root.y-center.y,height)
            if margin>=0:break
        else:raise ValueError("Unable to sample within irregular scalp envelope")
        minimum_margin=min(minimum_margin,margin)
        edge=edge_factor(margin)
        if margin<.012:edge_roots+=1
        nearest,_,_,distance=tree.find_nearest(root)
        if nearest is None or distance>.0005:raise ValueError("Hair root off scalp: "+str((tuple(root),distance)))
        max_root=max(max_root,distance)
        normal=normal.normalized()
        # Continuous asymmetric sweep across the old exposed center part.
        # Shorter, lower-profile frontal strands keep coverage at the hairline.
        frontal=max(0.0,min(1.0,(center.y-root.y+.035)/.085))
        if frontal>.5:front_roots+=1
        direction=Vector((.38+.18*math.sin(root.y*24),.82-.38*frontal,-.18))
        direction+=Vector((rng.uniform(-.24,.24),rng.uniform(-.18,.18),rng.uniform(-.12,.12)))
        tangent=direction-normal*direction.dot(normal)
        if tangent.length<.001:tangent=normal.cross(Vector((1,0,0)))
        tangent.normalize()
        side=normal.cross(tangent).normalized()
        length=rng.uniform(.026,.054)*(1-.22*frontal);lift=rng.uniform(.004,.012)*(1-.25*frontal)
        length*=.58+.42*edge
        lift*=.52+.48*edge
        radius=rng.uniform(.000095,.000185)*(.68+.32*edge);curl=rng.uniform(-.0025,.0025)
        max_lift=max(max_lift,lift)
        path=[]
        for j in range(segments+1):
            t=j/segments
            p=root+normal*(.0004+lift*math.sin(t*math.pi*.72))+tangent*(length*t)+side*(curl*math.sin(t*math.pi))
            # Keep each sampled center outside the source scalp, including
            # curved tips near the head silhouette.
            point,n,_,dist=tree.find_nearest(p)
            if point is not None:
                # Conform to the scalp curvature rather than letting a flat
                # tangent accumulate into the frizzy silhouette seen in CI.
                clearance=.0004+lift*math.sin(t*math.pi*.85)
                signed=(p-point).dot(n)
                if signed<.0003 or signed>clearance:p=point+n*clearance
                # Keep the frontal tips inside the authored scalp envelope.
                hairline=boundary(point.x-center.x,point.y-center.y,height)
                if point.z<hairline and frontal>.5:
                    p=path[-1]+normal*.0001 if path else root+normal*.0004
            path.append(p);min_z=min(min_z,p.z);max_z=max(max_z,p.z)
        start=len(verts)
        for j,p in enumerate(path):
            axis=(path[min(j+1,segments)]-path[max(j-1,0)]).normalized()
            u=axis.cross(normal)
            if u.length<.001:u=axis.cross(side)
            u.normalize();v=axis.cross(u).normalized()
            r=radius*(1-.78*(j/segments)**2)
            for k in range(sides):
                angle=math.tau*k/sides
                verts.append(p+r*(u*math.cos(angle)+v*math.sin(angle)))
        shade=rng.choices((0,1,2,3),(38,42,17,3))[0]
        for j in range(segments):
            for k in range(sides):
                i=start+j*sides+k;n=start+j*sides+(k+1)%sides
                faces.append((i,n,n+sides,i+sides));material_ids.append(shade)
    if min_z<height-.23 or max_z>height+.085 or max_root>.0005:raise ValueError("Hair envelope exceeds scalp study bounds")
    data=bpy.data.meshes.new("ScalpRootedStrandHair");data.from_pydata(verts,[],faces);data.update()
    if data.validate():raise ValueError("Invalid strand mesh")
    obj=bpy.data.objects.new("ScalpRootedStrandHair",data);bpy.context.collection.objects.link(obj)
    for i,color in enumerate(((.018,.011,.007),(.033,.020,.012),(.052,.031,.017),(.078,.048,.026))):
        mat=bpy.data.materials.new("Strand hair fiber "+str(i));mat.use_nodes=True
        bsdf=mat.node_tree.nodes.get("Principled BSDF");bsdf.inputs["Base Color"].default_value=(*color,1);bsdf.inputs["Roughness"].default_value=.39
        data.materials.append(mat)
    for poly,i in zip(data.polygons,material_ids):poly.material_index=i;poly.use_smooth=True
    group=obj.vertex_groups.new(name="head");group.add(list(range(len(verts))),1.0,"REPLACE")
    obj.parent=arm;mod=obj.modifiers.new("HairSkin","ARMATURE");mod.object=arm
    return obj,{"strands":strands,"segments":segments,"sides":sides,"triangles":len(faces)*2,"scalp_area_m2":area,"maximum_root_error_m":max_root,"height_range_m":[min_z,max_z],"materials":4,"bone":"head","groom_policy":"irregular-tapered-hairline-v5","edge_roots":edge_roots,"minimum_root_boundary_margin_m":minimum_margin,"frontal_roots":front_roots,"maximum_authored_lift_m":max_lift,"visual_approved":False}
