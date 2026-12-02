"""Independent sculptural audition of the exact reviewed bronze PBR candidate.
Keep source bytes and production geometry unchanged; no invented ornament.
"""
import bpy, bmesh, sys, json, math, hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
import prop_export_evidence

source,maps,out=map(Path,sys.argv[sys.argv.index('--')+1:])
out.mkdir(parents=True,exist_ok=False)
PIN='d15f93db2458cd1f7389a5702273777b69dbf7ac57c857b566305669b88f563e'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if sha(source)!=PIN:raise ValueError('Changed reviewed bronze source')
prop_export_evidence.inspect(source,maps,9440)
bpy.ops.wm.read_factory_settings(use_empty=True)
def load(path):
    before=set(bpy.context.scene.objects);bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    return [o for o in bpy.context.scene.objects if o not in before and o.type=='MESH']
parts=load(source)
if len(parts)!=4:raise ValueError('Changed original parts')
metal=parts[0].data.materials[0]
scene=bpy.context.scene;scene.world=bpy.data.worlds.new('Matched neutral studio');scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.22
target=Vector((.06,0,.04))
for offset,power,size in (((-.45,-.55,.65),34,.32),((.4,.15,.35),18,.18),((-.15,.45,.22),12,.28)):
    bpy.ops.object.light_add(type='AREA',location=target+Vector(offset));light=bpy.context.object
    light.data.energy=power;light.data.size=size;light.rotation_euler=(target-light.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=2,location=(0,0,.007));floor=bpy.context.object
