"""Original, nonfunctional digital props for historical visual review.
No scanned museum geometry, no weapon construction, no automatic promotion.
All dimensions are screen-scale hypotheses, not measurements of recovered standards.
"""
import bpy, math, json, sys, hashlib
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/"battles/rome/009-teutoburg-forest/research/period-prop-evidence.json"
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def mat(name,color,metal,rough):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Metallic"].default_value=metal;p.inputs["Roughness"].default_value=rough
    # Subtle original surface response, not an inferred recovered alloy/patina.
    if metal>.5:
        nodes=m.node_tree.nodes;links=m.node_tree.links
        noise=nodes.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=155;noise.inputs["Detail"].default_value=3
        ramp=nodes.new("ShaderNodeMapRange");ramp.inputs["To Min"].default_value=max(.25,rough-.04);ramp.inputs["To Max"].default_value=min(.85,rough+.20)
        links.new(noise.outputs["Fac"],ramp.inputs["Value"]);links.new(ramp.outputs["Result"],p.inputs["Roughness"])
        bump=nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.14;bump.inputs["Distance"].default_value=.0005
        links.new(noise.outputs["Fac"],bump.inputs["Height"]);links.new(bump.outputs["Normal"],p.inputs["Normal"])
    return m
def mesh(name,v,f,m):
    data=bpy.data.meshes.new(name);data.from_pydata(v,[],f);data.update()
    if data.validate(verbose=False):raise ValueError("Invalid mesh: "+name)
    obj=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(obj)
    obj.data.materials.append(m)
    for p in data.polygons:p.use_smooth=True
    return obj
def ellipsoid(name,center,scale,m,rotation=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,location=center)
    o=bpy.context.object;o.name=name;o.scale=scale
    if rotation:o.rotation_euler=rotation
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(m)
    for p in o.data.polygons:p.use_smooth=True
    return o
def between(name,a,b,r,m,r2=None):
    a,b=Vector(a),Vector(b);d=b-a
    bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=r,radius2=r if r2 is None else r2,depth=d.length,location=(a+b)/2)
    o=bpy.context.object;o.name=name;o.rotation_euler=d.to_track_quat("Z","Y").to_euler();o.data.materials.append(m)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o
def feather(name,start,end,width,thick,m,arch=0.0):
    a,b=Vector(start),Vector(end);direction=(b-a).normalized()
    normal=Vector((0,-1,0))
    side=direction.cross(normal).normalized()
    if side.length<.1:raise ValueError("Degenerate feather axis")
    verts=[];faces=[];rings=12;sides=12
    for j in range(rings+1):
        t=j/rings
        center=a.lerp(b,t)+normal*(arch*math.sin(math.pi*t))
        envelope=max(.018,math.sin(math.pi*(.04+.95*t))**.65)
        for k in range(sides):
            theta=2*math.pi*k/sides
            verts.append(tuple(center+side*(width*envelope*math.cos(theta))+normal*(thick*envelope*math.sin(theta))))
    for j in range(rings):
        for k in range(sides):
            l=(k+1)%sides
            faces.append((j*sides+k,j*sides+l,(j+1)*sides+l,(j+1)*sides+k))
    faces.extend([tuple(range(sides-1,-1,-1)),tuple(rings*sides+k for k in range(sides))])
    return mesh(name,verts,faces,m)
def lathe(name,profile,m,n=128):
    # Bottom and inner basin each terminate in a single pole, not a hole
    # or a ring of coincident vertices. The wall is one closed surface.
    if profile[0][0]!=0 or profile[-1][0]!=0 or any(r<=0 for r,z in profile[1:-1]):
        raise ValueError("Invalid radial vessel profile")
    v=[];rings=[];f=[]
    for r,z in profile:
        start=len(v)
        if r==0:v.append((0,0,z));rings.append([start])
        else:
            v.extend((r*math.cos(2*math.pi*k/n),r*math.sin(2*math.pi*k/n),z) for k in range(n))
            rings.append(list(range(start,start+n)))
    for a,b in zip(rings,rings[1:]):
        for k in range(n):
            l=(k+1)%n
            if len(a)==1:f.append((a[0],b[l],b[k]))
            elif len(b)==1:f.append((a[k],a[l],b[0]))
            else:f.append((a[k],a[l],b[l],b[k]))
    return mesh(name,v,f,m)
def init():
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    return mat("Illustrative warm metal",(.36,.235,.115),.92,.34),mat("Illustrative darker metal",(.22,.145,.075),.9,.4),mat("Plain wood candidate",(.12,.062,.032),0,.72)
def aquila(m,shadow,wood):
    between("Blunt display shaft",(0,0,0),(0,0,1.88),.021,wood)
    between("Plain collar",(0,0,1.85),(0,0,1.96),.035,m)
    ellipsoid("Eagle torso",(0,0,2.065),(.058,.052,.113),m)
    ellipsoid("Raised neck",(0,-.006,2.155),(.042,.039,.061),m)
    ellipsoid("Turned head",(.019,-.012,2.202),(.044,.033,.035),m)
    feather("Curved beak",(.04,-.012,2.211),(.078,-.018,2.185),.017,.012,m,.003)
    ellipsoid("Eye recess",(.025,-.039,2.208),(.008,.003,.006),shadow)
    for side in (-1,1):
        ellipsoid("Shoulder",(.062*side,0,2.10),(.071,.032,.056),m,(0,-side*.4,0))
        for j in range(9):
            t=j/8
            feather("Layered primary feather",(.04*side,-.007,2.12-.025*t),((.26-.065*t)*side,.012,2.27-.185*t),.015,.008,m,.013)
        for j in range(8):
            t=j/7
            feather("Wing covert",(.045*side,-.021,2.135-.034*t),((.15-.025*t)*side,-.023,2.18-.107*t),.011,.006,m,.005)
    for j in range(7):
        t=(j-3)/3
        feather("Tail feather",(.025*t,.025,2.03),(.065*t,.035,1.972),.009,.004,m,.004)
    for row in range(6):
        z=2.00+.023*row
        for j in range(9):
            t=(j-4)/4;x=t*.044
            y=-.052*math.sqrt(max(.05,1-(x/.06)**2))*math.sqrt(max(.15,1-((z-2.065)/.115)**2))
            feather("Overlapping body relief",(x,y,z+.014),(x,y-.003,z-.011),.0065,.0025,m,.002)
    for side in (-1,1):
        between("Sculpted foot",(.026*side,0,1.995),(.026*side,-.012,1.954),.011,m)
    between("Plain eagle support",(-.063,0,1.95),(.063,0,1.95),.018,m)
