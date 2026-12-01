extends Node3D
## One neutral human asset review in an empty technical studio.
var frame := 0
func _ready() -> void:
	var asset := preload("res://vat_asset.gd").load_asset("res://fixture-vat")
	if asset.is_empty():
		push_error("Multipart asset load failed")
		get_tree().quit(1)
		return
	var batch = preload("res://ambient_extra_batch.gd").new()
	batch.body_mesh = asset["mesh"]
	batch.ambient_material = asset["material"]
	batch.animation_margin_m = asset["margin"]+0.02
	var transforms: Array[Transform3D] = [Transform3D.IDENTITY]
	batch.authored_transforms = transforms
	add_child(batch)
	var camera := Camera3D.new()
	camera.position = Vector3(0,1.25,3.3)
	add_child(camera)
	camera.look_at(Vector3(0,0.85,0))
	camera.current = true
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-40,-25,0)
	add_child(light)
	var environment := WorldEnvironment.new()
	environment.environment = Environment.new()
	environment.environment.background_mode = Environment.BG_COLOR
	environment.environment.background_color = Color(0.17,0.24,0.31)
	environment.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.environment.ambient_light_color = Color(0.65,0.65,0.65)
	environment.environment.ambient_light_energy = 0.9
	add_child(environment)
	print("NATIVE_MULTIPART_LOAD ",JSON.stringify({"vertices":asset["metadata"]["width"],"triangles":asset["metadata"]["triangles"],"samples":asset["metadata"]["height"]}))
