"""Stage native imported source scene wrapper for botanical regression."""
import sys
from pathlib import Path
import studio,source_botanical
p=Path(sys.argv[1]);r=source_botanical.verify(p/"botanical")
(p/"project.godot").write_text('[application]\nconfig/name="Botanical Fixture"\nrun/main_scene="res://fixture.tscn"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
(p/"entry.tscn").write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="PackedScene" path="res://botanical/'+r["entry"]+'" id="1"]\n[node name="Botanical" instance=ExtResource("1")]\n')
(p/"fixture.tscn").write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://botanical_native_fixture.gd" id="1"]\n[node name="Fixture" type="Node3D"]\nscript = ExtResource("1")\n')