def signum(m,shadow,wood):
    between("Blunt display shaft",(0,0,0),(0,0,2.03),.020,wood)
    for z in (1.45,1.64,1.83):
        # Disk count is an explicit artistic hypothesis, not recovered insignia.
        between("Plain disk",(0,.012,z),(0,-.012,z),.063,m)
        ellipsoid("Raised disk boss",(0,-.017,z),(.036,.009,.036),m)
        between("Disk attachment",(0,.018,z),(0,.029,z),.024,shadow)
    ellipsoid("Rounded terminal",(0,0,2.04),(.028,.028,.041),m)
def vessel(m,shadow,wood):
    profile=[(0,.008),(.053,.008),(.061,.012),(.068,.021),(.100,.032),(.118,.050),(.120,.060),(.117,.064),(.112,.060),(.112,.052),(.094,.036),(.064,.024),(0,.021)]
    bowl=lathe("Shallow bronze bowl",profile,m)
    # Rounded display handle, deliberately simplified from ornate comparator.
    ellipsoid("Integral rounded handle",(.181,0,.052),(.075,.020,.010),m)
    ellipsoid("Rounded handle end",(.244,0,.052),(.023,.025,.012),m)
    ellipsoid("Handle transition",(.122,0,.051),(.022,.032,.012),m)
def camera_at(loc,target,scale):
    bpy.ops.object.camera_add(location=loc)
    cam=bpy.context.object;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type="ORTHO";cam.data.ortho_scale=scale
    bpy.context.scene.camera=cam
def lighting(target,scale):
    scene=bpy.context.scene
    if scene.world is None:scene.world=bpy.data.worlds.new('Review environment')
    scene.world.color=(.16,.16,.16)
    for loc,power,size in [((-2,-3,4),850,3),((3,0,3),600,2),((0,3,4),1000,2)]:
        bpy.ops.object.light_add(type="AREA",location=Vector(target)+Vector(loc)*scale)
        o=bpy.context.object;o.data.energy=power*scale*scale;o.data.shape="DISK";o.data.size=size*scale
        o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
    scene.render.engine="CYCLES";scene.cycles.samples=32
    scene.cycles.use_denoising=True
    scene.render.resolution_x=1280;scene.render.resolution_y=720;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
def main():
    out=Path(sys.argv[sys.argv.index("--")+1]).resolve();out.mkdir(parents=True,exist_ok=False)
    e=json.loads(EVIDENCE.read_text());records=[]
    builds={"aquila-study":aquila,"signum-study":signum,"bronze-vessel-study":vessel}
    for order in e["assets"]:
        name=order["id"];materials=init();builds[name](*materials)
        parts=[o for o in bpy.context.scene.objects if o.type=="MESH"]
        if not parts:raise ValueError("Empty prop")
        bpy.ops.object.select_all(action="DESELECT")
        for o in parts:o.select_set(True)
        bpy.context.view_layer.objects.active=parts[0]
        path=out/(name+".glb")
        bpy.ops.export_scene.gltf(filepath=str(path),export_format="GLB",use_selection=True)
        count=0
        for o in parts:o.data.calc_loop_triangles();count+=len(o.data.loop_triangles)
        if count<=100 or count>250000:raise ValueError("Unexpected mesh budget")
        target=(0,0,1.9) if name!="bronze-vessel-study" else (.055,0,.035)
        scale=.7 if name!="bronze-vessel-study" else .16
        lighting(target,scale)
        views=[]
        cameras=[((.45,-1.4,2.23),(0,0,2.09),.80),((1.5,-3.5,2.4),(0,0,1.14),4.65)] if name=="aquila-study" else [((.40,-1.2,2.05),(0,0,1.77),.75),((1.5,-3.5,2.4),(0,0,1.05),4.30)] if name=="signum-study" else [((.35,-.6,.42),(.07,0,.035),.42),((-.2,.42,.55),(.07,0,.035),.43)]
        for i,(loc,tgt,span) in enumerate(cameras):
            camera_at(loc,tgt,span)
            image=out/f"{name}-{i+1}.png";bpy.context.scene.render.filepath=str(image)
            bpy.ops.render.render(write_still=True);views.append({"path":image.name,"sha256":digest(image)})
        records.append({"id":name,"source_ids":order["sources"],"glb":path.name,"sha256":digest(path),"triangles":count,"mesh_parts":len(parts),"views":views,"historical_approved":False,"visual_approved":False,"publication_approved":False})
        (out/"receipt.json").write_text(json.dumps({"evidence_sha256":digest(EVIDENCE),"blender":bpy.app.version_string,"assets":records,"publication_approved":False},indent=2)+"\n")
if __name__=="__main__":main()
