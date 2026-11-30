extends Node3D
## Editorial illumination only. Does not represent an inferred historical clock.
@export var storyboard_path: String
@export var preset_id := "overcast-day"
@export var sun: DirectionalLight3D
@export var atmosphere: WorldEnvironment

func _ready() -> void:
	# Sibling environment must finish its own setup first.
	call_deferred("apply_preset")

func apply_preset() -> void:
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(storyboard_path))
	if not data is Dictionary or sun == null or atmosphere == null or atmosphere.environment == null:
		fail("Missing editorial lighting setup")
		return
	var presets: Dictionary = data.get("light_presets",{})
	if not presets.has(preset_id):
		fail("Unknown editorial lighting preset")
		return
	var p: Dictionary = presets[preset_id]
	var elevation := float(p["sun_elevation"])
	var azimuth := float(p["sun_azimuth"])
	var energy := float(p["energy"])
	var fog := float(p["fog"])
	if elevation<0 or elevation>90 or azimuth<0 or azimuth>=360 or energy<0 or energy>4 or fog<0 or fog>0.1:
		fail("Invalid editorial lighting values")
		return
	sun.rotation_degrees = Vector3(-elevation,azimuth,0)
	sun.light_energy = energy
	atmosphere.environment.volumetric_fog_density = fog
	atmosphere.environment.volumetric_fog_enabled = fog>0
	print("EDITORIAL_LIGHT ",preset_id,"; not historical clock evidence")

func fail(message: String) -> void:
	push_error(message)
	get_tree().quit(1)
