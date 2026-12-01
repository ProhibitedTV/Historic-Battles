"""Convert verified MakeHuman core topology into a Blender rig candidate.
Anatomical engineering asset only; no clothing, historical identity or production approval."""
import argparse,json,hashlib,math,sys
from pathlib import Path
import bpy
from mathutils import Vector

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def parse_obj(path):
    vertices=[];uvs=[];faces=[];groups=set();group=""
    for line in path.read_text(encoding="utf-8").splitlines():
        parts=line.split()
        if not parts:continue
        if parts[0]=="v":vertices.append(Vector(tuple(float(x) for x in parts[1:4])))
        elif parts[0]=="vt":uvs.append(tuple(float(x) for x in parts[1:3]))
        elif parts[0]=="g":group=parts[1];groups.add(group)
        elif parts[0]=="f" and group=="body":
            corners=[s.split("/") for s in parts[1:]]
            if any(len(s)<2 or not s[1] for s in corners):raise ValueError("Body face missing UV")
            faces.append([(int(s[0])-1,int(s[1])-1) for s in corners])
    if not faces:raise ValueError("No body faces in source; groups: "+str(sorted(groups)))
    return vertices,uvs,faces,groups

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--animated",action="store_true",help="Export neutral arm movement engineering clip");a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    record=read(a.source/"source.json")
    if record["license"]!="CC0-1.0" or any(digest(a.source/n)!=h for n,h in record["files"].items()):raise ValueError("Source identity mismatch")
    verts,uvs,faces,groups=parse_obj(a.source/"base.obj")
    rig=read(a.source/"default.mhskel");raw=read(a.source/"default_weights.mhw")
    weights=raw.get("weights")
    if not isinstance(weights,dict):raise ValueError("Unexpected weights schema: "+str(list(raw)))
    bones=rig["bones"];used=sorted({v for face in faces for v,_ in face})
    mapping={v:i for i,v in enumerate(used)}
    # MakeHuman source units are decimetres, Y up; Blender is metres, Z up.
    def transform(v):return Vector((v.x,-v.z,v.y))*.1
    points=[transform(v) for v in verts]
    ground=min(points[i].z for i in used)
    points=[v-Vector((0,0,ground)) for v in points]
    height=max(points[i].z for i in used)
    if not 1.35<=height<=2.15:raise ValueError("Unexpected physical body scale: "+str(height))
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    mesh=bpy.data.meshes.new("MakeHumanBody");mesh.from_pydata([points[i] for i in used],[],[[mapping[v] for v,_ in f] for f in faces]);mesh.update()
    if mesh.validate():raise ValueError("Invalid source mesh topology")
    body=bpy.data.objects.new("MakeHumanBody",mesh);bpy.context.collection.objects.link(body)
    uv=mesh.uv_layers.new(name="UVMap")
    for poly,face in zip(mesh.polygons,faces):
        if len(poly.loop_indices)!=len(face):raise ValueError("Face index mismatch")
        for loop,(_,index) in zip(poly.loop_indices,face):uv.data[loop].uv=uvs[index]
        poly.use_smooth=True
    material=bpy.data.materials.new("Neutral anatomical study material");material.diffuse_color=(.38,.35,.30,1);mesh.materials.append(material)
    arm_data=bpy.data.armatures.new("MakeHumanSkeleton");arm=bpy.data.objects.new("MakeHumanSkeleton",arm_data);bpy.context.collection.objects.link(arm);bpy.context.view_layer.objects.active=arm;arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    def joint(name):
        indices=rig["joints"][name]
        if not indices:raise ValueError("Empty joint "+name)
        return sum((points[i] for i in indices),Vector())/len(indices)
    for name,b in bones.items():
        edit=arm_data.edit_bones.new(name);edit.head=joint(b["head"]);edit.tail=joint(b["tail"])
        if edit.length<.0001:raise ValueError("Degenerate bone "+name)
        plane=rig["planes"].get(b.get("rotation_plane"))
        if plane and len(plane)==3:
            pa,pb,pc=[joint(x) for x in plane]
            normal=(pb-pa).cross(pc-pa)
            if normal.length>1e-8:edit.align_roll(normal.normalized())
    for name,b in bones.items():
        if b["parent"]:arm_data.edit_bones[name].parent=arm_data.edit_bones[b["parent"]]
    bpy.ops.object.mode_set(mode="OBJECT")
    per_vertex={i:[] for i in used}
    for name,rows in weights.items():
        if name not in bones:raise ValueError("Unknown weight bone "+name)
        for index,w in rows:
            if index in per_vertex and float(w)>0:per_vertex[index].append((name,float(w)))
    groups={name:body.vertex_groups.new(name=name) for name in bones}
    for index,rows in per_vertex.items():
        if not rows:raise ValueError("Unweighted body vertex "+str(index))
        total=sum(w for _,w in rows)
        if not math.isfinite(total) or total<=0:raise ValueError("Invalid weights")
        # Explicit normalize source influences, no nearest-bone invention.
        for name,w in rows:groups[name].add([mapping[index]],w/total,"REPLACE")
    body.parent=arm;mod=body.modifiers.new("Skin","ARMATURE");mod.object=arm
    bpy.context.view_layer.update()
    # Isolated, neutral deformation test; no claim of validated animation retargeting.
    candidates=[n for n in bones if n.startswith("upperarm") and n.endswith(".L")]
    if not candidates:raise ValueError("No upper-arm deformation test bone")
    bone=arm.pose.bones[sorted(candidates)[0]];bone.rotation_mode="XYZ"
    deps=bpy.context.evaluated_depsgraph_get()
    def sample():
        bpy.context.view_layer.update()
        obj=body.evaluated_get(deps);return [v.co.copy() for v in obj.data.vertices]
    before=sample();bone.rotation_euler.z=.20;after=sample()
    moved=sum((x-y).length>.001 for x,y in zip(before,after))
    if moved<20:raise ValueError("No meaningful native skin deformation")
    print("NATIVE_DEFORMATION_PASS",moved,"vertices; height",height,flush=True)
    bone.rotation_euler.z=0;bpy.context.view_layer.update()
    animation_witness=None
    if a.animated:
        scene=bpy.context.scene;scene.render.fps=30;scene.frame_start=1;scene.frame_end=61
        for frame,angle in ((1,0.0),(31,.20),(61,0.0)):
            scene.frame_set(frame);bone.rotation_euler.z=angle
            bone.keyframe_insert(data_path="rotation_euler",frame=frame,group=bone.name)
        action=arm.animation_data.action;action.name="NeutralArmStudy"
        scene.frame_set(1);rest=sample()
        scene.frame_set(31);peak=sample()
        scene.frame_set(61);end=sample()
        moved_clip=sum((x-y).length>.001 for x,y in zip(rest,peak))
        closure=max((x-y).length for x,y in zip(rest,end))
        if moved_clip<20 or closure>1e-5:raise ValueError("Native animation deformation/loop closure failed")
        animation_witness={"clip":action.name,"fps":30,"duration_seconds":2,"moved_vertices":moved_clip,"loop_closure_max_m":closure}
        scene.frame_set(1);print("NATIVE_ANIMATION_PASS",json.dumps(animation_witness),flush=True)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    if a.out.exists():raise ValueError("Preserve existing candidate")
    bpy.ops.object.select_all(action="DESELECT");body.select_set(True);arm.select_set(True);bpy.context.view_layer.objects.active=arm
    bpy.ops.export_scene.gltf(filepath=str(a.out.resolve()),export_format="GLB",use_selection=True,export_animations=a.animated)
    report={"status":"candidate-technical-rig","source_sha256":digest(a.source/"source.json"),"output_sha256":digest(a.out),"height_m":height,"body_vertices":len(used),"body_faces":len(faces),"bones":len(bones),"deformation_witness_vertices":moved,"animation_witness":animation_witness,"blender":bpy.app.version_string,"note":"Neutral anatomical engineering mesh only. Not clothed, textured or historically reviewed. No production use."}
    a.out.with_suffix(".json").write_text(json.dumps(report,indent=2));print(json.dumps(report))
if __name__=="__main__":main()
