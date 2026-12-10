"""Render a source-pinned modern Kalkriese regional survey crop with real height-following camera."""
import argparse,json,shutil,subprocess,tempfile,math,os
from pathlib import Path
import studio,terrain,forward_fixture,render_finish,frame_audit
PIN="e3abd7c03951a9a9974a1a16397e1e2a78630de47703136125b37d364e9ee8fe"
def render_timeout(capture_count,seconds_per_frame=None):
    """Permit a bounded software-CI time budget without changing render quality."""
    if seconds_per_frame is None:seconds_per_frame=os.environ.get("HB_NATIVE_FRAME_TIMEOUT_SECONDS","15")
    try:seconds=int(seconds_per_frame)
    except (ValueError,TypeError) as exc:raise ValueError("Invalid native frame timeout") from exc
    if type(capture_count)is not int or capture_count<1 or not 15<=seconds<=90:raise ValueError("Invalid native capture time budget")
    return max(360,capture_count*seconds)

def run(cmd,log,timeout=240):
    cmd=list(map(str,cmd))
    with log.open("a",encoding="utf-8") as f:
        f.write("\nCOMMAND "+repr(cmd)+"\n");f.flush()
    try:
        result=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout,stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired as exc:
        with log.open("a",encoding="utf-8") as f:
            for data in (exc.stdout,exc.stderr):
                if data:f.write(data.decode("utf-8",errors="replace") if isinstance(data,bytes) else data)
            f.write("\nTIMEOUT "+str(timeout)+" seconds\n")
        raise RuntimeError("Native render timed out; retained diagnostics at "+str(log)) from exc
    with log.open("a",encoding="utf-8") as f:f.write(result.stdout+result.stderr+"\nEXIT "+str(result.returncode)+"\n")
    if result.returncode or any(s in result.stdout+result.stderr for s in ("SCRIPT ERROR","Parse Error","ERROR:","ObjectDB instances leaked")):
        print(result.stdout+result.stderr,flush=True)
        raise RuntimeError("Native survey study failed; inspect log")
    return result.stdout

def copy_tree_bytes(source,dest):
    """Copy staged Godot source bytes, not POSIX metadata onto DrvFS/SMB."""
    dest.mkdir()
    for item in sorted(source.iterdir()):
        if item.name==".godot":continue
        if item.is_symlink():raise ValueError("Unexpected symlink in renderer staging")
        target=dest/item.name
        if item.is_dir():copy_tree_bytes(item,target)
        elif item.is_file():shutil.copyfile(item,target)
        else:raise ValueError("Unexpected renderer source: "+str(item))

def stage_tree(source,dest,texture_dir):
    """Stage geometry-only GLB and shared explicit PBR textures, retaining source bytes."""
    import struct
    raw=source.read_bytes()
    magic,version,total=struct.unpack_from("<4sII",raw)
    if magic!=b"glTF" or version!=2 or total!=len(raw):raise ValueError("Invalid source GLB")
    n,kind=struct.unpack_from("<I4s",raw,12)
    if kind!=b"JSON":raise ValueError("Missing GLB JSON")
    doc=json.loads(raw[20:20+n]);binary=raw[20+n:]
    if not doc.get("images"):
        shutil.copyfile(source,dest);return False
    length,kind=struct.unpack_from("<I4s",binary)
    if kind!=b"BIN\x00" or length!=len(binary)-8:raise ValueError("Invalid GLB binary")
    bark=doc["materials"][0];pbr=bark["pbrMetallicRoughness"]
    refs={"basecolor.png":pbr["baseColorTexture"]["index"],"normal.png":bark["normalTexture"]["index"],"roughness.png":pbr["metallicRoughnessTexture"]["index"]}
    texture_dir.mkdir(exist_ok=True)
    for name,index in refs.items():
        image=doc["images"][doc["textures"][index]["source"]]
        view=doc["bufferViews"][image["bufferView"]]
        if image["mimeType"]!="image/png" or view["buffer"]!=0:raise ValueError("Unsupported embedded texture")
        start=8+view.get("byteOffset",0);data=binary[start:start+view["byteLength"]]
        path=texture_dir/name
        if path.exists() and path.read_bytes()!=data:raise ValueError("Inconsistent shared bark map")
        path.write_bytes(data)
    # Remove only image references; preserve all geometry accessors, UVs and source materials.
    pbr.pop("baseColorTexture");pbr.pop("metallicRoughnessTexture");bark.pop("normalTexture")
    for k in ("images","textures","samplers"):doc.pop(k,None)
    # Drop trailing image-only buffer views and bytes if no geometry references them.
    used={v["bufferView"] for v in doc["accessors"]}
    last=max(used);end=max(v.get("byteOffset",0)+v["byteLength"] for v in doc["bufferViews"][:last+1])
    payload=binary[8:8+end];payload+=b"\0"*(-len(payload)%4)
    doc["bufferViews"]=doc["bufferViews"][:last+1];doc["buffers"][0]["byteLength"]=len(payload)
    blob=json.dumps(doc,separators=(",",":")).encode();blob+=b" "*(-len(blob)%4)
    dest.write_bytes(struct.pack("<4sII",b"glTF",2,12+8+len(blob)+8+len(payload))+struct.pack("<I4s",len(blob),b"JSON")+blob+struct.pack("<I4s",len(payload),b"BIN\x00")+payload)
    return True

def validate_character_framing(composition,focus,physical,full_body):
    low,high=(4.3,4.6) if full_body else (2.7,3.1)
    if composition["physical"]!=physical or not math.isfinite(composition["ground_clearance_m"]) or composition["ground_clearance_m"]<.3 or not low<=composition["camera_distance_m"]<=high or not all(0<=v<=1 for v in composition["head_uv"]):raise ValueError("Invalid native portrait framing")
    if focus["far_enabled"] is not True or abs(focus["distance_m"]-(6.5 if full_body else 4.2))>.001:raise ValueError("Portrait focus mismatch")
    if full_body:
        if composition.get("framing")!="full-body" or composition.get("coverage_samples",0)<2 or not .05<=composition.get("minimum_frame_margin",-1)<=.5 or not .45<=composition.get("projected_height_fraction",0)<=.8:raise ValueError("Full-body framing fails continuous scale-reference coverage")
        if not all(.05<=v<=.95 for v in composition["head_uv"]+composition["foot_uv"]):raise ValueError("Clipped full-body reference")

