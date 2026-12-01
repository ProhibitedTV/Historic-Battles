"""Render a measured neutral human candidate crowd, not a reconstructed battle.
One repeated asset proves the native batching path, not distinct approved identities.
"""
import argparse,json,math,os,re,shutil,statistics,subprocess,tempfile,time
from pathlib import Path
import studio,produce,vat,art,survey_cinematic

def witness(log,tag):
    matches=re.findall(re.escape(tag)+r" (\{[^\n]+\})",log)
    if len(matches)!=1:raise ValueError("Missing/duplicate native witness "+tag)
    return json.loads(matches[0])

def validate(log,record,count,cell_m):
    if any(x in log for x in ("SCRIPT ERROR","Parse Error","ERROR:","ObjectDB instances leaked","resources still in use")):
        raise ValueError("Native crowd reported errors")
    a=witness(log,"NEUTRAL_CROWD_ASSET")
    b=witness(log,"NATIVE_SPATIAL_VAT")
    m=witness(log,"NEUTRAL_CROWD_METRICS")
    if a!={"triangles":record["triangles"],"vertices":record["width"],"samples":record["height"],"count":count}:
        raise ValueError("Native geometry count mismatch")
    if b["instances"]!=count or m["instances"]!=count or b["cells"]<2 or b["cell_m"]!=cell_m or b["max_transform_error"]>.001 or b["max_custom_error"]>.001 or b["cpu_per_frame_transform_updates"]!=0 or not b["custom_data"] or not b["shared_material_clock"]:
        raise ValueError("Native spatial assignment mismatch")
    if any(not math.isfinite(m[k]) or m[k]<=0 for k in ("rendered_primitives","draw_calls","video_memory_bytes")):
        raise ValueError("Native rendering counters missing")
    ms=m["frame_samples_ms"]
    if len(ms)!=8 or any(not math.isfinite(t) or t<=0 for t in ms):raise ValueError("Missing frame timings")
    return {"asset":a,"batch":b,"metrics":m,"median_frame_interval_ms":statistics.median(ms),
        "max_frame_interval_ms":max(ms),"asset_triangle_inventory":record["triangles"]*count}

def verify_foreground(source):
    record=studio.read(source/"stage.json")
    for name,key in (("candidate.glb","geometry_sha256"),("cloth.png","cloth_sha256"),("cloth-normal.png","cloth_normal_sha256")):
        if studio.digest(source/name)!=record[key]:raise ValueError("Foreground input checksum mismatch: "+name)
    geometry=art.glb(source/"candidate.glb")
    if geometry["skins"]<1 or geometry["animations"]<1 or geometry["meshes"]<2:
        raise ValueError("Foreground must retain skeletal body and garment")
    return record

def validate_foreground(log):
    if any(x not in log for x in ("CHARACTER_CLOTH_BOUND 1","CHARACTER_WEAVE_NORMAL_BOUND","CHARACTER_SKIN_SCATTER_BOUND")):
        raise ValueError("Foreground material witnesses missing")
    f=witness(log,"NEUTRAL_FOREGROUND")
    if f["actors"]!=1 or f["bones"]<1 or f["changed_bones"]<1 or f["projected_height_px"]<180 or f["minimum_distance_m"]>12 or not f["in_front_of_camera"]:
        raise ValueError("Foreground skeletal performance or camera coverage missing")
    return f

def native_command(godot,*args):
    # The configured WSL bridge already translates explicit Windows paths.
    # Also route direct Windows executables through the same adapter.
    if os.name!="nt" and str(godot).lower().endswith(".exe"):
        import godot_wsl_bridge as bridge
        return [str(godot),*bridge.translated(list(map(str,args)),bridge.windows_path)]
    return [str(godot),*map(str,args)]

