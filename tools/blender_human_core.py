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

def garment_shell(body,arm,height,relaxed=False,refine_neckline=False,repair_collar=False):
    """First fitted cloth engineering prototype, not a historically approved cut.
    Preserve source topology/weights at each selected vertex; validate correspondence in motion."""
    import numpy as np
    mesh=body.data
    selected=[]
    for poly in mesh.polygons:
        center=poly.center
        # A modest knee-length fitted layer and short sleeves, with head/hands excluded.
        if .31*height<=center.z<=.86*height and abs(center.x)<.28*height:
            selected.append(poly)
    indices=sorted({i for p in selected for i in p.vertices})
    if len(indices)<500:raise ValueError("Insufficient garment coverage")
    index={v:i for i,v in enumerate(indices)}
    coords=[]
    edge_counts={}
    for p in selected:
        for edge in p.edge_keys:edge_counts[edge]=edge_counts.get(edge,0)+1
    neckline={i for edge,n in edge_counts.items() if n==1 for i in edge if mesh.vertices[i].co.z>.80*height and abs(mesh.vertices[i].co.x)<.15*height}
    if relaxed and not neckline:raise ValueError("Missing relaxed neckline boundary")
    for i in indices:
        v=mesh.vertices[i];n=v.normal.normalized()
        if n.length<.9:raise ValueError("Invalid cloth source normal")
        # Soft relief and extra ease; no assertion of physical cloth simulation.
        ease=.018+.005*math.sin(v.co.z*29+v.co.x*18)**2
        if relaxed:
            # More drape below the waist, reduced ease at shoulders and belt.
            z=v.co.z/height
            belt=math.exp(-((z-.56)/.055)**2)
            skirt=math.exp(-((z-.40)/.15)**2)
            torso=math.exp(-((z-.68)/.16)**2)
            central=math.exp(-(v.co.x/(height*.20))**4)
            angle=math.atan2(v.co.y,v.co.x)
            fold=(.5+.5*math.cos(angle*8+z*3))**2
            ease+=central*(1-.82*belt)*(.012+.035*skirt+.018*torso)*(.55+.45*fold)
        if relaxed and neckline:
            distance=min((v.co-mesh.vertices[j].co).length for j in neckline)
            blend=max(0.0,min(1.0,distance/.045));blend=blend*blend*(3-2*blend)
            ease=.010+(ease-.010)*blend
            # Reduce the normal-offset discontinuity at the cut edge; retain
            # matching source topology and skin weights for the independent rig.
        coords.append(v.co+n*ease)
    if refine_neckline:
        # Local edge relaxation, capped to 2mm, without changing body topology
        # or the independent crowd garment. Keep outward normal clearance.
        neighbors={i:[] for i in neckline}
        for edge,count in edge_counts.items():
            i,j=edge
            if count==1 and i in neckline and j in neckline:
                neighbors[i].append(j);neighbors[j].append(i)
        refined=coords.copy()
        for i,adj in neighbors.items():
            if len(adj)!=2:continue
            p=coords[index[i]];target=sum((coords[index[j]] for j in adj),Vector())/2
            step=(target-p)*.35
            if step.length>.002:step=step.normalized()*.002
            n=mesh.vertices[i].normal.normalized()
            candidate=p+step
            separation=(candidate-mesh.vertices[i].co).dot(n)
            if separation<.010:candidate+=n*(.010-separation)
            refined[index[i]]=candidate
        coords=refined
    collar_repair=None;collar_variants=[]
    if repair_collar:
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        import blender_collar_repair
        collar_variants,collar_repair=blender_collar_repair.repair(mesh,selected,indices,index,coords,neckline,height)
    cloth_mesh=bpy.data.meshes.new("FittedClothStudy")
    cloth_mesh.from_pydata(coords,[],[[index[i] for i in p.vertices] for p in selected]);cloth_mesh.update()
    if cloth_mesh.validate():raise ValueError("Invalid garment shell")
    cloth=bpy.data.objects.new("FittedClothStudy",cloth_mesh);bpy.context.collection.objects.link(cloth)
    uv=cloth_mesh.uv_layers.new(name="ClothUV")
    source_uv=mesh.uv_layers.active
    for poly,original in zip(cloth_mesh.polygons,selected):
        poly.use_smooth=True
        for new_loop,old_loop in zip(poly.loop_indices,original.loop_indices):
            uv.data[new_loop].uv=source_uv.data[old_loop].uv*8.0
    groups={g.index:cloth.vertex_groups.new(name=g.name) for g in body.vertex_groups}
    for i in indices:
        for group in mesh.vertices[i].groups:
            groups[group.group].add([index[i]],group.weight,"REPLACE")
    cloth.parent=arm;modifier=cloth.modifiers.new("ClothSkin","ARMATURE");modifier.object=arm
    mat=bpy.data.materials.new("Woven cloth engineering study")
    mat.use_nodes=True
    nodes=mat.node_tree.nodes;principled=nodes.get("Principled BSDF")
    principled.inputs["Roughness"].default_value=.88
    principled.inputs["Base Color"].default_value=(.32,.25,.15,1)
    # Original tileable weave; embedded albedo, no downloaded textile or historical claim.
    size=256;y,x=np.mgrid[0:size,0:size]
    weave=0.90+0.05*np.cos(x*math.tau/8)+0.05*np.cos(y*math.tau/8)
    pixels=np.ones((size,size,4),dtype=np.float32)
    pixels[:,:,:3]=weave[:,:,None]*np.array([.55,.46,.33],dtype=np.float32)
    image=bpy.data.images.new("Original woven cloth tile",width=size,height=size,alpha=False)
    image.pixels.foreach_set(pixels.ravel());image.pack()
    tex=nodes.new("ShaderNodeTexImage");tex.image=image;tex.extension="REPEAT"
    mat.node_tree.links.new(tex.outputs["Color"],principled.inputs["Base Color"])
    cloth_mesh.materials.append(mat)
    if collar_repair:cloth['collar_repair_json']=json.dumps(collar_repair)
    return cloth,indices,collar_variants

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--animated",action="store_true",help="Export neutral arm movement engineering clip");p.add_argument("--clothed",action="store_true",help="Export fitted cloth technical study");p.add_argument("--vat-out",type=Path,help="Optional isolated multipart reduced animation study after full GLB export");p.add_argument("--eyes",type=Path);p.add_argument("--strand-hair",action="store_true");p.add_argument("--relaxed-cloth",action="store_true");p.add_argument("--repair-collar",action="store_true");p.add_argument("--expressive-neutral",action="store_true");p.add_argument("--vat-triangles",type=int,choices=(160,1200),default=1200);a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if a.repair_collar and not (a.strand_hair and a.relaxed_cloth and a.eyes and a.animated and not a.vat_out):p.error("Collar repair requires isolated full-detail animated sourced-eye candidate")
    if a.eyes and (not a.clothed or a.vat_out):p.error("Eyes require independent clothed full-detail candidate without VAT")
    if a.strand_hair and (not a.clothed or not a.animated or a.vat_out):p.error("Hair requires independent animated full-detail cloth candidate")
    if a.relaxed_cloth and not a.clothed:p.error("--relaxed-cloth requires --clothed")
    if a.expressive_neutral and not a.animated:p.error("--expressive-neutral requires --animated")
    if a.vat_out and not (a.animated and a.clothed):p.error("--vat-out requires --animated --clothed")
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
    cloth,cloth_indices,collar_variants=garment_shell(body,arm,height,a.relaxed_cloth,a.strand_hair and a.relaxed_cloth,a.repair_collar) if a.clothed else (None,[],[])
    bpy.context.view_layer.update()
    # Isolated, neutral deformation test; no claim of validated animation retargeting.
    candidates=[n for n in bones if n.startswith("upperarm") and n.endswith(".L")]
    if not candidates:raise ValueError("No upper-arm deformation test bone")
    bone=arm.pose.bones[sorted(candidates)[0]];bone.rotation_mode="XYZ"
    deps=bpy.context.evaluated_depsgraph_get()
    def sample(obj=body):
        bpy.context.view_layer.update()
        evaluated=obj.evaluated_get(deps);return [v.co.copy() for v in evaluated.data.vertices]
    def cloth_clearance():
        if cloth is None:return None
        naked=sample(body);dressed=sample(cloth)
        minimum=min((v-naked[i]).length for v,i in zip(dressed,cloth_indices))
        if minimum<.008:raise ValueError("Cloth correspondence clearance failed")
        return minimum
    before=sample();cloth_rest=cloth_clearance();cloth_before=sample(cloth) if cloth else []
    bone.rotation_euler.z=.20;after=sample();cloth_peak=cloth_clearance()
    cloth_moved=sum((x-y).length>.001 for x,y in zip(cloth_before,sample(cloth))) if cloth else 0
    if cloth and cloth_moved<20:raise ValueError("Cloth did not deform with skeleton")
    cloth_witness={"vertices":len(cloth_indices),"faces":len(cloth.data.polygons),"rest_correspondence_m":cloth_rest,"posed_correspondence_m":cloth_peak,"moved_vertices":cloth_moved,"relaxed_fold_candidate":a.relaxed_cloth,"note":"Corresponding vertex separation, not a full intersection or fit test"} if cloth else None
    if cloth:print("NATIVE_CLOTH_PASS",json.dumps(cloth_witness),flush=True)
    moved=sum((x-y).length>.001 for x,y in zip(before,after))
    if moved<20:raise ValueError("No meaningful native skin deformation")
    print("NATIVE_DEFORMATION_PASS",moved,"vertices; height",height,flush=True)
    bone.rotation_euler.z=0;bpy.context.view_layer.update()
    animation_witness=None
    if a.animated:
        scene=bpy.context.scene;scene.render.fps=30;scene.frame_start=1;scene.frame_end=61
        motion={bone.name:(0.0,0.0,.20)}
        if a.expressive_neutral:
            # Pinned source skeleton names, small non-combat neutral gesture.
            motion.update({"head":(.025,0.0,-.055),"neck01":(.018,0.0,.028),"spine03":(.025,0.0,.018),"clavicle.L":(0.0,.018,.025),"lowerarm01.L":(.055,0.0,.035),"upperarm01.R":(0.0,0.0,-.035)})
        for name in motion:
            if name not in arm.pose.bones:raise ValueError("Missing authored neutral motion bone "+name)
            arm.pose.bones[name].rotation_mode="XYZ"
        for frame,amount in ((1,0.0),(16,.45),(31,1.0),(46,.45),(61,0.0)):
            scene.frame_set(frame)
            for name,angles in motion.items():
                pose=arm.pose.bones[name];pose.rotation_euler=tuple(v*amount for v in angles)
                pose.keyframe_insert(data_path="rotation_euler",frame=frame,group=pose.name)
        if cloth:
            for frame in (1,16,31,46,61):
                scene.frame_set(frame);cloth_clearance()
        action=arm.animation_data.action;action.name="NeutralArmStudy"
        scene.frame_set(1);rest=sample()
        scene.frame_set(31);peak=sample()
        scene.frame_set(61);end=sample()
        moved_clip=sum((x-y).length>.001 for x,y in zip(rest,peak))
        closure=max((x-y).length for x,y in zip(rest,end))
        if moved_clip<20 or closure>1e-5:raise ValueError("Native animation deformation/loop closure failed")
        animation_witness={"clip":action.name,"fps":30,"duration_seconds":2,"moved_vertices":moved_clip,"loop_closure_max_m":closure,"authored_motion_bones":sorted(motion),"expressive_neutral":a.expressive_neutral}
        scene.frame_set(1);print("NATIVE_ANIMATION_PASS",json.dumps(animation_witness),flush=True)
        if a.strand_hair and cloth:
            sys.path.insert(0,str(Path(__file__).resolve().parent))
            import blender_garment_fit
            contact_rows={}
            for frame in (1,16,31,46,61):
                scene.frame_set(frame);bpy.context.view_layer.update()
                contact_rows[str(frame)]=blender_garment_fit.inspect(body.evaluated_get(deps).data,cloth.evaluated_get(deps).data,height)
            scene.frame_set(1);bpy.context.view_layer.update()
            cloth_witness["neckline_contact_survey"]=contact_rows
            if a.repair_collar:
                original=[v.co.copy() for v in cloth.data.vertices]
                baseline=contact_rows
                print("NATIVE_COLLAR_BASELINE",json.dumps(baseline),flush=True)
                if any(row["intersection_pairs"]!=0 or row["inward_samples"]!=0 or row["minimum_signed_offset_m"]<.009 for row in baseline.values()):raise ValueError("Baseline fit no longer valid")
                trials=[];chosen=None
                for points,score in collar_variants:
                    scene.frame_set(1)
                    for v,p in zip(cloth.data.vertices,points):v.co=p
                    cloth.data.update();cloth.update_tag();bpy.context.view_layer.update()
                    rows={};correspondence={}
                    for frame in (1,16,31,46,61):
                        scene.frame_set(frame);bpy.context.view_layer.update()
                        rows[str(frame)]=blender_garment_fit.inspect(body.evaluated_get(deps).data,cloth.evaluated_get(deps).data,height)
                        naked=sample(body);dressed=sample(cloth)
                        correspondence[str(frame)]=min((v-naked[i]).length for v,i in zip(dressed,cloth_indices))
                    valid=all(row["intersection_pairs"]==0 and row["inward_samples"]==0 and row["minimum_signed_offset_m"]>=.009 and row["nonadjacent_neckline_self_contact_pairs"]<=baseline[k]["nonadjacent_neckline_self_contact_pairs"] and correspondence[k]>=.008 for k,row in rows.items())
                    trial={"score":score,"poses":rows,"correspondence_m":correspondence,"accepted":valid}
                    trials.append(trial);print("NATIVE_COLLAR_TRIAL",json.dumps(trial),flush=True)
                    if valid:
                        chosen=trial;contact_rows=rows;break
                scene.frame_set(1);bpy.context.view_layer.update()
                diagnostics={"baseline":baseline,"trials":trials,"selected":chosen,"visual_approved":False}
                a.out.parent.mkdir(parents=True,exist_ok=True)
                a.out.with_suffix(".collar-diagnostics.json").write_text(json.dumps(diagnostics,indent=2))
                if chosen is None:
                    for v,p in zip(cloth.data.vertices,original):v.co=p
                    cloth.data.update();cloth.update_tag()
                    raise ValueError("No independently improved collar passed five-pose fit; baseline preserved")
                cloth_witness["neckline_contact_survey"]=contact_rows
                cloth_witness["collar_repair"]={"optimization":json.loads(cloth["collar_repair_json"]),"selected":chosen["score"],"baseline":baseline,"visual_approved":False}
                cloth_witness["rest_correspondence_m"]=chosen["correspondence_m"]["1"]
                cloth_witness["posed_correspondence_m"]=chosen["correspondence_m"]["31"]
            print("NATIVE_NECKLINE_CONTACT",json.dumps(contact_rows),flush=True)
    eye_obj=None;eye_witness=None
    if a.eyes:
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        import blender_sourced_eyes
        eye_obj,eye_witness=blender_sourced_eyes.build(a.eyes,arm,ground,height,verts)
        import blender_eyelid_fit
        eye_witness["fit_survey"]=blender_eyelid_fit.inspect(body,eye_obj,arm)
        print("NATIVE_EYELID_FIT",json.dumps(eye_witness["fit_survey"]),flush=True)
        print("NATIVE_SOURCED_EYES",json.dumps(eye_witness),flush=True)
    hair_obj=None;hair_witness=None
    if a.strand_hair:
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        import blender_strand_hair
        hair_obj,hair_witness=blender_strand_hair.build(body,arm,height)
        print("NATIVE_STRAND_HAIR",json.dumps(hair_witness),flush=True)
    pigmentation=None;brow_obj=None;brow_witness=None
    if a.strand_hair and a.eyes:
        import blender_facial_pigmentation
        pigmentation=blender_facial_pigmentation.apply(body,arm,height,eye_obj)
        print("NATIVE_FACIAL_PIGMENTATION",json.dumps(pigmentation),flush=True)
        import blender_brow_fibers
        brow_obj,brow_witness=blender_brow_fibers.build(body,arm)
        print("NATIVE_BROW_FIBERS",json.dumps(brow_witness),flush=True)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    if a.out.exists():raise ValueError("Preserve existing candidate")
    bpy.ops.object.select_all(action="DESELECT");body.select_set(True);arm.select_set(True);bpy.context.view_layer.objects.active=arm
    if cloth:cloth.select_set(True)
    if eye_obj:eye_obj.select_set(True)
    if hair_obj:hair_obj.select_set(True)
    if brow_obj:brow_obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(a.out.resolve()),export_format="GLB",use_selection=True,export_animations=a.animated)
    report={"status":"candidate-technical-rig","source_sha256":digest(a.source/"source.json"),"output_sha256":digest(a.out),"height_m":height,"body_vertices":len(used),"body_faces":len(faces),"bones":len(bones),"deformation_witness_vertices":moved,"animation_witness":animation_witness,"cloth_witness":cloth_witness,"eye_witness":eye_witness,"hair_witness":hair_witness,"facial_pigmentation":pigmentation,"brow_witness":brow_witness,"blender":bpy.app.version_string,"note":"Technical rig and optional fitted cloth candidate; not a historically reviewed costume. No production use."}
    a.out.with_suffix(".json").write_text(json.dumps(report,indent=2));print(json.dumps(report))
    if a.vat_out:
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        import blender_vat
        receipt=blender_vat.export_parts([body,cloth],a.vat_out.resolve(),1,61,30,a.vat_triangles,True)
        if len(receipt["parts"])!=2 or any(row["triangles"]<(5 if a.vat_triangles==160 else 20) or row["moved_corners"]<(3 if a.vat_triangles==160 else 5) for row in receipt["parts"]):raise ValueError("Missing multipart deformation")
        print("NATIVE_MULTIPART_VAT",json.dumps(receipt),flush=True)
if __name__=="__main__":main()
