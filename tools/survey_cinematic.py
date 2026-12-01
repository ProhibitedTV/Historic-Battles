"""Render a source-pinned modern Kalkriese regional survey crop with real height-following camera."""
import argparse,json,shutil,subprocess,tempfile,math
from pathlib import Path
import studio,terrain,forward_fixture
PIN="e3abd7c03951a9a9974a1a16397e1e2a78630de47703136125b37d364e9ee8fe"
def run(cmd,log,timeout=240):
    result=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=timeout)
    with log.open("a",encoding="utf-8") as f:f.write(result.stdout+result.stderr)
    if result.returncode or any(s in result.stdout+result.stderr for s in ("SCRIPT ERROR","Parse Error","ERROR:","ObjectDB instances leaked")):
        print(result.stdout+result.stderr,flush=True)
        raise RuntimeError("Native survey study failed; inspect log")
    return result.stdout

def main(source,out,godot,soil=None,forest=None,frames_count=12,width=480,height=270,view=0):
    if not 12<=frames_count<=3600 or (width,height) not in {(480,270),(1280,720),(1920,1080)} or not 0<=view<=4:raise ValueError('Invalid study render settings')
    out.parent.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(out.parent).free<max(2*1024**3,frames_count*width*height*4):raise ValueError('Insufficient scratch for study frames')
    path=source/"dgm1_32_438_5804_1_ni_2017.tif"
    if studio.digest(path)!=PIN:raise ValueError("Official tile changed; preserve accepted source")
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        temp=Path(tmp);project=temp/"project";shutil.copytree(studio.ROOT/"engine",project,ignore=shutil.ignore_patterns(".godot"))
        conf=project/"project.godot";conf.write_text(conf.read_text().replace("gl_compatibility","forward_plus").replace("1920",str(width)).replace("1080",str(height)))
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
        material_record=None
        if soil is not None:
            material_record=studio.read(soil/"material.json")
            if material_record["status"]!="candidate":raise ValueError("Expected material candidate")
            expected={"basecolor.png","normal.png","roughness.png","height.png"}
            if set(material_record["files"])!=expected:raise ValueError("Incomplete PBR map set")
            material_dir=project/"soil";material_dir.mkdir()
            for name,h in material_record["files"].items():
                if studio.digest(soil/name)!=h:raise ValueError("Changed material candidate: "+name)
                shutil.copy2(soil/name,material_dir/name)
            scene=scene.replace("load_steps=7","load_steps=10").replace('[sub_resource type="StandardMaterial3D" id="Ground"]','[ext_resource type="Texture2D" path="res://soil/basecolor.png" id="6"]\n[ext_resource type="Texture2D" path="res://soil/normal.png" id="7"]\n[ext_resource type="Texture2D" path="res://soil/roughness.png" id="8"]\n[sub_resource type="StandardMaterial3D" id="Ground"]').replace("albedo_color = Color(0.29,0.25,0.17,1)\nroughness = 0.92","albedo_color = Color(1,1,1,1)\nalbedo_texture = ExtResource(\"6\")\nroughness = 1.0\nroughness_texture = ExtResource(\"8\")\nroughness_texture_channel = 0\nnormal_enabled = true\nnormal_texture = ExtResource(\"7\")")
        forest_record=None
        if forest is not None:
            from PIL import Image
            forest_record=studio.read(forest/"forest.json")
            if forest_record["status"]!="candidate" or not forest_record["trees"]:raise ValueError("Expected forest candidates")
            directory=project/"forest";directory.mkdir()
            resources=[];refs=[]
            for i,row in enumerate(forest_record["trees"]):
                name=studio.relative(row["file"]).as_posix()
                if "/" in name or studio.digest(forest/name)!=row["sha256"]:raise ValueError("Changed forest candidate")
                shutil.copy2(forest/name,directory/name)
                ident=str(20+i)
                resources.append(f'[ext_resource type="PackedScene" path="res://forest/{name}" id="{ident}"]')
                refs.append(f'ExtResource("{ident}")')
            # Deliberately illustrative uniform study mask, not an inferred historical vegetation map.
            Image.new("RGB",(64,64),(180,180,180)).save(directory/"study-mask.png")
            resources.append('[ext_resource type="Texture2D" path="res://forest/study-mask.png" id="90"]')
            import re
            scene=re.sub(r"load_steps=(\d+)",lambda m:"load_steps="+str(int(m[1])+len(resources)),scene,count=1)
            scene=scene.replace('[sub_resource type="StandardMaterial3D" id="Ground"]',"\n".join(resources)+'\n[sub_resource type="StandardMaterial3D" id="Ground"]')
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\nallow_candidate_vegetation = true\ncandidate_tree_scenes = Array[PackedScene](['+",".join(refs)+'])\nplacement_mask = ExtResource("90")\ncandidate_tree_count = 100')
        if view:
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\nview_preset = '+str(view))
        if frames_count!=12:
            scene+='\n[node name="StudyLabel" type="CanvasLayer" parent="."]\n[node name="Label" type="Label" parent="StudyLabel"]\noffset_left = 24.0\noffset_top = 20.0\ntext = "MODERN SURVEY / ILLUSTRATIVE LANDSCAPE STUDY"\ntheme_override_colors/font_shadow_color = Color(0,0,0,1)\ntheme_override_constants/shadow_offset_x = 2\ntheme_override_constants/shadow_offset_y = 2\ntheme_override_font_sizes/font_size = 18\n'
        (scenes/"survey-study.tscn").write_text(scene)
        log=out/"native.log";log.write_text("")
        # GLB editor thumbnails require real texture storage; the dummy headless renderer
        # emits null texture errors after successful GLB import. Keep strict error checking.
        import_cmd=[godot,"--audio-driver","Dummy","--rendering-method","gl_compatibility","--path",project,"--editor","--import"] if forest_record else [godot,"--headless","--path",project,"--editor","--import"]
        run(import_cmd,log)
        frames=temp/"frames";frames.mkdir()
        stdout=run([godot,"--path",project,"--rendering-method","forward_plus","--resolution",f"{width}x{height}","--write-movie",frames/"frame.png","--fixed-fps","30","--quit-after",str(frames_count),"res://cinematic.tscn","--","res://scenes/survey-study.tscn",str(frames_count/30),"308"],log,timeout=max(240,frames_count*10))
        import re
        witness=re.search(r"SURVEY_CAMERA_GROUND_CLEARANCE ([0-9.]+)",stdout)
        if not witness or abs(float(witness[1])-[8,14,3,6,18][view])>0.001:raise ValueError("Camera clearance witness mismatch")
        tree_instances=0
        if forest_record:
            import re
            witness=re.search(r"SURVEY_TREE_INSTANCES (\d+)",stdout)
            if not witness or int(witness[1])<8:raise ValueError("Missing tree placement witness")
            tree_instances=int(witness[1])
        paths=sorted(frames.glob("frame*.png"))
        if len(paths)!=frames_count:raise ValueError("Frame count mismatch")
        a,first=forward_fixture.pixels(paths[0],"ffmpeg");b,last=forward_fixture.pixels(paths[-1],"ffmpeg")
        change=sum(abs(x-y) for x,y in zip(a,b))/len(a)
        if change<0.5:raise ValueError("Static survey footage")
        shutil.copy2(paths[0],out/"first.png");shutil.copy2(paths[-1],out/"last.png")
        run(["ffmpeg","-v","error","-y","-framerate","30","-i",frames/"frame%08d.png","-c:v","libx264","-pix_fmt","yuv420p",out/"survey-study.mp4"],log)
        shutil.copy2(project/"survey"/"terrain.json",out/"terrain.json")
        report={"status":"survey-render-candidate","source_sha256":PIN,"bounds":record["bounds"],"mesh_stride_m":1,"frames":frames_count,"resolution":[width,height],"view_preset":view,"camera_clearance_m":[8,14,3,6,18][view],"first":first,"last":last,"mean_pixel_delta":change,"video_sha256":studio.digest(out/"survey-study.mp4"),"historical_approved":False,"material_candidate":material_record,"forest_candidate":forest_record,"tree_instances":tree_instances}
    (out/"acceptance.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--godot",required=True);p.add_argument("--soil",type=Path);p.add_argument("--forest",type=Path);p.add_argument("--frames",type=int,default=12);p.add_argument("--width",type=int,default=480);p.add_argument("--height",type=int,default=270);p.add_argument("--view",type=int,default=0);a=p.parse_args();main(a.source.resolve(),a.out.resolve(),a.godot,a.soil.resolve() if a.soil else None,a.forest.resolve() if a.forest else None,a.frames,a.width,a.height,a.view)
