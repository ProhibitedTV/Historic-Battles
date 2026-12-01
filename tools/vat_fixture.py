"""Native Forward+ VAT integration fixture using original abstract panels."""
import argparse,json,math,re,shutil,subprocess,tempfile
from pathlib import Path
import vat,studio,produce,forward_fixture

def write_fixture_png(path,roughness=False):
    # Original checker material; no external dependency.
    import struct,zlib
    def chunk(name,data):
        return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data)&0xffffffff)
    size=64
    rows=[]
    for y in range(size):
        row=bytearray([0])
        for x in range(size):
            bright=(x//8+y//8)%2
            row.extend(((210,210,210) if bright else (120,120,120)) if roughness else ((207,159,103) if bright else (58,95,126)))
        rows.append(bytes(row))
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(b"".join(rows)))+chunk(b"IEND",b""))

def culling_comparison(current,reference):
    """Compare native counters only for the same abstract geometry and offscreen inventory."""
    if current["instances"]!=1536 or reference["instances"]!=1536:raise ValueError("Offscreen fixture inventory mismatch")
    before=reference["rendered_primitives"];after=current["rendered_primitives"]
    if not 0<after<before:raise ValueError("Native primitive reduction not observed")
    return {"baseline_primitives":before,"partitioned_primitives":after,"reduction_fraction":(before-after)/before,"baseline_draw_calls":reference["draw_calls"],"partitioned_draw_calls":current["draw_calls"]}

def run(out,godot,spatial=False,reference=None,offscreen=False,require_culling=False):
    if require_culling and not (spatial and offscreen and reference):raise ValueError("Culling comparison requires partitioned offscreen fixture and monolithic reference")
    expected=1536 if offscreen else 1024
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as temp:
        root=Path(temp);project=root/"project"
        shutil.copytree(studio.ROOT/"engine",project,ignore=shutil.ignore_patterns(".godot"))
        conf=project/"project.godot";conf.write_text(conf.read_text().replace("gl_compatibility","forward_plus").replace("1920","320").replace("1080","180"))
        vertices=[[-.25,0,0],[.25,0,0],[-.25,.8,0],[.25,.8,0]]
        frames=[]
        for i in range(31):
            angle=.65*math.sin(2*math.pi*i/30)
            frames.append({"positions":[[x,y*math.cos(angle),y*math.sin(angle)] for x,y,z in vertices],"normals":[[0,-math.sin(angle),math.cos(angle)]]*4})
        vat.bake({"vertices":vertices,"normals":[[0,0,1]]*4,"indices":[0,2,1,1,2,3],"uvs":[[0,1],[1,1],[0,0],[1,0]],"fps":30,"frames":frames},project/"fixture-vat")
        write_fixture_png(root/"color.png");write_fixture_png(root/"roughness.png",True)
        vat.attach_maps(project/"fixture-vat",root/"color.png",root/"roughness.png")
        shutil.copy2(studio.ROOT/"tests"/("spatial_vat_fixture.gd" if spatial else "vat_fixture.gd"),project/"fixture.gd")
        (project/"fixture.tscn").write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://fixture.gd" id="1"]\n[node name="Fixture" type="Node3D"]\nscript = ExtResource("1")\n')
        frames_dir=root/"frames";frames_dir.mkdir()
        result=subprocess.run([godot,"--path",str(project),"--rendering-method","forward_plus","--audio-driver","Dummy","--resolution","320x180","--write-movie",str(frames_dir/"frame.png"),"--fixed-fps","30","--quit-after","16","res://fixture.tscn",*(["--","--offscreen-panels"] if offscreen else [])],capture_output=True,text=True,timeout=240)
        log=result.stdout+"\n"+result.stderr;(out/"native.log").write_text(log)
        if result.returncode or any(x in log for x in ("SCRIPT ERROR","Parse Error","ERROR:","ObjectDB instances leaked")):raise ValueError("Native VAT fixture failed")
        metric=re.search(r"VAT_FIXTURE_METRICS (\{[^\n]+\})",log);batch=re.search((r"NATIVE_SPATIAL_VAT " if spatial else r"NATIVE_AMBIENT_BATCH ")+r"(\{[^\n]+\})",log)
        atlas=re.search(r"NATIVE_VAT_ATLAS (\{[^\n]+\})",log)
        if not metric or not batch or not atlas:raise ValueError("Missing native witnesses")
        binding=json.loads(atlas[1])
        if binding!={"dimensions":[64,64],"maps":2,"mipmaps":True,"uv_vertices":4}:raise ValueError("Incomplete native material binding")
        m=json.loads(metric[1]);b=json.loads(batch[1])
        paths=sorted(frames_dir.glob("frame*.png"))
        if len(paths)!=16 or m["instances"]!=expected or b["instances"]!=expected or b["max_transform_error"]>0.001 or not b["custom_data"] or b["cpu_per_frame_transform_updates"]!=0:raise ValueError("Native fixture count mismatch")
        if spatial and (b["cells"]<=1 or b["cell_m"]!=16 or not b["shared_material_clock"] or b["max_custom_error"]>.001):raise ValueError("Invalid spatial partition witness")
        def gray(path):
            raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-vf","scale=160:90","-f","rawvideo","-pix_fmt","gray","-"])
            if len(raw)!=14400:raise ValueError("Invalid raster")
            return raw
        a=gray(paths[3]);z=gray(paths[-1]);delta=sum(abs(x-y) for x,y in zip(a,z))/len(a)
        if delta<0.05 or max(a)-min(a)<8:raise ValueError("No visible animation")
        for i in (3,15):shutil.copy2(paths[i],out/f"frame-{i}.png")
        comparison=None
        if reference:
            differences=[]
            for i in (3,15):
                original=gray(reference/f"frame-{i}.png");current=gray(paths[i])
                differences.append(sum(abs(x-y) for x,y in zip(original,current))/len(original))
            if max(differences)>.25:raise ValueError("Partition changed abstract fixture pixels")
            comparison={"mean_luma_deltas":differences,"max_allowed":.25}
        culling=None
        if require_culling:
            prior=studio.read(reference/"acceptance.json")
            if prior.get("partitioned") or not prior.get("offscreen_panels") or prior.get("resolution")!=[320,180] or prior.get("frames")!=16 or prior["metrics"]["engine"]!=m["engine"]:raise ValueError("Incompatible monolithic reference")
            culling=culling_comparison(m,prior["metrics"])
        report={"status":"native-abstract-vat-fixture-pass","offscreen_panels":offscreen,"culling_comparison":culling,"partitioned":spatial,"comparison":comparison,"resolution":[320,180],"frames":16,"mean_pixel_delta":delta,"metrics":m,"batch":b,"surface_binding":binding,"native_rtx3060_verified":False,"publication_approved":False}
        produce.write_json(out/"acceptance.json",report);print(json.dumps(report))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--godot",required=True);p.add_argument("--spatial",action="store_true");p.add_argument("--reference",type=Path);p.add_argument("--offscreen",action="store_true");p.add_argument("--require-culling",action="store_true");a=p.parse_args();run(a.out.resolve(),a.godot,a.spatial,a.reference,a.offscreen,a.require_culling)