mat=bpy.data.materials.new('Matte studio');mat.use_nodes=True
bsdf=mat.node_tree.nodes['Principled BSDF'];bsdf.inputs['Base Color'].default_value=(.08,.075,.065,1);bsdf.inputs['Roughness'].default_value=.86;floor.data.materials.append(mat)
bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';scene.camera=camera
scene.render.engine='CYCLES';scene.cycles.samples=48;scene.cycles.use_denoising=True
scene.render.resolution_x=1600;scene.render.resolution_y=1200;scene.render.resolution_percentage=100
views=[]
poses=(('overall',(.38,-.55,.48),(.07,0,.035),.44),('junction',(.20,-.25,.22),(.126,0,.053),.17),('rim',(.07,-.21,.21),(.015,0,.054),.245))
def photos(label):
    for tag,position,center,span in poses:
        camera.location=position;camera.rotation_euler=(Vector(center)-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=span
        path=out/(label+'-'+tag+'.png');scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
        views.append({'path':path.name,'sha256':sha(path)})
photos('control')
for obj in parts:bpy.data.objects.remove(obj,do_unlink=True)

def mesh_object(name,verts,faces,uv_faces):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    if mesh.validate():raise ValueError('Invalid authored mesh')
    bm=bmesh.new();bm.from_mesh(mesh)
    if any(not edge.is_manifold for edge in bm.edges):raise ValueError('Open sculptural surface')
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    # Assign after normal orientation so UV corners follow actual final vertices.
    uv=mesh.uv_layers.new(name='Analytic sculpt UV')
    for polygon,mapping in zip(mesh.polygons,uv_faces):
        polygon.use_smooth=True
        for loop in polygon.loop_indices:uv.data[loop].uv=mapping[mesh.loops[loop].vertex_index]
    obj=bpy.data.objects.new(name,mesh);scene.collection.objects.link(obj);mesh.materials.append(metal)
    mesh.calc_loop_triangles();tri=[tuple(t.vertices) for t in mesh.loop_triangles]
    tree=BVHTree.FromPolygons(verts,tri,all_triangles=True)
    hits={(min(a,b),max(a,b)) for a,b in tree.overlap(tree) if a!=b and not set(tri[a]).intersection(tri[b])}
    if hits:raise ValueError('Self-intersecting sculptural surface')
    return obj

# Round the original full inner/outer profile inside its convex envelope.
# This is an authored interpretation, not a measured archaeological section.
profile=[(0,.008),(.053,.008),(.061,.012),(.068,.021),(.100,.032),(.118,.050),(.120,.060),(.117,.064),(.112,.060),(.112,.052),(.094,.036),(.064,.024),(0,.021)]
for _ in range(3):
    refined=[profile[0]]
    for a,b in zip(profile,profile[1:]):
        refined.extend(((.75*a[0]+.25*b[0],.75*a[1]+.25*b[1]),(.25*a[0]+.75*b[0],.25*a[1]+.75*b[1])))
    refined.append(profile[-1]);profile=refined
radial_max=max(r for r,z in profile);zmax=max(z for r,z in profile)
profile=[(r*.120/radial_max,.008+(z-.008)*.056/(zmax-.008)) for r,z in profile]
split=max(range(len(profile)),key=lambda i:profile[i][1]);dist=[0.]
for a,b in zip(profile,profile[1:]):dist.append(dist[-1]+math.dist(a,b))
n=192;verts=[];rings=[];uv_radius=[]
for i,(radius,z) in enumerate(profile):
    ring=[]
    for k in range(1 if radius==0 else n):
        angle=2*math.pi*k/n;rim=max(0.,min(1.,(z-.045)/.017))
        dr=rim*(.00009*math.sin(3*angle+.4)+.00004*math.sin(7*angle-1.2))
        dz=rim*(.000055*math.sin(5*angle+.7)+.000025*math.sin(11*angle))
        ring.append(len(verts));verts.append(((radius+dr)*math.cos(angle),(radius+dr)*math.sin(angle),z+dz))
    rings.append(ring)
    uv_radius.append(.48*(dist[i]/dist[split] if i<=split else (dist[-1]-dist[i])/(dist[-1]-dist[split])))
faces=[];uv_faces=[]
for j,(a,b) in enumerate(zip(rings,rings[1:])):
    for k in range(n):
        l=(k+1)%n
        face=(a[0],b[l],b[k]) if len(a)==1 else ((a[k],a[l],b[0]) if len(b)==1 else (a[k],a[l],b[l],b[k]))
        mapping={}
        for index in face:
            ring=j if index in a else j+1
            point=verts[index];angle=math.atan2(point[1],point[0]);radius=uv_radius[ring]
            mapping[index]=(.5+radius*math.cos(angle),.5+radius*math.sin(angle))
        faces.append(face);uv_faces.append(mapping)
bowl=mesh_object('Rounded continuous bronze wall',verts,faces,uv_faces)

# One continuous handle replaces three visibly overlapping ellipsoids.
# Preserve a plain interpretation: no animal head, inscriptions or relief.
stations=[(.106,0.,0.,.052),(.113,.022,.0048,.052),(.121,.030,.0055,.054),(.134,.023,.0048,.055),(.153,.017,.004,.056),(.185,.016,.0038,.055),(.219,.017,.004,.054),(.242,.022,.0048,.053),(.257,.019,.0045,.052),(.267,0.,0.,.052)]
# Smooth station changes while preserving a closed capped handle.
for _ in range(2):
    smooth=[stations[0]]
    for a,b in zip(stations,stations[1:]):
        smooth.append(tuple(.75*x+.25*y for x,y in zip(a,b)))
        smooth.append(tuple(.25*x+.75*y for x,y in zip(a,b)))
    smooth.append(stations[-1]);stations=smooth
verts=[];rings=[];segments=48
for x,width,depth,z in stations:
    ring=[]
    for k in range(1 if width==0 else segments):
        angle=2*math.pi*k/segments;c=math.cos(angle);s=math.sin(angle)
        y=width*math.copysign(abs(c)**.55,c);h=depth*math.copysign(abs(s)**.55,s)
        ring.append(len(verts));verts.append((x,y,z+h))
    rings.append(ring)
faces=[];uv_faces=[]
for j,(a,b) in enumerate(zip(rings,rings[1:])):
    for k in range(segments):
        l=(k+1)%segments
        face=(a[0],b[k],b[l]) if len(a)==1 else ((a[k],b[0],a[l]) if len(b)==1 else (a[k],b[k],b[l],a[l]))
        mapping={}
        for index in face:
            ring=j if index in a else j+1
            u=(k+.5)/segments if len(rings[ring])==1 else (k/segments if index in (a[k] if len(a)>1 else -1,b[k] if len(b)>1 else -1) else (k+1)/segments)
            mapping[index]=(u,ring/(len(rings)-1))
        faces.append(face);uv_faces.append(mapping)
handle=mesh_object('Continuous tapered plain handle',verts,faces,uv_faces)
candidate=[bowl,handle];triangles=0
contact_trees=[]
for obj in candidate:
    obj.data.calc_loop_triangles()
    contact_trees.append(BVHTree.FromPolygons([v.co.copy() for v in obj.data.vertices],[tuple(t.vertices) for t in obj.data.loop_triangles],all_triangles=True))
junction_pairs=len(contact_trees[0].overlap(contact_trees[1]))
if junction_pairs==0:raise ValueError('Handle does not meet the bowl surface')
for obj in candidate:obj.data.calc_loop_triangles();triangles+=len(obj.data.loop_triangles)
bpy.ops.object.select_all(action='DESELECT')
for obj in candidate:obj.select_set(True)
bpy.context.view_layer.objects.active=bowl
dest=out/'bronze-vessel-sculptural.glb';bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',use_selection=True,export_tangents=True)
evidence=prop_export_evidence.inspect(dest,maps,triangles)
for obj in candidate:bpy.data.objects.remove(obj,do_unlink=True)
actual=load(dest)
if len(actual)!=2:raise ValueError('Changed exported sculptural part inventory')
photos('exported')
receipt={'source_sha256':PIN,'glb_sha256':sha(dest),'export_evidence':evidence,'triangles':triangles,'parts':2,
         'rim_radial_variation_bound_m':.00013,'rim_height_variation_bound_m':.00008,
         'profile':'Three rounds of bounded corner rounding; original height/radius retained',
         'handle':'Single continuous rounded cross-section; plain interpretation, not a museum-object reproduction',
         'handle_bowl_contact_triangle_pairs':junction_pairs,'views':views,'visual_approved':False,'historical_approved':False,'publication_approved':False}
(out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('BRONZE_SCULPT_REVIEW',json.dumps({'triangles':triangles,'parts':2,'glb_sha256':sha(dest)}),flush=True)
