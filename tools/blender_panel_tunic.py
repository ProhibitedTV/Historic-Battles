"""Independent two-panel Roman tunic candidate; preserve existing character and VAT pins.

Executed inside Blender after the standard full-detail source rig has been generated.
An independently authored cloth surface, not displaced skin triangles.
"""
import argparse,json,math,sys
from pathlib import Path
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
import blender_human_core as core

def build(body,arm,material,height,ease,draped=False,tailored=False,*,armhole_fraction=None,upper_reduction=0.,panel_cap=.312,shoulder_rise=0.,neck_halfwidth=.105,neck_depth_extra=0.):
    if armhole_fraction is not None and not .45<=armhole_fraction<=.70:raise ValueError('Invalid armhole pattern')
    if not 0<=upper_reduction<=.065 or not .27<=panel_cap<=.312:raise ValueError('Invalid independent pattern dimensions')
    if not 0<=shoulder_rise<=.12 or not .105<=neck_halfwidth<=.15 or not 0<=neck_depth_extra<=.06:raise ValueError('Invalid shoulder/neck dimensions')
    # Physical proportions commissioned from the measured 1.666m source body.
    # Panel coordinates are a reconstruction hypothesis, not an excavated pattern.
    nx,nz=(64,72) if draped else (32,36)
    arm_start=round(nz*(25/36 if armhole_fraction is None else armhole_fraction))
    def panel_width(t):
        base=.255+.025*(1-t)+ease
        if draped:
            # A loose waist gather and flared hem; not a body-derived contour.
            base-=.035*math.exp(-((t-.56)/.15)**2)
            base-=.035*max(0.,(t-.76)/.24)**2
        if tailored:
            # Narrow the shoulder/upper-arm panel progressively, preserving
            # the loose lower hem and all physical seam/opening topology.
            upper=max(0.,min(1.,(t-.62)/.38))
            base-=.055*upper*upper*(3-2*upper)
            base-=.022*math.exp(-((t-.60)/.17)**2)
            # Native trial at 55 mm ease passed all five posed clearance
            # checks but exceeded the overall width at the lower panel.
            # Decouple lower-panel fullness from upper fit allowance.
            # Smooth cap avoids a crease where the hem meets the waist;
            # never clip the evaluated mesh or bypass the final fit gates.
            base-=upper_reduction*upper*upper*(3-2*upper)
            cap=panel_cap
            base=.5*(base+cap-math.sqrt((base-cap)**2+.003**2))
        return base*scale
    scale=height/1.66589
    verts=[];faces=[];uvs=[];lookup={}
    seams={"side":0,"shoulder":0}
    for side in (1,-1):
        for j in range(nz+1):
            t=j/nz
            for i in range(nx+1):
                u=2*i/nx-1;au=abs(u)
                # Independent continuous hem and loose rectangular panels.
                width=panel_width(t)
                x=u*width
                top=(1.438-.058*au**1.6+ease*.25)*scale
                if draped:
                    # Sloped shoulder seam, rounded upper panel and asymmetrical hanging hem.
                    top-=.032*au**2*scale
                # Raise the independently authored shoulder seam without changing the hem.
                # The default reproduces the previous control exactly.
                top+=shoulder_rise*scale*(.65+.35*au)
                z=(.51*scale)*(1-t)+top*t
                if draped:z+=.010*scale*(1-t)**4*math.sin(u*math.pi*3.5+.4)
                if tailored:
                    # Keep the neck height, round the upper arm edge rather
                    # than producing a straight horizontal shoulder shelf.
                    z-=.044*scale*au**2*t**5
                center=.035*scale
                front=(.145+ease+.018*math.sin(t*math.pi))*scale
                back=(.135+ease)*scale
                # Fold amplitudes fade into the stitched seams and neckline.
                bulge=(max(0.,1-au**6))**.45
                armhole=j>=arm_start
                edge_gap=(.135+ease)*scale if armhole else 0.
                if armhole:edge_gap*=min(1.,(j-arm_start+1)/max(1,nz/9))
                depth=(front if side==1 else back)*bulge+edge_gap*(1-bulge)
                fold=.009*scale*math.sin(u*math.pi*5+.6*t)*math.sin(math.pi*t)**2*(1-au**4)
                if draped:
                    # Continuous longitudinal folds with irregular phase and waist gathering.
                    skirt=(1-t)**.7
                    fold=scale*(.017*math.sin(u*math.pi*5.5+.7*t+side*.4)+.007*math.sin(u*math.pi*10.5-1.4*t))*skirt*(1-au**4)
                    depth-=.018*scale*math.exp(-((t-.56)/.13)**2)*bulge
                if tailored:
                    # Shorter projection above the chest, more irregular
                    # longitudinal folds below it; no copying skin topology.
                    depth-=.018*scale*bulge*math.sin(math.pi*t)**2
                    fold+=.009*scale*math.sin(14*u+3*t+side)*math.sin(math.pi*t)**2*(1-au**4)
                depth+=fold
                # Leave an open central neck slit; seam other top vertices.
                neckline=j==nz and abs(x)<neck_halfwidth*scale
                shoulder=j==nz and not neckline
                if shoulder:depth=0.
                elif j>=nz-round(nz*5/36):
                    blend=(j-(nz-round(nz*5/36)))/round(nz*5/36)
                    if draped:blend=blend*blend*(3-2*blend)
                    target=(.105+ease*.25+neck_depth_extra)*scale if abs(x)<neck_halfwidth*scale else 0.
                    depth=depth*(1-blend)+target*blend
                sewn_side=i in (0,nx) and not armhole
                key=(0 if sewn_side or shoulder else side,j,i)
                if key in lookup:continue
                lookup[key]=len(verts)
                verts.append((x,-(center+side*depth),z))
                uvs.append((i/nx*(20 if draped else 4),j/nz*(32 if draped else 6)))
                if sewn_side:seams["side"]+=1
                if shoulder:seams["shoulder"]+=1
    def index(side,j,i):
        u=2*i/nx-1;x=u*panel_width(j/nz)
        stitched=(i in (0,nx) and j<arm_start) or (j==nz and abs(x)>=neck_halfwidth*scale)
        return lookup[(0 if stitched else side,j,i)]
    for side in (1,-1):
        for j in range(nz):
            for i in range(nx):
                f=[index(side,j,i),index(side,j,i+1),index(side,j+1,i+1),index(side,j+1,i)]
                if len(set(f))!=4:raise ValueError("Degenerate panel")
                faces.append(f if side==1 else f[::-1])
    mesh=bpy.data.meshes.new("IndependentTwoPanelTunic")
    mesh.from_pydata(verts,[],faces);mesh.update()
    if mesh.validate():raise ValueError("Invalid pattern topology")
    obj=bpy.data.objects.new("IndependentTwoPanelTunic",mesh);bpy.context.collection.objects.link(obj)
    uv=mesh.uv_layers.new(name="WovenPanelUV")
    for poly in mesh.polygons:
        poly.use_smooth=True
        for i in poly.loop_indices:uv.data[i].uv=uvs[mesh.loops[i].vertex_index]
    # Independent skirt follows pelvis/spine, not individual thighs.
    names=("spine01","spine02","spine03","spine04","spine05","clavicle.L","clavicle.R","upperarm01.L","upperarm01.R")
    if any(n not in arm.data.bones for n in names):raise ValueError("Unexpected source rig")
    groups={n:obj.vertex_groups.new(name=n) for n in names}
    for v in mesh.vertices:
        x,y,z=v.co/scale
        if z<.98:weights={"spine01":1.}
        elif z<1.18:
            a=(z-.98)/.2;weights={"spine01":1-a,"spine03":a}
        else:
            a=min(1.,(z-1.18)/.18);weights={"spine03":1-a,"spine05":a}
            # Shoulder-side weights respond to clavicle motion; no hand or thigh influence.
            lateral=max(0.,min(.75,(abs(x)-.09)/.18))
            suffix=".L" if x>0 else ".R"
            weights={n:w*(1-lateral) for n,w in weights.items()}
            weights["clavicle"+suffix]=lateral
        for n,w in weights.items():
            if w>0:groups[n].add([v.index],w,"REPLACE")
    obj.parent=arm
    mod=obj.modifiers.new("IndependentPanelSkin","ARMATURE");mod.object=arm
    obj.data.materials.append(material)
    # All seam edges are welded; openings are actual boundaries, not painted cutouts.
    counts={}
    for f in faces:
        for a,b in zip(f,f[1:]+f[:1]):
            e=tuple(sorted((a,b)));counts[e]=counts.get(e,0)+1
    if max(counts.values())!=2:raise ValueError("Nonmanifold seam")
    adj={}
    for (a,b),count in counts.items():
        if count==1:adj.setdefault(a,set()).add(b);adj.setdefault(b,set()).add(a)
    if any(len(v)!=2 for v in adj.values()):raise ValueError("Open or branched boundary")
    unseen=set(adj);loops=[]
    while unseen:
        todo=[unseen.pop()];seen=set(todo)
        while todo:
            for v in adj[todo.pop()]:
                if v not in seen:seen.add(v);unseen.discard(v);todo.append(v)
        loops.append(len(seen))
    if len(loops)!=4:raise ValueError("Expected hem, two armholes and neckline, got "+str(loops))
    return obj,{"vertices":len(verts),"faces":len(faces),"open_boundary_loops":sorted(loops),"stitched_vertices":seams,"ease_m":ease,"independent_pattern":True,"drape_policy":"authored-gravity-inspired-v1" if draped else "rectangular-control","tailored_candidate":tailored,"shoulder_rise_m":shoulder_rise*scale,"neck_halfwidth_m":neck_halfwidth*scale,"neck_depth_extra_m":neck_depth_extra*scale,"weave_uv_tiles":[20,32] if draped else [4,6]}