def run(source,out,godot,count,width,height,cell_m,ffmpeg="ffmpeg",timeout=900,foreground=None):
    if count not in (1024,10000,38720,40000) or (width,height) not in ((640,360),(1920,1080),(3840,2160)) or not math.isfinite(cell_m) or not 2<=cell_m<=64:
        raise ValueError("Invalid neutral study configuration")
    record=vat.verify(source)
    sampling=studio.read(source/"blender-sampling.json")
    distant=count>=38720 or record["triangles"]<=160
    if count>=38720 and record["triangles"]>160:raise ValueError("Full population study requires <=160 triangle distant representation")
    if studio.digest(source/"vat.json")!=sampling["vat_sha256"] or len(sampling["parts"])!=2 or record["triangles"]>1200 or any(p["moved_corners"]<(3 if distant else 5) for p in sampling["parts"]):
        raise ValueError("Expected verified multipart body/garment animation candidate")
    foreground_record=verify_foreground(foreground) if foreground is not None else None
    if out.exists():raise ValueError("Use a new study output; preserve previous evidence")
    out.mkdir(parents=True)
    with tempfile.TemporaryDirectory(dir=out) as temp:
        root=Path(temp);project=root/"project"
        survey_cinematic.copy_tree_bytes(studio.ROOT/"engine",project)
        conf=project/"project.godot"
        conf.write_text(conf.read_text().replace("gl_compatibility","forward_plus").replace("1920",str(width)).replace("1080",str(height)))
        survey_cinematic.copy_tree_bytes(source,project/"fixture-vat")
        shutil.copyfile(studio.ROOT/"tests"/"neutral_crowd_fixture.gd",project/"fixture.gd")
        if foreground_record:
            for name in ("candidate.glb","cloth.png","cloth-normal.png"):
                shutil.copyfile(foreground/name,project/name)
            survey_cinematic.run(native_command(godot,"--path",project,"--rendering-method","forward_plus","--audio-driver","Dummy","--editor","--import"),out/"import.log",timeout=timeout)
            if any(x in (out/"import.log").read_text(errors="replace") for x in ("SCRIPT ERROR","Parse Error","ERROR:","ObjectDB instances leaked")):
                raise ValueError("Native foreground import failed")
        produce.write_json(project/"crowd-study.json",{"count":count,"cell_m":cell_m,"foreground":bool(foreground_record),"distant":distant})
        (project/"fixture.tscn").write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://fixture.gd" id="1"]\n[node name="Fixture" type="Node3D"]\nscript = ExtResource("1")\n')
        frames=root/"frames";frames.mkdir()
        cmd=native_command(godot,"--path",project,"--rendering-method","forward_plus","--audio-driver","Dummy","--resolution",f"{width}x{height}","--write-movie",frames/"frame.png","--fixed-fps","30","--quit-after","12","res://fixture.tscn")
        started=time.monotonic()
        survey_cinematic.run(cmd,out/"native.log",timeout=timeout)
        elapsed=time.monotonic()-started
        log=(out/"native.log").read_text(errors="replace")
        native=validate(log,record,count,cell_m)
        if foreground_record:
            native["foreground"]=validate_foreground(log)
            native["foreground_source_sha256"]=foreground_record["geometry_sha256"]
        images=sorted(frames.glob("frame*.png"))
        if len(images)!=12:raise ValueError("Native frame count mismatch")
        def gray(path):
            raw=subprocess.check_output([ffmpeg,"-nostdin","-v","error","-i",str(path),"-vf","scale=320:180","-f","rawvideo","-pix_fmt","gray","-"])
            if len(raw)!=57600:raise ValueError("Invalid raster")
            return raw
        for index,name in ((3,"first.png"),(11,"last.png")):
            # PNG IHDR dimensions are authoritative, not command-line intent.
            import struct
            with images[index].open("rb") as f:header=f.read(24)
            if header[:8]!=b"\x89PNG\r\n\x1a\n" or struct.unpack(">II",header[16:24])!=(width,height):
                raise ValueError("Native raster dimensions mismatch")
            shutil.copyfile(images[index],out/name)
        a,z=gray(out/"first.png"),gray(out/"last.png")
        delta=sum(abs(x-y) for x,y in zip(a,z))/len(a)
        if max(a)-min(a)<8:raise ValueError("No visible contrast")
        if foreground_record and delta<=0.01:raise ValueError("No visible change in mixed character study")
        result={"status":"native-neutral-candidate-load-test","resolution":[width,height],"frames":12,
            "elapsed_seconds":elapsed,"mean_luma_delta":delta,"source_vat_sha256":studio.digest(source/"vat.json"),
            "repeated_candidate_meshes":count,"full_skeletal_candidate_actors":int(bool(foreground_record)),"distinct_approved_human_identities":0,
            "representation":"distant-160" if distant else "far-1200","all_instances_visible_verified":False,"historical_scene":False,"production_approved":False,
            "files":{n:studio.digest(out/n) for n in ("first.png","last.png","native.log")},**native}
        produce.write_json(out/"acceptance.json",result)
        return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--godot",required=True);p.add_argument("--count",type=int,default=1024)
    p.add_argument("--width",type=int,default=1920);p.add_argument("--height",type=int,default=1080)
    p.add_argument("--cell-m",type=float,default=16.0);p.add_argument("--ffmpeg",default="ffmpeg")
    p.add_argument("--foreground",type=Path,help="Verified staged skeletal body/garment candidate")
    p.add_argument("--idle-confirmed",action="store_true")
    a=p.parse_args()
    if not a.idle_confirmed:p.error("Confirm all other GPU jobs are idle")
    lock=Path.home()/".historic-battles-anubis.lock"
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    try:
        os.write(fd,str(os.getpid()).encode());os.close(fd)
        print(json.dumps(run(a.source.resolve(),a.out.resolve(),a.godot,a.count,a.width,a.height,a.cell_m,a.ffmpeg,foreground=a.foreground.resolve() if a.foreground else None),indent=2))
    finally:lock.unlink()
