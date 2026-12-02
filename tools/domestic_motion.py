"""Native moving domestic candidate; standalone, not a completed editorial shot."""
import argparse,json,shutil,subprocess,tempfile,re
from pathlib import Path
import studio,produce,render_finish,frame_audit,survey_cinematic as survey
import film_pipeline as fp
from archaeology_night import stage_bytes
def run(out,scratch,godot,view,frames):
    if out.exists():raise ValueError("Preserve prior candidate")
    if view not in ("exterior","interior") or not 48<=frames<=1200:raise ValueError("Invalid motion order")
    if not scratch.is_dir() or out.resolve()==scratch.resolve() or scratch.resolve() in out.resolve().parents or out.resolve() in scratch.resolve().parents:raise ValueError("Separate scratch and output required")
    if shutil.disk_usage(scratch).free<3*1024**3+(frames+16)*1920*1080*4:raise ValueError("Insufficient scratch")
    if not subprocess.check_output([godot,"--version"],text=True).strip().startswith("4.7.2.stable"):raise ValueError("Exact native engine required")
    render_finish.preflight("ffmpeg")
    out.mkdir(parents=True);log=out/"native.log"
    source=studio.ROOT/"engine/art/domestic"
    pins={p.relative_to(source).as_posix():studio.digest(p) for p in sorted(source.rglob("*")) if p.is_file()}
    with tempfile.TemporaryDirectory(prefix="domestic-motion-",dir=scratch) as td:
        root=Path(td);project=root/"project";project.mkdir();capture=root/"frames";capture.mkdir()
        stage_bytes(source,project/"art/domestic")
        shutil.copyfile(studio.ROOT/"tools/domestic_motion.gd",project/"motion.gd")
        (project/"project.godot").write_text('[application]\nconfig/name="Domestic moving candidate"\n[display]\nwindow/size/viewport_width=1920\nwindow/size/viewport_height=1080\n[rendering]\nrenderer/rendering_method="forward_plus"\n'+render_finish.settings_text())
        (project/"motion.tscn").write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://motion.gd" id="1"]\n[node name="Motion" type="Node3D"]\nscript = ExtResource("1")\n')
        survey.run([godot,"--headless","--path",project,"--editor","--import","--audio-driver","Dummy"],log,timeout=600)
        count=frames+render_finish.WARMUP
        stdout=survey.run([godot,"--path",project,"--rendering-method","forward_plus","--audio-driver","Dummy","--resolution","1920x1080","--write-movie",capture/"frame.png","--fixed-fps","30","--quit-after",str(count),"res://motion.tscn","--",view,str(frames)],log,timeout=survey.render_timeout(count))
        def record(tag):
            m=re.findall(tag+r" (\{[^\n]+\})",stdout)
            if len(m)!=1:raise ValueError("Missing native "+tag)
            return json.loads(m[0])
        runtime=record("NATIVE_RENDER_SETTINGS");render_finish.validate_runtime(runtime)
        path=record("DOMESTIC_CAMERA_PATH")
        if path["view"]!=view or path["intersection_count"]!=0 or path["triangle_segment_tests"]<=0 or path["travel_m"]<.5:raise ValueError("Missing camera path evidence")
        if "NATIVE_RENDER_WARMUP_COMPLETE" not in stdout or f"DOMESTIC_MOTION_COMPLETE {frames}" not in stdout:raise ValueError("Incomplete native motion clock")
        pngs=sorted(capture.glob("frame*.png"))
        if [p.name for p in pngs]!=[f"frame{i:08d}.png" for i in range(count)]:raise ValueError("Incomplete PNG sequence")
        clip=out/"domestic-motion.mp4"
        survey.run(render_finish.encode_args("ffmpeg",capture/"frame%08d.png",clip,frames,render_finish.WARMUP),log,timeout=max(240,frames*10))
        fp.video_only({"ffprobe":"ffprobe"},clip,frames,1920,1080)
        stream=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_streams","-of","json",clip],text=True))["streams"][0]
        audit=frame_audit.decode(clip,frames);audit["review_sheet"]=frame_audit.contact_sheet(pngs[render_finish.WARMUP:],out/"review-sheet.png")
        frame_audit.validate(audit,clip,frames)
        produce.write_json(out/"receipt.json",{"view":view,"frames":frames,"fps":30,"resolution":[1920,1080],"source_revision":fp.tracked_revision(),"source_files":pins,"camera_path":path,"video_sha256":studio.digest(clip),"frame_audit":audit,"color":render_finish.verify_color(stream),"warmup":runtime,"editorial_bound":False,"historical_approved":False,"visual_approved":False,"publication_approved":False})
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--scratch",type=Path,required=True);p.add_argument("--godot",required=True);p.add_argument("--view",choices=("exterior","interior"),required=True);p.add_argument("--frames",type=int,required=True);a=p.parse_args()
    run(a.out.resolve(),a.scratch.resolve(),a.godot,a.view,a.frames)
