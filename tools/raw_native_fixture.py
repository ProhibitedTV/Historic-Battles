"""Isolated native MovieMaker equivalence fixture. Never modifies engine/."""
import argparse,json,shutil,subprocess,time,os
from pathlib import Path
import studio,verify_raw_capture
COUNT=12
def run(godot,out,renderer="gl_compatibility",library=None,width=320,height=180):
    if (width,height) not in ((320,180),(3840,2160)):raise ValueError("Unsupported comparison raster")
    windows=os.name=="nt" or godot.suffix.lower()==".exe"
    def native(args):
        if windows and os.name!="nt":
            import godot_wsl_bridge as bridge
            return [args[0],*bridge.translated(args[1:],bridge.windows_path)]
        return args
    out.mkdir(parents=True)
    root=studio.ROOT/"experimental/raw_capture"
    libs=[library] if library else list((root/"bin").glob("*.so"))
    if len(libs)!=1:raise ValueError("Expected exactly one compiled library")
    times={}
    for kind in ("png","raw"):
        project=out/kind;project.mkdir()
        (project/"project.godot").write_text('[application]\nconfig/name="Isolated Capture"\nrun/main_scene="res://fixture.tscn"\n[display]\nwindow/size/viewport_width='+str(width)+'\nwindow/size/viewport_height='+str(height)+'\n[rendering]\nrenderer/rendering_method="'+renderer+'"\n')
        (project/"fixture.tscn").write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://fixture.gd" id="1"]\n[node name="Fixture" type="Node2D"]\nscript = ExtResource("1")\n')
        (project/"fixture.gd").write_text('extends Node2D\nvar n := 0\nfunc _process(_delta: float) -> void:\n\tn+=1\n\tqueue_redraw()\nfunc _draw() -> void:\n\tdraw_rect(Rect2(Vector2.ZERO,get_viewport_rect().size),Color(0.18,0.26,0.35))\n\tdraw_circle(Vector2((50+n*5)*get_viewport_rect().size.x/320.0,get_viewport_rect().size.y/2),28*get_viewport_rect().size.x/320.0,Color(0.9,0.3,0.16))\n')
        if kind=="raw":
            (project/"bin").mkdir()
            shutil.copyfile(libs[0],project/"bin"/libs[0].name)
            (project/"capture.gdextension").write_text('[configuration]\nentry_symbol = "hb_raw_capture_init"\ncompatibility_minimum = "4.4"\nreloadable = false\n[libraries]\n'+('windows' if windows else 'linux')+'.debug.x86_64 = "res://bin/'+libs[0].name+'"\n')
        capture=project/("frame.png" if kind=="png" else "frame.hbrgba")
        commands=[[str(godot),"--verbose","--headless","--path",str(project),"--editor","--import"],([] if windows else ["xvfb-run","-a"])+[str(godot),"--verbose","--path",str(project),"--rendering-method",renderer,"--audio-driver","Dummy","--resolution",f"{width}x{height}","--write-movie",str(capture),"--fixed-fps","30","--quit-after",str(COUNT)]]
        for i,cmd in enumerate(commands):
            start=time.monotonic()
            env=os.environ.copy();env.pop("HB_RAW_CAPTURE_RUN",None)
            if kind=="raw" and i==1:
                env["HB_RAW_CAPTURE_RUN"]="1"
                if windows and os.name!="nt":env["WSLENV"]=":".join(filter(None,[env.get("WSLENV"),"HB_RAW_CAPTURE_RUN/u"]))
            result=subprocess.run(native(cmd) if windows else cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=900,env=env)
            (project/f"native-{i}.log").write_text(result.stdout)
            print(result.stdout,flush=True)
            if result.returncode or any(x in result.stdout for x in ("SCRIPT ERROR","ERROR:","ObjectDB instances leaked","resources still in use")):raise RuntimeError(f"Native capture fixture failed: {kind}, step={i}, returncode={result.returncode}, log={project}/native-{i}.log")
            if i==1:times[kind]=time.monotonic()-start
    report=verify_raw_capture.verify(out/"raw/frame.hbrgba",out/"png",COUNT)
    report["wall_seconds"]=times
    if report["resolution"]!=[width,height]:raise ValueError("Unexpected native raster")
    report["scope"]=f"{width}x{height} "+renderer+", includes process startup; not Anubis throughput"
    (out/"receipt.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--godot",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--renderer",choices=("gl_compatibility","forward_plus"),default="gl_compatibility");p.add_argument("--library",type=Path);a=p.parse_args();run(a.godot.resolve(),a.out.resolve(),a.renderer,a.library.resolve() if a.library else None)