def evaluated_surfaces(body,obj):
    deps=bpy.context.evaluated_depsgraph_get()
    bm=body.evaluated_get(deps).data;cm=obj.evaluated_get(deps).data
    bm.calc_loop_triangles();cm.calc_loop_triangles()
    bv=[v.co.copy() for v in bm.vertices];cv=[v.co.copy() for v in cm.vertices]
    bt=[tuple(t.vertices) for t in bm.loop_triangles];ct=[tuple(t.vertices) for t in cm.loop_triangles]
    return bm,cm,cv,ct,BVHTree.FromPolygons(bv,bt,all_triangles=True),BVHTree.FromPolygons(cv,ct,all_triangles=True)

def measure(body,obj,height):
    bm,cm,cv,ct,body_tree,cloth_tree=evaluated_surfaces(body,obj)
    hits=body_tree.overlap(cloth_tree)
    pairs=len(hits)
    regions={}
    for _,idx in hits:
        p=sum((cv[i] for i in ct[idx]),Vector())/3
        region="shoulder-neck" if p.z>.80*height else ("armhole-side" if abs(p.x)>.12*height else "torso-skirt")
        regions[region]=regions.get(region,0)+1
    self_pairs={(min(a,b),max(a,b)) for a,b in cloth_tree.overlap(cloth_tree) if a!=b and not set(ct[a]).intersection(ct[b])}
    import blender_garment_fit
    collar=blender_garment_fit.inspect(bm,cm,height)
    return {"body_intersections":pairs,"self_intersections":len(self_pairs),"neckline":collar,"contact_regions":regions}

