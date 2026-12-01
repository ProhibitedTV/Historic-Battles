"""Native Forward+ portrait-scale character study using an explicitly staged cloth map."""
import argparse,json,shutil,tempfile,subprocess
from pathlib import Path
import studio,produce,survey_cinematic,forward_fixture

def main(source,out,godot,closeup=False):
    width,height=(1920,1080) if closeup else (640,360)
    record=studio.read(source/"stage.json")
    if studio.digest(source/"candidate.glb")!=record["geometry_sha256"] or studio.digest(source/"cloth.png")!=record["cloth_sha256"]:raise ValueError("Staged character changed")
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as t:
        p=Path(t);project=p/"project";survey_cinematic.copy_tree_bytes(studio.ROOT/"engine",project)
        conf=project/"project.godot";conf.write_text(conf.read_text().replace("gl_compatibility","forward_plus").replace("1920",str(width)).replace("1080",str(height)))
        if studio.digest(source/"cloth-normal.png")!=record["cloth_normal_sha256"]:raise ValueError("Cloth normal changed")
        for name in ("candidate.glb","cloth.png","cloth-normal.png"):shutil.copyfile(source/name,project/name)
        scenes=project/"scenes";scenes.mkdir()
        (scenes/"character-study.tscn").write_text('''[gd_scene load_steps=8 format=3]
[ext_resource type="Script" path="res://character_study.gd" id="1"]
[ext_resource type="PackedScene" path="res://candidate.glb" id="2"]
[ext_resource type="Texture2D" path="res://cloth.png" id="3"]
[ext_resource type="Script" path="res://atmosphere.gd" id="4"]
[ext_resource type="Texture2D" path="res://cloth-normal.png" id="5"]
[sub_resource type="StandardMaterial3D" id="FloorMaterial"]
albedo_color = Color(0.16,0.18,0.15,1)
roughness = 0.95
[sub_resource type="PlaneMesh" id="Floor"]
material = SubResource("FloorMaterial")
size = Vector2(12,12)
[node name="CharacterStudy" type="Node3D"]
script = ExtResource("1")
actor_scene = ExtResource("2")
cloth_texture = ExtResource("3")
cloth_normal = ExtResource("5")
[node name="Environment" type="WorldEnvironment" parent="."]
script = ExtResource("4")
fog_density = 0.001
[node name="Sun" type="DirectionalLight3D" parent="."]
rotation_degrees = Vector3(-40,-35,0)
light_energy = 1.25
shadow_enabled = true
[node name="Ground" type="MeshInstance3D" parent="."]
mesh = SubResource("Floor")
[node name="Camera" type="Camera3D" parent="."]
position = Vector3(0,1.12,2.9)
current = true
fov = 38
[node name="CandidateLabel" type="CanvasLayer" parent="."]
[node name="Label" type="Label" parent="CandidateLabel"]
offset_left = 12
offset_top = 12
text = "COSTUME / ANIMATION ENGINEERING STUDY"
''')
        extra={}
        if record.get("eyes"):extra["eye_texture"]=("eyes.png",record["eyes"]["sha256"])
        if record.get("skin_microdetail"):
            for prop,name in (("skin_color","skin-color.png"),("skin_normal","skin-normal.png"),("skin_roughness","skin-roughness.png")):extra[prop]=(name,record["skin_microdetail"]["files"][name])
        if extra:
            scene_path=scenes/"character-study.tscn";scene=scene_path.read_text()
            resources=[];bindings=[]
            for ident,(prop,(name,pin)) in enumerate(extra.items(),start=10):
                if studio.digest(source/name)!=pin:raise ValueError("Changed portrait map "+name)
                shutil.copyfile(source/name,project/name)
                resources.append(f'[ext_resource type="Texture2D" path="res://{name}" id="{ident}"]')
                bindings.append(f'{prop} = ExtResource("{ident}")')
            scene=scene.replace("load_steps=8","load_steps="+str(8+len(extra))).replace('[sub_resource type="StandardMaterial3D" id="FloorMaterial"]',"\n".join(resources)+'\n[sub_resource type="StandardMaterial3D" id="FloorMaterial"]').replace('cloth_normal = ExtResource("5")','cloth_normal = ExtResource("5")\n'+"\n".join(bindings))
            scene_path.write_text(scene)
        if closeup:
            fit=record["eyes"]["source_witness"]["fit_survey"]
            center=sum(row["center_m"][2] for row in fit["sockets"].values())/2
            scene_path=scenes/"character-study.tscn"
            scene=scene_path.read_text().replace("position = Vector3(0,1.12,2.9)",f"position = Vector3(0,{center:.6f},0.72)").replace("fov = 38","fov = 28").replace("COSTUME / ANIMATION ENGINEERING STUDY","EYELID / FACE MATERIAL REVIEW")
            scene_path.write_text(scene)
        log=out/"native.log";log.write_text("")
        survey_cinematic.run([godot,"--audio-driver","Dummy","--rendering-method","forward_plus","--path",project,"--editor","--import"],log)
        frames=p/"frames";frames.mkdir()
        stdout=survey_cinematic.run([godot,"--audio-driver","Dummy","--rendering-method","forward_plus","--path",project,"--resolution",f"{width}x{height}","--write-movie",frames/"frame.png","--fixed-fps","30","--quit-after","36","res://cinematic.tscn","--","res://scenes/character-study.tscn","1.2","308"],log,timeout=900 if closeup else 240)
        if any(x not in stdout for x in ("CHARACTER_CLOTH_BOUND 1","CHARACTER_WEAVE_NORMAL_BOUND","CHARACTER_SKIN_SCATTER_BOUND")):raise ValueError("Missing native cloth witness")
        if record.get("eyes") and ("CHARACTER_SOURCED_EYES_BOUND 1" not in stdout or "CHARACTER_EYE_SOURCE_ALPHA_BOUND 0.5" not in stdout):raise ValueError("Missing native source-alpha eye binding")
        if record.get("skin_microdetail") and "CHARACTER_SKIN_MICRODETAIL_BOUND" not in stdout:raise ValueError("Missing native skin maps")
        if record.get("facial_pigmentation") and "CHARACTER_FACIAL_PIGMENT_BOUND " not in stdout:raise ValueError("Missing native facial pigmentation")
        if record.get("brow_witness") and "CHARACTER_BROW_FIBERS_BOUND "+str(record["brow_witness"]["triangles"]) not in stdout:raise ValueError("Missing native geometric eyebrow witness")
        if record.get("hair_witness"):
            witnesses=[json.loads(l.split("CHARACTER_STRAND_HAIR_BOUND ",1)[1]) for l in stdout.splitlines() if "CHARACTER_STRAND_HAIR_BOUND " in l]
            if witnesses!=[{"surfaces":4,"triangles":record["hair_witness"]["triangles"]}]:raise ValueError("Missing full native hair geometry witness")
        paths=sorted(frames.glob("frame*.png"))
        if len(paths)!=36:raise ValueError("Unexpected frame sequence")
        first,a=forward_fixture.pixels(paths[0],"ffmpeg");last,b=forward_fixture.pixels(paths[-1],"ffmpeg")
        change=sum(abs(x-y) for x,y in zip(first,last))/len(first)
        if change<0.05:raise ValueError("No character movement in fixed camera")
        pupil_review=None
        if closeup:
            from PIL import Image
            import math
            fit=record["eyes"]["source_witness"]["fit_survey"]
            image=Image.open(paths[0]).convert("RGB")
            pupil_review={}
            # The fixed camera looks toward -Z with a 28 degree vertical FOV.
            # A broad 48px square around the authored pupil projection admits
            # small pose offsets but excludes most skin and background.
            for side,row in fit["sockets"].items():
                x,y,z=row["center_m"]
                distance=.72+y
                scale=height/(2*math.tan(math.radians(14))*distance)
                cx=round(width/2+x*scale);cy=height//2
                pixels=list(image.crop((cx-24,cy-24,cx+24,cy+24)).getdata())
                dark=sum(max(rgb)<80 for rgb in pixels)
                iris=sum(rr>gg*1.25 and rr>bb*1.3 and rr<165 and gg<100 and bb<85 for rr,gg,bb in pixels)
                if dark<12 or iris<12:raise ValueError("No visible pupil/iris evidence: "+str((side,cx,cy,dark,iris)))
                pupil_review[side]={"center_px":[cx,cy],"dark_pixels":dark,"brown_pixels":iris,"window_px":48}
        for name,path in (("first.png",paths[0]),("last.png",paths[-1])):shutil.copyfile(path,out/name)
        video=out/"character-study.mp4"
        survey_cinematic.run(["ffmpeg","-v","error","-y","-framerate","30","-i",frames/"frame%08d.png","-c:v","libx264","-crf","17","-pix_fmt","yuv420p",video],log)
        result={"status":"native-character-study","frames":36,"resolution":[width,height],"closeup":closeup,"mean_pixel_delta":change,"first":a,"last":b,"source":record,"video_sha256":studio.digest(video),"historical_approved":False}
    if closeup:result["fit_survey"]=record["eyes"]["source_witness"]["fit_survey"];result["pupil_review"]=pupil_review
    produce.write_json(out/"acceptance.json",result);print(json.dumps(result))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--godot",required=True);p.add_argument("--closeup",action="store_true");a=p.parse_args();main(a.source,a.out,a.godot,a.closeup)