EDITORIAL_LANDSCAPE_LOOKS = {
    "regional-depth": (1, "overcast", 0.38, 1.0),
    "storm-separation": (2, "storm", 0.20, 1.38),
}

def main(source,out,godot,soil=None,forest=None,frames_count=12,width=480,height=270,view=0,enhanced=False,character=None,title=False,paced=False,cinematic47=False,botanical=None,photographic=None,diversity=None,natural_groves=False,historical_weather=None,historical_bounce=None,sky_review=False,panorama=None,full_body=False,directed_continuity=False,population_config=None,editorial_start_frame=-1,canopy_light=False,external_woodland=None,editorial_look=None):
    if editorial_look is not None:
        settings = EDITORIAL_LANDSCAPE_LOOKS.get(editorial_look)
        if (settings is None or settings[:2] != (view, historical_weather)
                or (width,height) != (3840,2160) or not (enhanced and paced)
                or any((character, cinematic47, historical_bounce, sky_review, canopy_light))):
            raise ValueError("Invalid native editorial landscape look commission")
    if external_woodland is not None and (not enhanced or width<1920 or character):raise ValueError('External woodland requires isolated 1080p landscape review')
    if canopy_light and (not enhanced or width<1920 or character or historical_weather or historical_bounce or sky_review or cinematic47):raise ValueError("Canopy lighting requires an isolated enhanced native landscape comparison")
    if editorial_start_frame!=-1 and (not enhanced or frames_count!=60 or editorial_start_frame not in (0,60,120) or bool(character)!=(editorial_start_frame!=0) or (character and not directed_continuity) or population_config):raise ValueError("Invalid three-shot editorial frame window")
    population_sources=None
    if population_config is not None:
        if not (character and enhanced and full_body and directed_continuity and natural_groves and width>=1920 and historical_weather=='overcast') or cinematic47 or historical_bounce or sky_review:raise ValueError('Population requires directed full-body cinema and matched overcast sources')
        import woodland_population as wp
        population_sources=wp.verify_sources(population_config)
    if directed_continuity and (character is None or cinematic47 or not enhanced):raise ValueError('Directed continuity requires a native enhanced character shot')
    if full_body and (character is None or not enhanced or cinematic47):raise ValueError('Full-body editorial framing requires an enhanced nonphysical character study')
    if (sky_review or panorama) and (not historical_weather or width<1920 or character or cinematic47 or historical_bounce):raise ValueError("Photographic sky requires isolated native woodland weather comparison")
    if panorama and not sky_review:raise ValueError("Photographic sky requires explicit review")
    sky_source=None
    if panorama:
        import source_skies
        sky_source=source_skies.verify(panorama,"overcast_soil_puresky")
        if historical_weather!="overcast":raise ValueError("First sky source commissioned for overcast only")
    if historical_bounce not in (None,'off','on','no-occlusion') or (historical_bounce and (not historical_weather or width<1920 or character or cinematic47)):raise ValueError('Historical bounce requires a matched cinema woodland weather study')
    weather_profile=None
    if historical_weather:
        import historical_weather as hw
        if not enhanced or cinematic47:raise ValueError('Historical weather requires enhanced woodland and separate lighting comparison')
        weather_profile=hw.load(historical_weather)
    if not 12<=frames_count<=3600 or (width,height) not in {(480,270),(1280,720),(1920,1080),(3840,2160)} or not 0<=view<=4:raise ValueError('Invalid study render settings')
    camera_clearance = 28 if editorial_look == "regional-depth" else [8,14,3,6,18][view]
    if natural_groves and (not enhanced or forest is None):raise ValueError("Organic groves require enhanced forest candidate")
    warmup=render_finish.WARMUP if enhanced and width>=1920 else 0
    if cinematic47:
        if not enhanced or width<1920:raise ValueError("Cinematic 4.7 comparison requires enhanced native cinema")
        warmup=64
    if historical_bounce or sky_review:warmup=64
    capture_count=frames_count+warmup
    out.parent.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(out.parent).free<max(2*1024**3,capture_count*width*height*4):raise ValueError('Insufficient scratch for study frames')
    path=source/"dgm1_32_438_5804_1_ni_2017.tif"
    if studio.digest(path)!=PIN:raise ValueError("Official tile changed; preserve accepted source")
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        temp=Path(tmp);project=temp/"project";copy_tree_bytes(studio.ROOT/"engine",project)
        conf=project/"project.godot";conf.write_text(conf.read_text().replace("gl_compatibility","forward_plus").replace("1920",str(width)).replace("1080",str(height)))
        if width>=1920:
            with conf.open("a",encoding="utf-8") as f:
                f.write(render_finish.settings_text())
                if cinematic47:f.write("lights_and_shadows/use_physical_light_units=true\n")
        # Technical crop inside the verified regional sample, no claim about historic events.
        record=terrain.build([path],project/"survey",2026,1,128,bounds=[438436,5804436,438565,5804565],acquisition=source/"acquisition.json")
        context=None
        if enhanced:
            # One native 1 m grid: exact matching centre tile, eight surrounding tiles.
            context=terrain.build([path],project/"context",2026,1,128,bounds=[438308,5804308,438693,5804693],local_origin=record["origin_easting_northing_height"],acquisition=source/"acquisition.json")
            import numpy as np
            inner=np.fromfile(project/"survey/heights.f32",dtype="<f4").reshape(129,129)
            outer=np.fromfile(project/"context/heights.f32",dtype="<f4").reshape(385,385)
            if not np.array_equal(inner,outer[128:257,128:257]):raise ValueError("Context centre differs from accepted survey")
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
                shutil.copyfile(soil/name,material_dir/name)
            scene=scene.replace("load_steps=7","load_steps=10").replace('[sub_resource type="StandardMaterial3D" id="Ground"]','[ext_resource type="Texture2D" path="res://soil/basecolor.png" id="6"]\n[ext_resource type="Texture2D" path="res://soil/normal.png" id="7"]\n[ext_resource type="Texture2D" path="res://soil/roughness.png" id="8"]\n[sub_resource type="StandardMaterial3D" id="Ground"]').replace("albedo_color = Color(0.29,0.25,0.17,1)\nroughness = 0.92","albedo_color = Color(1,1,1,1)\nalbedo_texture = ExtResource(\"6\")\nroughness = 1.0\nroughness_texture = ExtResource(\"8\")\nroughness_texture_channel = 0\nnormal_enabled = true\nnormal_texture = ExtResource(\"7\")")
        if enhanced:
            if context is None or len(context["tiles"])!=9:raise ValueError("Incomplete survey context")
            scene=scene.replace("res://survey/tile-00000-00000.obj","res://context/tile-00128-00128.obj")
            refs=[];resources=[]
            for i,tile in enumerate(context["tiles"]):
                if tile["file"]=="tile-00128-00128.obj":continue
                ident=str(110+i)
                resources.append(f'[ext_resource type="ArrayMesh" path="res://context/{tile["file"]}" id="{ident}"]')
                refs.append(f'ExtResource("{ident}")')
            scene=scene.replace('[sub_resource type="StandardMaterial3D" id="Ground"]',"\n".join(resources)+'\n[sub_resource type="StandardMaterial3D" id="Ground"]',1)
            scene=scene.replace('terrain_tiles = Array[Mesh]([ExtResource("5")])','terrain_tiles = Array[Mesh]([ExtResource("5"),'+",".join(refs)+'])')
            scene=scene.replace('[node name="Environment" type="WorldEnvironment" parent="."]','[node name="ContextSurface" type="Node3D" parent="."]\nscript = ExtResource("3")\nmetadata_path = "res://context/terrain.json"\ngrid_path = "res://context/heights.f32"\n[node name="Environment" type="WorldEnvironment" parent="."]')
            if material_record is None:raise ValueError("Enhanced woodland requires complete soil maps")
            import re
            scene=re.sub(r"load_steps=(\d+)",lambda m:"load_steps="+str(int(m[1])+2),scene,count=1)
            scene=scene.replace('[sub_resource type="StandardMaterial3D" id="Ground"]','[ext_resource type="Shader" path="res://survey_ground.gdshader" id="9"]\n[ext_resource type="Texture2D" path="res://soil/height.png" id="10"]\n[sub_resource type="StandardMaterial3D" id="Ground"]')
            scene=re.sub(r'\[sub_resource type="StandardMaterial3D" id="Ground"\][\s\S]*?(?=\[node name="SurveyStudy")','[sub_resource type="ShaderMaterial" id="Ground"]\nshader = ExtResource("9")\nshader_parameter/base_color = ExtResource("6")\nshader_parameter/normal_map = ExtResource("7")\nshader_parameter/roughness_map = ExtResource("8")\nshader_parameter/height_map = ExtResource("10")\nshader_parameter/macro_scale = 0.17\nshader_parameter/secondary_scale = 0.47\nshader_parameter/moss_strength = 0.72\nshader_parameter/microdetail_strength = 0.55\n',scene,count=1)
            scene=scene.replace('ground_material = SubResource("Ground")','ground_material = SubResource("Ground")\nrequire_layered_surface = true')
        forest_record=None
        if forest is not None:
            from PIL import Image
            forest_record=studio.read(forest/"forest.json")
            if forest_record["status"]!="candidate" or not forest_record["trees"]:raise ValueError("Expected forest candidates")
            directory=project/"forest";directory.mkdir()
            resources=[];refs=[];bark_modes=[]
            for i,row in enumerate(forest_record["trees"]):
                name=studio.relative(row["file"]).as_posix()
                if "/" in name or studio.digest(forest/name)!=row["sha256"]:raise ValueError("Changed forest candidate")
                bark_modes.append(stage_tree(forest/name,directory/name,project/"bark"))
                ident=str(20+i)
                resources.append(f'[ext_resource type="PackedScene" path="res://forest/{name}" id="{ident}"]')
                refs.append(f'ExtResource("{ident}")')
            if any(bark_modes):
                if not all(bark_modes):raise ValueError("Mixed bark asset modes")
                for ident,name in (("91","basecolor.png"),("92","normal.png"),("93","roughness.png")):
                    resources.append(f'[ext_resource type="Texture2D" path="res://bark/{name}" id="{ident}"]')
            # Deliberately illustrative uniform study mask, not an inferred historical vegetation map.
            Image.new("RGB",(64,64),(180,180,180)).save(directory/"study-mask.png")
            resources.append('[ext_resource type="Texture2D" path="res://forest/study-mask.png" id="90"]')
            import re
            scene=re.sub(r"load_steps=(\d+)",lambda m:"load_steps="+str(int(m[1])+len(resources)),scene,count=1)
            ground_marker='[sub_resource type="'+("ShaderMaterial" if enhanced else "StandardMaterial3D")+'" id="Ground"]'
            scene=scene.replace(ground_marker,"\n".join(resources)+"\n"+ground_marker)
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\nallow_candidate_vegetation = true\ncandidate_tree_scenes = Array[PackedScene](['+",".join(refs)+'])\nplacement_mask = ExtResource("90")\ncandidate_tree_count = 100')
            if all(bark_modes):
                scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\nbark_color = ExtResource("91")\nbark_normal = ExtResource("92")\nbark_roughness = ExtResource("93")')
        if enhanced:
            if forest is None:raise ValueError('Enhanced woodland requires forest candidates')
            scene=scene.replace('candidate_tree_count = 100','candidate_tree_count = 420\nenhanced_woodland = true')
            if natural_groves:scene=scene.replace('enhanced_woodland = true','enhanced_woodland = true\nnatural_groves = true')
        photographic_records=None
        if photographic is not None:
            if not enhanced:raise ValueError("Photographic comparison requires enhanced native woodland")
            import source_photo_scans
            photographic_records={asset:source_photo_scans.verify(photographic/asset,asset) for asset in sorted(source_photo_scans.ASSETS)}
            resources=[];ident=140
            for asset,record_scan in photographic_records.items():
                folder=project/asset;folder.mkdir()
                for name in record_scan["files"]:
                    shutil.copyfile(photographic/asset/name,folder/name)
                    resources.append(f'[ext_resource type="Texture2D" path="res://{asset}/{name}" id="{ident}"]')
                    ident+=1
            ids={line.split('path="res://')[1].split('"')[0]:line.split('id="')[1].split('"')[0] for line in resources}
            scene=re.sub(r"load_steps=(\d+)",lambda m:"load_steps="+str(int(m[1])+len(resources)),scene,count=1)
            marker='[sub_resource type="ShaderMaterial" id="Ground"]'
            scene=scene.replace(marker,"\n".join(resources)+"\n"+marker)
            ground_params={"litter_color":"basecolor.png","litter_normal":"normal.png","litter_roughness":"roughness.png","litter_height":"height.png"}
            params="shader_parameter/photographic_litter = true\n"+"".join(f'shader_parameter/{k} = ExtResource("{ids["forest_leaves_02/"+v]}")\n' for k,v in ground_params.items())
            scene=scene.replace("shader_parameter/secondary_scale = 0.47\n","shader_parameter/secondary_scale = 0.47\n"+params)
            bark_params={"alternate_bark_color":"basecolor.png","alternate_bark_normal":"normal.png","alternate_bark_roughness":"roughness.png"}
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\n'+"\n".join(f'{k} = ExtResource("{ids["tree_bark_03/"+v]}")' for k,v in bark_params.items()))
        botanical_record=None
        if botanical is not None:
            if not enhanced:raise ValueError("Botanical study requires enhanced woodland")
            import source_botanical
            botanical_record=source_botanical.verify(botanical)
            botdir=project/"botanical";botdir.mkdir()
            for name in botanical_record["files"]:
                dest=botdir/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(botanical/name,dest)
            scene=re.sub(r"load_steps=(\d+)",lambda m:"load_steps="+str(int(m[1])+1),scene,count=1)
            scene=scene.replace('[sub_resource type="ShaderMaterial" id="Ground"]',f'[ext_resource type="PackedScene" path="res://botanical/{botanical_record["entry"]}" id="105"]\n[sub_resource type="ShaderMaterial" id="Ground"]')
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\nsourced_fern_scene = ExtResource("105")')
        diversity_records=None
        if diversity is not None:
            if not enhanced:raise ValueError("Diversity study requires enhanced woodland")
            import source_botanical
            import re
            species=("shrub_04","shrub_03","grass_medium_02")
            diversity_records={name:source_botanical.verify(diversity/name) for name in species}
            resources=[];ids=[]
            for i,name in enumerate(species):
                source_record=diversity_records[name]
                if source_record["asset"]!=name:raise ValueError("Botanical species mismatch")
                destdir=project/name;destdir.mkdir()
                for filename in source_record["files"]:
                    dest=destdir/filename;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(diversity/name/filename,dest)
                ident=str(150+i)
                resources.append(f'[ext_resource type="PackedScene" path="res://{name}/{source_record["entry"]}" id="{ident}"]')
                ids.append(f'ExtResource("{ident}")')
            scene=re.sub(r"load_steps=(\d+)",lambda m:"load_steps="+str(int(m[1])+3),scene,count=1)
            scene=scene.replace('[sub_resource type="ShaderMaterial" id="Ground"]',"\n".join(resources)+'\n[sub_resource type="ShaderMaterial" id="Ground"]')
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\ndiversity_scenes = Array[PackedScene](['+", ".join(ids)+'])')
        character_record=None
        if character is not None:
            if not enhanced:raise ValueError("Character study requires enhanced woodland")
            character_record=studio.read(character/"stage.json")
            for name,key in (("candidate.glb","geometry_sha256"),("cloth.png","cloth_sha256"),("cloth-normal.png","cloth_normal_sha256")):
                if studio.digest(character/name)!=character_record[key]:raise ValueError("Changed staged character")
                shutil.copyfile(character/name,project/name)
            import re
            scene=re.sub(r"load_steps=(\d+)",lambda m:"load_steps="+str(int(m[1])+3),scene,count=1)
            scene=scene.replace('[sub_resource type="ShaderMaterial" id="Ground"]','[ext_resource type="PackedScene" path="res://candidate.glb" id="94"]\n[ext_resource type="Texture2D" path="res://cloth.png" id="95"]\n[ext_resource type="Texture2D" path="res://cloth-normal.png" id="96"]\n[sub_resource type="ShaderMaterial" id="Ground"]')
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\nstudy_actor_scene = ExtResource("94")\nstudy_cloth_texture = ExtResource("95")\nstudy_cloth_normal = ExtResource("96")')
            if "eyes" in character_record:
                if studio.digest(character/"eyes.png")!=character_record["eyes"]["sha256"]:raise ValueError("Changed staged eye texture")
                shutil.copyfile(character/"eyes.png",project/"eyes.png")
                scene=re.sub(r"load_steps=(\d+)",lambda m:"load_steps="+str(int(m[1])+1),scene,count=1)
                scene=scene.replace('[sub_resource type="ShaderMaterial" id="Ground"]','[ext_resource type="Texture2D" path="res://eyes.png" id="106"]\n[sub_resource type="ShaderMaterial" id="Ground"]')
                scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\nstudy_eye_texture = ExtResource("106")')
            if "skin_microdetail" in character_record:
                skin=character_record["skin_microdetail"]
                names=("skin-color.png","skin-normal.png","skin-roughness.png")
                if skin["policy"]!="original-periodic-skin-microdetail-v1" or set(skin["files"])!=set(names):raise ValueError("Unexpected skin material inventory")
                for name in names:
                    if studio.digest(character/name)!=skin["files"][name]:raise ValueError("Changed skin map")
                    shutil.copyfile(character/name,project/name)
                scene=re.sub(r"load_steps=(\d+)",lambda m:"load_steps="+str(int(m[1])+3),scene,count=1)
                resources="".join(f'[ext_resource type="Texture2D" path="res://{name}" id="{97+i}"]\n' for i,name in enumerate(names))
                scene=scene.replace('[sub_resource type="ShaderMaterial" id="Ground"]',resources+'[sub_resource type="ShaderMaterial" id="Ground"]')
                scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\nstudy_skin_color = ExtResource("97")\nstudy_skin_normal = ExtResource("98")\nstudy_skin_roughness = ExtResource("99")')
        if editorial_start_frame>=0:
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\neditorial_start_frame = '+str(editorial_start_frame))
        if directed_continuity:
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\ndirected_continuity = true')
        if population_sources:
            for tier,item in population_sources.items():
                folder=project/("population-"+tier);folder.mkdir()
                for name in ("vat.json",*item["record"]["files"]):
                    shutil.copyfile(item["path"]/name,folder/name)
                (folder/"sole-support.json").write_text(json.dumps(item["sole_support"],separators=(",",":")))
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\npopulation_study = true')
        if full_body:
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\nfull_body_framing = true')
        if enhanced:
            scene=scene.replace("fog_density = 0.002","physical_landscape_sky = true\nfog_density = 0.0045").replace("light_energy = 1.4","light_energy = 1.0\nlight_angular_distance = 3.5")
        if cinematic47:scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\ncinematic47 = true')
        if warmup:
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\nrender_warmup_frames = '+str(warmup))
        if paced:
            if not enhanced:raise ValueError("Paced shot needs enhanced woodland")
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\npreview_pacing = true')
        if view:
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\nview_preset = '+str(view))
        if width>=1920:
            scene=scene.replace("fog_density = 0.0045","cinematic_quality = true\nfog_density = 0.0045").replace("shadow_enabled = true","shadow_enabled = true\ndirectional_shadow_max_distance = 160.0")
        if frames_count!=12 or width>=1920:
            scene+='\n[node name="StudyLabel" type="CanvasLayer" parent="."]\n[node name="Label" type="Label" parent="StudyLabel"]\noffset_left = 24.0\noffset_top = 20.0\ntext = "MODERN SURVEY / ILLUSTRATIVE LANDSCAPE STUDY"\ntheme_override_colors/font_shadow_color = Color(0,0,0,1)\ntheme_override_constants/shadow_offset_x = 2\ntheme_override_constants/shadow_offset_y = 2\ntheme_override_font_sizes/font_size = 18\n'
        if character_record:scene=scene.replace("MODERN SURVEY / ILLUSTRATIVE LANDSCAPE STUDY","ILLUSTRATIVE CHARACTER / WOODLAND ENGINEERING STUDY")
        if title:
            if not enhanced or width<1920:raise ValueError("Title requires native cinema footage")
            scene+='\n[node name="DocumentaryTitle" type="Label" parent="StudyLabel"]\noffset_left = '+str(width*0.055)+'\noffset_top = '+str(height*0.71)+'\ntext = "HISTORIC BATTLES\\nTEUTOBURG FOREST\\nLandscape and evidence"\ntheme_override_colors/font_color = Color(0.96,0.93,0.84,1)\ntheme_override_colors/font_shadow_color = Color(0,0,0,0.92)\ntheme_override_constants/shadow_offset_x = 3\ntheme_override_constants/shadow_offset_y = 3\ntheme_override_font_sizes/font_size = '+str(round(height*0.026))+'\n'
        if context:
            scene=re.sub(r"load_steps=(\d+)",lambda m:"load_steps="+str(int(m[1])+8),scene,count=1)
        if weather_profile:
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\nhistorical_weather = '+json.dumps(weather_profile["render"],separators=(",",":")))
        if editorial_look:
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\neditorial_landscape_look = '+json.dumps(editorial_look))
            scene=scene.replace('MODERN SURVEY / ILLUSTRATIVE LANDSCAPE STUDY','MODERN SURVEY / ILLUSTRATIVE HISTORICAL WEATHER')
        if sky_review:
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\nhistorical_sky_review = true')
            if sky_source:
                shutil.copyfile(panorama/"sky.hdr",project/"historical-sky.hdr")
                if studio.digest(project/"historical-sky.hdr")!=sky_source["sha256"]:raise ValueError("Staged sky changed")
                scene+= ""
                scene=scene.replace('historical_sky_review = true','historical_sky_review = true\nhistorical_sky_path = "res://historical-sky.hdr"')
        if canopy_light:scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\ncanopy_light_review = true')
        if historical_bounce:scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\nhistorical_bounce = '+json.dumps(historical_bounce))
        external_records=None
        if external_woodland is not None:
            import external_source_acquisition as ext
            import re
            names=("dead_tree_trunk","tree_stump_01","single_root","rock_moss_set_01","fern_02")
            pins=studio.read(ext.PINS)["assets"]
            external_records={}
            resources=[];refs=[]
            for i,name in enumerate(names):
                source_dir=external_woodland/name
                if ext.inventory(source_dir)!=pins[name]:raise ValueError("External scan source changed: "+name)
                external_records[name]=pins[name]
                dest=project/"external"/name
                dest.mkdir(parents=True)
                for filename in pins[name]:
                    if filename.startswith("provider-"):continue
                    p=dest/filename;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source_dir/filename,p)
                ident=str(410+i)
                resources.append(f'[ext_resource type="PackedScene" path="res://external/{name}/model.gltf" id="{ident}"]')
                refs.append(f'ExtResource("{ident}")')
            scene=re.sub(r"load_steps=(\d+)",lambda m:"load_steps="+str(int(m[1])+len(names)),scene,count=1)
            scene=scene.replace('[sub_resource type="ShaderMaterial" id="Ground"]',"\n".join(resources)+'\n[sub_resource type="ShaderMaterial" id="Ground"]',1)
            scene=scene.replace('script = ExtResource("1")','script = ExtResource("1")\nexternal_woodland_scenes = Array[PackedScene](['+",".join(refs)+'])',1)
        (scenes/"survey-study.tscn").write_text(scene)
        log=out/"native.log";log.write_text("")
        # GLB editor thumbnails require real texture storage; the dummy headless renderer
        # emits null texture errors after successful GLB import. Keep strict error checking.
        import_cmd=[godot,"--audio-driver","Dummy","--rendering-method","forward_plus","--path",project,"--editor","--import"] if forest_record else [godot,"--headless","--path",project,"--editor","--import"]
        run(import_cmd,log)
        frames=temp/"frames";frames.mkdir()
        try:
            stdout=run([godot,"--path",project,"--rendering-method","forward_plus","--audio-driver","Dummy","--resolution",f"{width}x{height}","--write-movie",frames/"frame.png","--fixed-fps","30","--quit-after",str(capture_count),"res://cinematic.tscn","--","res://scenes/survey-study.tscn",str(frames_count/30),"308"],log,timeout=render_timeout(capture_count))
        except (RuntimeError,subprocess.TimeoutExpired):
            # Preserve real native failure imagery before TemporaryDirectory deletes it.
            # These are diagnostic frames only, possibly warmup or incomplete scene.
            partial=sorted(frames.glob("*.png"))
            if partial:
                shutil.copyfile(partial[0],out/"failed-capture-first.png")
                shutil.copyfile(partial[-1],out/"failed-capture-last.png")
                (out/"failed-capture.json").write_text(json.dumps({"status":"failed-native-capture","captured_png_count":len(partial),"expected_png_count":capture_count,"first":partial[0].name,"last":partial[-1].name,"visual_approved":False,"publication_approved":False},indent=2)+"\n")
            raise
        import re
        witness=re.search(r"SURVEY_CAMERA_GROUND_CLEARANCE ([0-9.]+)",stdout)
        if character_record:
            actor_witness=re.search(r"WOODLAND_ACTOR_GROUND_OFFSET ([0-9.]+)",stdout)
            if not actor_witness or abs(float(actor_witness[1])-0.015)>0.001 or any(x not in stdout for x in ("CHARACTER_CLOTH_BOUND 1","CHARACTER_WEAVE_NORMAL_BOUND","CHARACTER_SKIN_SCATTER_BOUND")):raise ValueError("Missing integrated actor witnesses")
            if character_record.get("skin_microdetail") and "CHARACTER_SKIN_MICRODETAIL_BOUND" not in stdout:raise ValueError("Missing native skin microdetail binding")
        elif not witness or abs(float(witness[1])-camera_clearance)>0.001:raise ValueError("Camera clearance witness mismatch")
        tree_instances=0
        if forest_record:
            if all(bark_modes) and stdout.count("EXPLICIT_BARK_BOUND")!=len(forest_record["trees"]):raise ValueError("Photographic bark binding witness mismatch")
            import re
            witness=re.search(r"SURVEY_TREE_INSTANCES (\d+)",stdout)
            if not witness or int(witness[1])<8:raise ValueError("Missing tree placement witness")
            tree_instances=int(witness[1])
        detail_counts=[];ground_contact=None;atmosphere=None;portrait_focus=None;composition=None;layered_ground=None;foliage_bindings=[];deadwood=None;tree_batches=None;understory=None;bark_variation=None;woodland_light=None;distant_forest=None;cinematic_receipt=None
        if enhanced:
            def native_record(name):
                match=re.search(name+r" (\{[^\n]+\})",stdout)
                if not match:raise ValueError("Missing native witness: "+name)
                return json.loads(match[1])
            if cinematic47:cinematic_receipt=native_record("NATIVE_CINEMATIC47")
            understory=native_record("NATIVE_UNDERSTORY")
            distant_forest=native_record("NATIVE_DISTANT_FOREST")
            bark_variation=native_record("NATIVE_BARK_VARIATION")
            woodland_light=native_record("NATIVE_WOODLAND_LIGHT")
            batch_witness=re.search(r"NATIVE_TREE_BATCHES (\{[^\n]+\})",stdout)
            if not batch_witness:raise ValueError("Missing native tree batches")
            tree_batches=json.loads(batch_witness[1])
            if tree_batches["instances"]!=tree_instances or tree_batches["maximum_transform_error"]>0.001 or tree_batches["full_mesh"] is not True:raise ValueError("Invalid native tree batches")
            deadwood_witness=re.search(r"NATIVE_DEADWOOD (\{[^\n]+\})",stdout)
            if not deadwood_witness:raise ValueError("Missing grounded deadwood witness")
            deadwood=json.loads(deadwood_witness[1])
            if deadwood["count"]!=24 or deadwood["support_samples"]!=312 or not -.1201<=deadwood["min_underside_gap_m"]<=deadwood["max_underside_gap_m"]<=.0601:raise ValueError("Invalid deadwood support evidence")
            foliage_bindings=[json.loads(x) for x in re.findall(r"NATIVE_FOLIAGE_BINDING (\{[^\n]+\})",stdout)]
            if len(foliage_bindings)!=len(forest_record["trees"]) or any(x["uv_vertices"]<1 or x["shader"]!="res://foliage_wind.gdshader" for x in foliage_bindings):raise ValueError("Missing native foliage material bindings")
            ground_witness=re.search(r"NATIVE_LAYERED_GROUND (\{[^\n]+\})",stdout)
            if not ground_witness:raise ValueError("Missing layered ground witness")
            layered_ground=json.loads(ground_witness[1])
            if layered_ground["maps"]!=["base_color","normal_map","roughness_map","height_map"] or layered_ground["geometry_displaced"] is not False:raise ValueError("Incomplete layered ground")
            atmosphere_witness=re.search(r"NATIVE_ATMOSPHERE (\{[^\n]+\})",stdout)
            if not atmosphere_witness:raise ValueError("Missing physical atmosphere witness")
            atmosphere=json.loads(atmosphere_witness[1])
            if atmosphere.get("sky")!="physical" or abs(atmosphere["turbidity"]-5.5)>0.001:raise ValueError("Incorrect physical atmosphere")
            if not character_record:
                composed=re.findall(r"NATIVE_CAMERA_COMPOSITION (\{[^\n]+\})",stdout)
                if not composed:raise ValueError("Missing native camera composition witness")
                composition=json.loads(composed[-1])
                if composition["view"]!=view or composition["samples"]<frames_count-2 or composition["minimum_clearance_m"]<camera_clearance-.001 or composition["travel_m"]<4:raise ValueError("Incomplete camera composition")
            if character_record:
                focus_witness=re.search(r"NATIVE_PORTRAIT_FOCUS (\{[^\n]+\})",stdout)
                if not focus_witness:raise ValueError("Missing portrait focus witness")
                portrait_focus=json.loads(focus_witness[1])
                composition_rows=re.findall(r"NATIVE_PORTRAIT_COMPOSITION (\{[^\n]+\})",stdout)
                if not composition_rows:raise ValueError("Missing actual portrait composition")
                composition=json.loads(composition_rows[-1])
                validate_character_framing(composition,portrait_focus,cinematic47,full_body)
            witness=re.search(r"WOODLAND_DETAIL_COUNTS (\[[^\n]+\])",stdout)
            if not witness:raise ValueError("Missing detail placement witness")
            detail_counts=json.loads(witness[1])
            contact=re.search(r"WOODLAND_GROUND_CONTACT (\{[^\n]+\})",stdout)
            if not contact:raise ValueError("Missing ground contact witness")
            ground_contact=json.loads(contact[1])
            if ground_contact["aligned_litter"]!=detail_counts[1] or not 0<=ground_contact["min_gap_m"]<=0.006 or not 0<ground_contact["max_gap_m"]<=0.0951:raise ValueError("Invalid native litter contact")
            if len(detail_counts)!=3 or min(detail_counts)<100 or tree_instances<80:raise ValueError("Insufficient enhanced woodland placement")
        runtime=None
        if warmup:
            settings_witness=re.search(r"NATIVE_RENDER_SETTINGS (\{[^\n]+\})",stdout)
            if not settings_witness or "NATIVE_RENDER_WARMUP_COMPLETE" not in stdout:raise ValueError("Missing renderer warmup/settings evidence")
            runtime=json.loads(settings_witness[1]);render_finish.validate_runtime(runtime,warmup)
        paths=sorted(frames.glob("frame*.png"))
        if [f.name for f in paths]!=[f"frame{i:08d}.png" for i in range(capture_count)]:raise ValueError("Frame sequence mismatch")
        paths=paths[warmup:]
        from PIL import Image
        for frame in (paths[0],paths[-1]):
            with Image.open(frame) as image:
                if image.size!=(width,height):raise ValueError("Native PNG size mismatch: "+str(image.size))
        shutil.copyfile(paths[0],out/"first.png");shutil.copyfile(paths[-1],out/"last.png")
        a,first=forward_fixture.pixels(out/"first.png","ffmpeg");b,last=forward_fixture.pixels(out/"last.png","ffmpeg")
        change=sum(abs(x-y) for x,y in zip(a,b))/len(a)
        if change<(0.05 if character_record else 0.5):raise ValueError("Static survey footage")
        if warmup:
            run(render_finish.encode_args("ffmpeg",frames/"frame%08d.png",out/"survey-study.mp4",frames_count,warmup),log,timeout=max(240,frames_count*10))
        else:
            run(["ffmpeg","-v","error","-y","-framerate","30","-i",frames/"frame%08d.png","-c:v","libx264","-preset","slow","-crf","17","-pix_fmt","yuv420p","-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709",out/"survey-study.mp4"],log)
        stream=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_streams","-of","json",str(out/"survey-study.mp4")],text=True))["streams"][0]
        if (stream["width"],stream["height"],int(stream["nb_frames"]))!=(width,height,frames_count):raise ValueError("Encoded native resolution or frame count mismatch")
        image_audit=None
        if warmup:
            try:
                image_audit=frame_audit.decode(out/"survey-study.mp4",frames_count)
            except frame_audit.FrameExposureError as exc:
                shutil.copyfile(paths[exc.index],out/f"rejected-frame-{exc.index:08d}.png")
                raise
            image_audit["review_sheet"]=frame_audit.contact_sheet(paths,out/"review-sheet.png")
            frame_audit.validate(image_audit,out/"survey-study.mp4",frames_count)
        finishing={"runtime":runtime,"warmup_discarded":warmup,"crf":render_finish.CRF,"color":render_finish.verify_color(stream)} if warmup else None
        shutil.copyfile(project/"survey"/"terrain.json",out/"terrain.json")
        if context:shutil.copyfile(project/"context"/"terrain.json",out/"context-terrain.json")
        botanical_native=None
        if botanical_record:
            botanical_native=native_record("NATIVE_SOURCED_FERNS")
            if botanical_native.get("instances")!=700 or botanical_native.get("textured_variants",0)<1 or botanical_native.get("maximum_root_error_m",1)>.001:raise ValueError("Missing native sourced fern witness")
        photographic_native=None
        if photographic_records:
            if stdout.count("NATIVE_ALTERNATE_BARK_BOUND ")!=3:raise ValueError("Incomplete alternate bark binding")
            photographic_native=native_record("NATIVE_PHOTOGRAPHIC_GROUND")
            if photographic_native.get("maps")!=["litter_color","litter_normal","litter_roughness","litter_height"] or photographic_native.get("tiles")!=9:raise ValueError("Missing native photographic ground witness")
        if character_record and character_record.get("eyes") and ("CHARACTER_SOURCED_EYES_BOUND 1" not in stdout or "CHARACTER_EYE_SOURCE_ALPHA_BOUND 0.5" not in stdout):raise ValueError("Missing native source-alpha eye material witness")
        if character_record and character_record.get("facial_pigmentation") and "CHARACTER_FACIAL_PIGMENT_BOUND " not in stdout:raise ValueError("Missing native facial pigmentation")
        if character_record and character_record.get("brow_witness") and "CHARACTER_BROW_FIBERS_BOUND "+str(character_record["brow_witness"]["triangles"]) not in stdout:raise ValueError("Missing native geometric eyebrow witness")
        if character_record and character_record.get("hair_witness"):
            hair_native=native_record("CHARACTER_STRAND_HAIR_BOUND")
            if hair_native!={"surfaces":4,"triangles":character_record["hair_witness"]["triangles"]}:raise ValueError("Incomplete native hair geometry")
        diversity_native=None
        if diversity_records:
            rows=re.findall(r"NATIVE_BOTANICAL_DIVERSITY (\[[^\n]+\])",stdout)
            if len(rows)!=1:raise ValueError("Missing native diversity receipt")
            diversity_native=json.loads(rows[0])
            if [x["instances"] for x in diversity_native]!=[40,160,480] or [x["asset"] for x in diversity_native]!=list(diversity_records):raise ValueError("Diversity inventory mismatch")
            if [x.get("camera_corridor_allocated") for x in diversity_native]!=[20,80,240]:raise ValueError("Native camera-corridor allocation missing")
        grove_native=native_record("NATIVE_GROVE_DISTRIBUTION") if natural_groves else None
        if grove_native and (grove_native["instances"]!=177 or grove_native["nearest_min_m"]<2.65 or grove_native["nearest_p90_m"]-grove_native["nearest_p10_m"]<1):raise ValueError("Invalid native grove distribution")
        weather_native=native_record("NATIVE_HISTORICAL_WEATHER") if weather_profile else None
        if editorial_look:
            _,_,fog,exposure=EDITORIAL_LANDSCAPE_LOOKS[editorial_look]
            if (stdout.count("NATIVE_EDITORIAL_LANDSCAPE_LOOK "+editorial_look)!=1
                    or abs(weather_native["fog_ambient_inject"]-fog)>.001
                    or abs(weather_native["tonemap_exposure"]-exposure)>.001):
                raise ValueError("Editorial landscape look differs from the native witness")
        if weather_profile:
            hw.validate_native(weather_profile,weather_native,panorama=sky_source is not None)
            if character_record:
                wet=native_record("NATIVE_WET_CHARACTER")
                if wet.get("cloth_surfaces")!=1 or wet.get("eyes_unchanged") is not True or abs(wet.get("wetness",0)-weather_profile["render"]["wetness"])>.001 or (character_record.get("hair_witness") and wet.get("hair_surfaces")!=4):raise ValueError("Incomplete wet full-detail character")
                weather_native["character_materials"]=wet
        bounce_native=native_record("NATIVE_HISTORICAL_BOUNCE") if historical_bounce else None
        if bounce_native and (bounce_native["enabled"]!=(historical_bounce!="off") or bounce_native["occlusion"]!=(historical_bounce!="no-occlusion") or bounce_native["static_meshes"]<9 or bounce_native["static_batches"]<1):raise ValueError("Incomplete historical bounce witness")
        sky_native=native_record("NATIVE_HISTORICAL_SKY") if sky_review else None
        if sky_review:
            import woodland_sky_review
            woodland_sky_review.validate_sky(sky_native,sky_source,weather_profile)
        edit_clock=native_record("NATIVE_EDIT_CLOCK") if editorial_start_frame>=0 else None
        directed_anchor=native_record("NATIVE_DIRECTED_ANCHOR") if directed_continuity else None
        population_receipt=wp.validate_native(stdout,population_sources,frames_count) if population_sources else None
        canopy_native=native_record("NATIVE_CANOPY_LIGHT") if canopy_light else None
        if canopy_native:
            import canopy_light_review
            canopy_light_review.validate_native(canopy_native)
        external_native=native_record("NATIVE_EXTERNAL_WOODLAND") if external_records else None
        report={"external_woodland":external_native,"external_woodland_sources":external_records,"canopy_light":canopy_native,"edit_clock":edit_clock,"population":population_receipt,"directed_anchor":directed_anchor,"historical_sky":sky_native,"historical_sky_source":sky_source,"historical_bounce":bounce_native,"historical_weather":weather_profile,"historical_weather_native":weather_native,"status":"survey-render-candidate","source_sha256":PIN,"bounds":record["bounds"],"mesh_stride_m":1,"frames":frames_count,"resolution":[width,height],"view_preset":view,"camera_clearance_m":None if character_record else camera_clearance,"character_candidate":character_record,"first":first,"last":last,"mean_pixel_delta":change,"video_sha256":studio.digest(out/"survey-study.mp4"),"historical_approved":False,"quality_profile":"cinema" if width>=1920 else "technical","explicit_bark_bound":stdout.count("EXPLICIT_BARK_BOUND"),"material_candidate":material_record,"forest_candidate":forest_record,"tree_instances":tree_instances,"enhanced_woodland":enhanced,"ground_detail_counts":detail_counts,"ground_contact":ground_contact,"atmosphere":atmosphere,"portrait_focus":portrait_focus,"render_finishing":finishing,"composition":composition,"frame_audit":image_audit,"layered_ground":layered_ground,"foliage_bindings":foliage_bindings,"deadwood":deadwood,"tree_batches":tree_batches,"understory":understory,"bark_variation":bark_variation,"woodland_light":woodland_light,"distant_forest":distant_forest,"context_terrain":context,"seam_normals":"shared-context-grid" if context else None,"preview_pacing":paced,"cinematic47":cinematic_receipt,"botanical_source":botanical_record,"botanical_native":botanical_native,"botanical_diversity":diversity_records,"botanical_diversity_native":diversity_native,"grove_distribution":grove_native,"photographic_comparison":photographic_records,"photographic_native":photographic_native,"alternate_bark_bindings":stdout.count("NATIVE_ALTERNATE_BARK_BOUND ")}
    if editorial_look:
        report["editorial_landscape_look"]=editorial_look
    (out/"acceptance.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--godot",required=True);p.add_argument("--soil",type=Path);p.add_argument("--forest",type=Path);p.add_argument("--frames",type=int,default=12);p.add_argument("--width",type=int,default=480);p.add_argument("--height",type=int,default=270);p.add_argument("--view",type=int,default=0);p.add_argument("--enhanced",action="store_true");p.add_argument("--character",type=Path);p.add_argument("--cinematic47",action="store_true");p.add_argument("--botanical",type=Path);p.add_argument("--natural-groves",action="store_true");p.add_argument("--diversity",type=Path);p.add_argument("--photographic",type=Path);p.add_argument("--historical-weather",choices=("overcast","storm"));p.add_argument("--historical-bounce",choices=("off","on","no-occlusion"));p.add_argument("--external-woodland",type=Path);p.add_argument("--canopy-light",action="store_true");p.add_argument("--sky-review",action="store_true");p.add_argument("--panorama",type=Path);p.add_argument("--paced",action="store_true");p.add_argument("--full-body",action="store_true");p.add_argument("--directed-continuity",action="store_true");p.add_argument("--population-config",type=Path);p.add_argument("--editorial-start-frame",type=int,default=-1);a=p.parse_args();main(a.source.resolve(),a.out.resolve(),a.godot,a.soil.resolve() if a.soil else None,a.forest.resolve() if a.forest else None,a.frames,a.width,a.height,a.view,a.enhanced,a.character.resolve() if a.character else None,paced=a.paced,cinematic47=a.cinematic47,botanical=a.botanical.resolve() if a.botanical else None,photographic=a.photographic.resolve() if a.photographic else None,diversity=a.diversity.resolve() if a.diversity else None,natural_groves=a.natural_groves,historical_weather=a.historical_weather,historical_bounce=a.historical_bounce,sky_review=a.sky_review,panorama=a.panorama.resolve() if a.panorama else None,full_body=a.full_body,directed_continuity=a.directed_continuity,population_config=a.population_config,editorial_start_frame=a.editorial_start_frame,canopy_light=a.canopy_light,external_woodland=a.external_woodland)
