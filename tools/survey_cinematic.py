"""Render a source-pinned modern Kalkriese regional survey crop with real height-following camera."""
import argparse,json,shutil,subprocess,tempfile
from pathlib import Path
import studio,terrain,forward_fixture
PIN="e3abd7c03951a9a9974a1a16397e1e2a78630de47703136125b37d364e9ee8fe"
def run(cmd,log):
    result=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=240)
    with log.open("a",encoding="utf-8") as f:f.write(result.stdout+result.stderr)
    if result.returncode or any(s in result.stdout+result.stderr for s in ("SCRIPT ERROR","Parse Error","ERROR:","ObjectDB instances leaked")):
        raise RuntimeError("Native survey study failed; inspect log")
    return result.stdout

def main(source,out,godot):
    path=source/"dgm1_32_438_5804_1_ni_2017.tif"
    if studio.digest(path)!=PIN:raise ValueError("Official tile changed; preserve accepted source")
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        temp=Path(tmp);project=temp/"project";shutil.copytree(studio.ROOT/"engine",project,ignore=shutil.ignore_patterns(".godot"))
        conf=project/"project.godot";conf.write_text(conf.read_text().replace("gl_compatibility","forward_plus").replace("1920","480").replace("1080","270"))
        # Technical crop inside the verified regional sample, no claim about historic events.
        record=terrain.build([path],project/"survey",2026,1,128,bounds=[438436,5804436,438565,5804565],acquisition=source/"acquisition.json")
        scenes=project/"scenes";scenes.mkdir()
        scene= '''[gd_scene load_steps=7 format=3]
[ext_resource type="Script" path="res://survey_study.gd" id="1"]
[ext_resource type="Script" path="res://survey_terrain.gd" id="2"]
[ext_resource type="Script" path="res://survey_surface.gd" id="3"]
[ext_resource type="Script" path="res://atmosphere.gd" id="4"]
[ext_resource type="ArrayMesh" path="res://survey/tile-00000-00000.obj" id="5"]
[sub_resource type="StandardMaterial3D" id="Ground"]
albedo_color = Color(0.29,0.25,0.17,1)
roughness = 0.92
[node name="SurveyStudy" type="Node3D"]
script = ExtResource("1")
[node name="Terrain" type="Node3D" parent="."]
script = ExtResource("2")
terrain_tiles = Array[Mesh]([ExtResource("5")])
ground_material = SubResource("Ground")
[node name="Surface" type="Node3D" parent="."]
script = ExtResource("3")
metadata_path = "res://survey/terrain.json"
grid_path = "res://survey/heights.f32"
[node name="Environment" type="WorldEnvironment" parent="."]
script = ExtResource("4")
fog_density = 0.002
fog_length = 180.0
[node name="Sun" type="DirectionalLight3D" parent="."]
rotation_degrees = Vector3(-30,-42,0)
light_energy = 1.4
shadow_enabled = true
[node name="Camera" type="Camera3D" parent="."]
current = true
fov = 58.0
far = 300.0
'''
        (scenes/"survey-study.tscn").write_text(scene)
        log=out/"native.log";log.write_text("")
        run([godot,"--headless","--path",project,"--editor","--import"],log)
        frames=temp/"frames";frames.mkdir()
        stdout=run([godot,"--path",project,"--rendering-method","forward_plus","--resolution","480x270","--write-movie",frames/"frame.png","--fixed-fps","30","--quit-after","12","res://cinematic.tscn","--","res://scenes/survey-study.tscn","0.4","308"],log)
        if "SURVEY_CAMERA_GROUND_CLEARANCE 8" not in stdout:raise ValueError("Missing camera clearance witness")
        paths=sorted(frames.glob("frame*.png"))
        if len(paths)!=12:raise ValueError("Frame count mismatch")
        a,first=forward_fixture.pixels(paths[0],"ffmpeg");b,last=forward_fixture.pixels(paths[-1],"ffmpeg")
        change=sum(abs(x-y) for x,y in zip(a,b))/len(a)
        if change<0.5:raise ValueError("Static survey footage")
        shutil.copy2(paths[0],out/"first.png");shutil.copy2(paths[-1],out/"last.png")
        run(["ffmpeg","-v","error","-y","-framerate","30","-i",frames/"frame%08d.png","-c:v","libx264","-pix_fmt","yuv420p",out/"survey-study.mp4"],log)
        shutil.copy2(project/"survey"/"terrain.json",out/"terrain.json")
        report={"status":"survey-render-candidate","source_sha256":PIN,"bounds":record["bounds"],"mesh_stride_m":1,"frames":12,"camera_clearance_m":8,"first":first,"last":last,"mean_pixel_delta":change,"video_sha256":studio.digest(out/"survey-study.mp4"),"historical_approved":False}
    (out/"acceptance.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--godot",required=True);a=p.parse_args();main(a.source.resolve(),a.out.resolve(),a.godot)
