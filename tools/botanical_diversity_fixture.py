import sys
from pathlib import Path
import source_botanical as source
p=Path(sys.argv[1])
p.mkdir()
for i,asset in enumerate(("shrub_04","shrub_03","grass_medium_02")):
    r=source.acquire(p/asset,asset)
    (p/f"plant-{i}.tscn").write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="PackedScene" path="res://'+asset+'/'+r["entry"]+'" id="1"]\n[node name="Plant" instance=ExtResource("1")]\n')
(p/"project.godot").write_text('[application]\nconfig/name="Diversity fixture"\nrun/main_scene="res://fixture.tscn"\n[rendering]\nrenderer/rendering_method="forward_plus"\n')
(p/"fixture.tscn").write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://botanical_diversity_fixture.gd" id="1"]\n[node name="Fixture" type="Node3D"]\nscript = ExtResource("1")\n')
