"""Native isolated single neutral character VAT study, not historical production footage."""
import argparse,json,re,shutil,subprocess,tempfile
from pathlib import Path
import vat,studio,produce

def run(source,out,godot):
    record=vat.verify(source);sampling=studio.read(source/"blender-sampling.json")
    if studio.digest(source/"vat.json")!=sampling["vat_sha256"] or len(sampling["parts"])!=2 or record["triangles"]>1200 or any(p["moved_corners"]<5 for p in sampling["parts"]):raise ValueError("Incomplete multipart source")
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as temp:
        root=Path(temp);project=root/"project"
        shutil.copytree(studio.ROOT/"engine",project,ignore=shutil.ignore_patterns(".godot"))
        conf=project/"project.godot";conf.write_text(conf.read_text().replace("gl_compatibility","forward_plus").replace("1920","640").replace("1080","360"))
        shutil.copytree(source,project/"fixture-vat")
        shutil.copy2(studio.ROOT/"tests"/"multipart_vat_fixture.gd",project/"fixture.gd")
        (project/"fixture.tscn").write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://fixture.gd" id="1"]\n[node name="Fixture" type="Node3D"]\nscript = ExtResource("1")\n')
        frames=root/"frames";frames.mkdir()
        result=subprocess.run([godot,"--path",str(project),"--rendering-method","forward_plus","--audio-driver","Dummy","--resolution","640x360","--write-movie",str(frames/"frame.png"),"--fixed-fps","30","--quit-after","32","res://fixture.tscn"],capture_output=True,text=True,timeout=240)
        log=result.stdout+"\n"+result.stderr;(out/"native.log").write_text(log)
        if result.returncode or any(x in log for x in ("SCRIPT ERROR","Parse Error","ERROR:","ObjectDB instances leaked")):raise ValueError("Native multipart VAT fixture failed")
        witness=re.search(r"NATIVE_MULTIPART_LOAD (\{[^\n]+\})",log)
        if not witness or json.loads(witness[1])!={"vertices":record["width"],"triangles":record["triangles"],"samples":record["height"]}:raise ValueError("Native asset count mismatch")
        images=sorted(frames.glob("frame*.png"))
        if len(images)!=32:raise ValueError("Frame count mismatch")
        def gray(path):
            return subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-vf","scale=320:180","-f","rawvideo","-pix_fmt","gray","-"])
        a=gray(images[3]);z=gray(images[-1])
        if len(a)!=57600 or len(z)!=57600:raise ValueError("Invalid raster")
        delta=sum(abs(x-y) for x,y in zip(a,z))/len(a)
        if delta<.01:raise ValueError("No visible animation")
        for i in (3,31):shutil.copy2(images[i],out/f"frame-{i}.png")
        report={"status":"native-multipart-neutral-character-pass","frames":32,"resolution":[640,360],"mean_pixel_delta":delta,"source":sampling,"publication_approved":False}
        produce.write_json(out/"acceptance.json",report);print(json.dumps(report))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--godot",required=True);a=p.parse_args();run(a.source.resolve(),a.out.resolve(),a.godot)
