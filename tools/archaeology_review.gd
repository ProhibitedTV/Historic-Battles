extends Node3D
# Neutral architectural review, not a historical event scene.
func _ready() -> void:
	if RenderingServer.get_current_rendering_method() != "forward_plus":
		push_error("Forward+ required")
		get_tree().quit(1)
		return
	var args := OS.get_cmdline_user_args()
	var view := args[0] if args.size()==1 else ""
	if view != "wool":
		var house_scene := load("res://art/domestic/post_built_house/post_built_house.tscn") as PackedScene
		if house_scene == null:
			push_error("Missing domestic scene")
			get_tree().quit(1)
			return
		var house := house_scene.instantiate()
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
		"wool":
			# Both actual generated maps are sampled at their recorded physical scale.
			for i in range(2):
				var id := "textile-2-3" if i==0 else "textile-12-2"
				var folder := "res://materials/"+id+"/"
				var record: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder+"material.json"))
				var span: Array = record["physical_span_mm"]
				var mat := StandardMaterial3D.new()
				mat.albedo_texture = load(folder+"basecolor.png") as Texture2D
				mat.normal_enabled = true
				mat.normal_texture = load(folder+"normal.png") as Texture2D
				mat.normal_scale = 0.65
				mat.roughness_texture = load(folder+"roughness.png") as Texture2D
				mat.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
				mat.roughness = 1.0
				mat.metallic_specular = 0.18
				if mat.albedo_texture==null or mat.normal_texture==null or mat.roughness_texture==null:
					push_error("Missing measured wool maps")
					get_tree().quit(1)
					return
				var swatch := MeshInstance3D.new()
				var mesh := PlaneMesh.new()
				mesh.size = Vector2(float(span[0])/1000.0,float(span[1])/1000.0)
				swatch.mesh = mesh
				swatch.material_override = mat
				add_child(swatch)
				swatch.position = Vector3(-.078 if i==0 else .078,0,0)
				print("NATIVE_WOOL_MAPS ",id," ",mesh.size)
			sun.rotation_degrees=Vector3(-32,-30,0)
			cam.position = Vector3(0,.49,.30)
			cam.look_at(Vector3.ZERO)
			cam.fov = 40
		_:
			push_error("Unknown review view")
			get_tree().quit(1)
			return
	print("NATIVE_DOMESTIC_REVIEW ",view)
