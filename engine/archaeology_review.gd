extends Node3D
# Neutral architectural review, not a historical event scene.
func _ready() -> void:
	if RenderingServer.get_current_rendering_method() != "forward_plus":
		push_error("Forward+ required")
		get_tree().quit(1)
		return
	var house := preload("res://art/domestic/post_built_house/post_built_house.tscn").instantiate()
	add_child(house)
	var world := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(.32,.38,.43)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(.73,.79,.84)
	env.ambient_light_energy = .35
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.ssao_enabled = true
	env.ssil_enabled = true
	world.environment = env
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-38,-24,0)
	sun.light_energy = .85
	sun.shadow_enabled = true
	add_child(sun)
	var cam := Camera3D.new()
	add_child(cam)
	cam.current = true
	var args := OS.get_cmdline_user_args()
	var view := args[0] if args.size()==1 else ""
	match view:
		"exterior":
			cam.position = Vector3(8.9,3.0,-11.5)
			cam.look_at(Vector3(0,1.9,0))
			cam.fov = 48
			var plane := MeshInstance3D.new()
			var mesh := PlaneMesh.new()
			mesh.size=Vector2(40,40)
			plane.mesh=mesh
			plane.position.y=-.165
			var mat := StandardMaterial3D.new()
			mat.albedo_color=Color(.24,.21,.16)
			mat.roughness=.95
			plane.material_override=mat
			add_child(plane)
		"interior":
			cam.position = Vector3(.75,1.5,-3.65)
			cam.look_at(Vector3(-1.8,.85,1.1))
			cam.fov = 64
		"detail":
			cam.position = Vector3(-.65,.78,.1)
			cam.look_at(Vector3(-2.23,.31,.55))
			cam.fov = 34
		_:
			push_error("Unknown review view")
			get_tree().quit(1)
			return
	print("NATIVE_DOMESTIC_REVIEW ",view)
