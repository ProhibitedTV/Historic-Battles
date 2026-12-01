"""Compare native visibility dependencies against identical abstract static reference geometry."""
import argparse,json,re,shutil,subprocess,tempfile
from pathlib import Path
import studio,produce

def run(out,godot):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as temp:
        root=Path(temp);project=root/"project"
        shutil.copytree(studio.ROOT/"engine",project,ignore=shutil.ignore_patterns(".godot"))
        conf=project/"project.godot"
        conf.write_text(conf.read_text().replace("gl_compatibility","forward_plus").replace("1920","320").replace("1080","180"))
        shutil.copy2(studio.ROOT/"tests"/"native_hlod_fixture.gd",project/"fixture.gd")
        (project/"fixture.tscn").write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://fixture.gd" id="1"]\n[node name="Fixture" type="Node3D"]\nscript = ExtResource("1")\n')
        results={}
        pictures={}
        for mode in ("reference","hlod"):
            folder=root/mode;folder.mkdir()
            result=subprocess.run([godot,"--path",str(project),"--rendering-method","forward_plus","--audio-driver","Dummy","--resolution","320x180","--write-movie",str(folder/"frame.png"),"--fixed-fps","30","--quit-after","24","res://fixture.tscn",*(["--","--hlod"] if mode=="hlod" else [])],capture_output=True,text=True,timeout=180)
            log=result.stdout+"\n"+result.stderr;(out/f"{mode}.log").write_text(log)
            if result.returncode or any(x in log for x in ("SCRIPT ERROR","Parse Error","ERROR:","ObjectDB instances leaked")):raise ValueError("Native HLOD fixture failed: "+mode)
            rows=[json.loads(x) for x in re.findall(r"NATIVE_HLOD_SAMPLE (\{[^\n]+\})",log)]
            if [r["frame"] for r in rows]!=[6,14,22] or [r["distance"] for r in rows]!=[3,12,3] or any(r["primitives"]<=0 for r in rows):raise ValueError("Native HLOD sample mismatch")
            if mode=="hlod":
                match=re.search(r"NATIVE_HLOD_BINDING (\{[^\n]+\})",log)
                if not match:raise ValueError("Missing native dependency witness")
                binding=json.loads(match[1])
                if binding["distance"]!=7 or binding["margin"]!=.5 or binding["fade_mode"]!=0 or not binding["dependency"]:raise ValueError("Invalid native dependency")
            frames=sorted(folder.glob("frame*.png"))
            if len(frames)!=24:raise ValueError("Native frame count mismatch")
            results[mode]=rows
            pictures[mode]=[]
            for i in (5,13,21):
                raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(frames[i]),"-f","rawvideo","-pix_fmt","rgb24","-"])
                if len(raw)!=320*180*3 or max(raw)-min(raw)<20:raise ValueError("Invalid reference picture")
                pictures[mode].append(raw)
                shutil.copy2(frames[i],out/f"{mode}-{i}.png")
        base=results["reference"];lod=results["hlod"]
        if any(lod[i]["primitives"]!=base[i]["primitives"] for i in (0,2)):raise ValueError("Near representation was not preserved/restored")
        if not 0<lod[1]["primitives"]<base[1]["primitives"]:raise ValueError("Native distant proxy did not reduce geometry")
        differences=[sum(abs(x-y) for x,y in zip(a,b))/len(a) for a,b in zip(pictures["reference"],pictures["hlod"])]
        if max(differences)>.2:raise ValueError("Native HLOD sample differs from reference")
        report={"status":"native-static-hlod-pass","resolution":[320,180],"frames_per_mode":24,"binding":binding,"reference":base,"hlod":lod,"mean_rgb_deltas":differences,"distant_primitive_reduction":1-lod[1]["primitives"]/base[1]["primitives"],"publication_approved":False,"rtx3060_verified":False}
        produce.write_json(out/"acceptance.json",report);print(json.dumps(report))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--godot",required=True);p.add_argument("--out",required=True,type=Path);a=p.parse_args();run(a.out.resolve(),a.godot)