def pose_rows(body,obj,height,frames=(1,16,31,46,61)):
    rows={}
    for frame in frames:
        bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
        rows[str(frame)]=measure(body,obj,height)
    return rows

def valid_fit(rows):
    return all(r["body_intersections"]==0 and r["self_intersections"]==0 and r["neckline"]["intersection_pairs"]==0 and r["neckline"]["inward_samples"]==0 and r["neckline"]["minimum_signed_offset_m"]>=.009 for r in rows.values())

def fit_panel(body,obj,arm,height,original,frames=(1,16,31,46,61)):
    """Localized clearance correction of authored panel vertices, not copied body topology.
    Accumulate evaluated pose contact vectors back in panel rest space. Keep sewn
    topology, UVs and weights fixed. Recheck exact BVHs after each bounded trial.
    """
    adj=[set() for _ in original]
    for edge in obj.data.edges:
        a,b=edge.vertices;adj[a].add(b);adj[b].add(a)
    history=[]
    for iteration in range(12):
        rows=pose_rows(body,obj,height,frames)
        history.append({"iteration":iteration,"poses":rows,"maximum_displacement_m":max((v.co-p).length for v,p in zip(obj.data.vertices,original))})
        if valid_fit(rows):return rows,history
        corrections={}
        for frame in frames:
            bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
            _,_,cv,ct,bt,st=evaluated_surfaces(body,obj)
            hits=bt.overlap(st)
            contact={i for _,j in hits for i in ct[j]}
            collar={i for t in ct if max(cv[k].z for k in t)>.80*height and min(abs(cv[k].x) for k in t)<.15*height for i in t}
            for i in contact|collar:
                point,normal,_,_=bt.find_nearest(cv[i])
                if point is None:continue
                signed=(cv[i]-point).dot(normal)
                target=.014 if i in collar else .010
                # Triangle overlap can persist even when individual corners clear.
                deficit=max(target-signed,.003 if i in contact else 0.)
                if deficit<=0:continue
                v=obj.data.vertices[i];transform=Matrix(((0.,0.,0.),(0.,0.,0.),(0.,0.,0.)))
                for g in v.groups:
                    bone=arm.pose.bones[obj.vertex_groups[g.group].name]
                    transform+=(bone.matrix@bone.bone.matrix_local.inverted()).to_3x3()*g.weight
                if abs(transform.determinant())<1e-6:continue
                correction=transform.inverted()@normal*min(deficit,.012)
                old=corrections.get(i)
                if old is None or correction.length>old.length:corrections[i]=correction
        if not corrections:break
        bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
        # Smooth into immediate neighboring panel vertices, with a global 45mm cap.
        moves=dict(corrections)
        for i in set(j for k in corrections for j in adj[k])-corrections.keys():
            near=[corrections[j] for j in adj[i] if j in corrections]
            moves[i]=sum(near,Vector())/len(near)*.35
        for i,move in moves.items():
            proposed=obj.data.vertices[i].co+move
            diff=proposed-original[i]
            if diff.length>.045:proposed=original[i]+diff.normalized()*.045
            obj.data.vertices[i].co=proposed
        obj.data.update();obj.update_tag();bpy.context.view_layer.update()
    return pose_rows(body,obj,height,frames),history

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--eyes",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--draped",action="store_true");p.add_argument("--tailored",action="store_true");a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if a.tailored and not a.draped:raise ValueError("Tailored silhouette requires draped panel")
    a.out.mkdir(parents=True)
    baseline=a.out/"baseline.glb"
    sys.argv=["blender","--","--source",str(a.source),"--eyes",str(a.eyes),"--out",str(baseline),"--animated","--clothed","--relaxed-cloth","--expressive-neutral","--strand-hair"]
    core.main()
    report=json.loads(baseline.with_suffix(".json").read_text());height=report["height_m"]
    body=bpy.data.objects["MakeHumanBody"];old=bpy.data.objects["FittedClothStudy"];arm=bpy.data.objects["MakeHumanSkeleton"]
    material=old.data.materials[0]
    scene=bpy.context.scene;trials=[];chosen=None;garment=None
    for ease in ((.045,.050,.055,.060,.065,.075) if a.tailored else (.015,.035,.055,.075)):
        scene.frame_set(1);bpy.context.view_layer.update()
        garment,pattern=build(body,arm,material,height,ease,a.draped,a.tailored)
        original=[v.co.copy() for v in garment.data.vertices]
        rows,history=fit_panel(body,garment,arm,height,original)
        width=max(v.co.x for v in garment.data.vertices)-min(v.co.x for v in garment.data.vertices)
        shoulder_vertices=[v.co.x for v in garment.data.vertices if v.co.z>1.20*height/1.66589]
        shoulder_width=max(shoulder_vertices)-min(shoulder_vertices)
        pattern["maximum_width_m"]=width;pattern["upper_width_m"]=shoulder_width
        valid=valid_fit(rows) and (not a.tailored or (width<=.63*height/1.66589 and shoulder_width<=.55*height/1.66589))
        trial={"pattern":pattern,"poses":rows,"clearance_iterations":history,"maximum_displacement_m":max((v.co-p).length for v,p in zip(garment.data.vertices,original)),"accepted":valid};trials.append(trial)
        print("NATIVE_PANEL_TUNIC_TRIAL",json.dumps({k:v for k,v in trial.items() if k!="clearance_iterations"}),flush=True)
        if valid:chosen=trial;break
        bpy.data.objects.remove(garment,do_unlink=True);garment=None
    (a.out/"tunic-fit.json").write_text(json.dumps({"trials":trials,"selected":chosen,"visual_approved":False},indent=2))
    if chosen is None:raise ValueError("No independent pattern passed all five poses; baseline retained")
    # Keep the original GLB sealed on disk; export only the new independent candidate.
    scene.frame_set(1);bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for item in bpy.context.scene.objects:
        if item!=old and item.type in ("ARMATURE","MESH"):item.select_set(True)
    bpy.context.view_layer.objects.active=arm
    dest=a.out/"tunic.glb"
    bpy.ops.export_scene.gltf(filepath=str(dest.resolve()),export_format="GLB",use_selection=True,export_animations=True)
    report["output_sha256"]=core.digest(dest)
    report["cloth_witness"]={"independent_panel_candidate":True,**chosen,"visual_approved":False}
    report["note"]="Independent Roman-style pattern reconstruction candidate; not approved costume or production use."
    dest.with_suffix(".json").write_text(json.dumps(report,indent=2))
if __name__=="__main__":main()
