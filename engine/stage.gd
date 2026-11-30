extends Node3D
# Schematic proof of pipeline. No claim of exact historical positions.
var camera: Camera3D
var elapsed := 0.0
var rng := RandomNumberGenerator.new()
var mode := "frontier"
var heading := "Historic Battles"
var seconds := 5.0

func mesh(shape: Mesh, pos: Vector3, color: Color, scale_value := Vector3.ONE) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = shape
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = 0.95
	node.material_override = mat
	node.position = pos
	node.scale = scale_value
	add_child(node)
	return node

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() >= 4:
		mode = args[0]
		heading = args[1]
		seconds = maxf(1.0, float(args[2]))
		rng.seed = int(args[3])
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.30, 0.37, 0.39)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.72, 0.77, 0.80)
	env.ambient_light_energy = 0.6
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, -35, 0)
	sun.light_energy = 1.0
	sun.shadow_enabled = true
	add_child(sun)
	var ground := BoxMesh.new()
	ground.size = Vector3(200, 0.2, 200)
	mesh(ground, Vector3(0,-0.1,0), Color(0.24,0.30,0.18))
	var path := BoxMesh.new()
	path.size = Vector3(5,0.04,105)
	mesh(path, Vector3(0,0.03,0), Color(0.38,0.30,0.21))
	var trunk := CylinderMesh.new()
	trunk.top_radius = 0.20
	trunk.bottom_radius = 0.32
	trunk.height = 5
	var crown := SphereMesh.new()
	for i in range(90):
		var x := rng.randf_range(4,40) * (-1 if i % 2 == 0 else 1)
		var z := rng.randf_range(-45,45)
		mesh(trunk,Vector3(x,2.5,z),Color(0.22,0.16,0.10))
		mesh(crown,Vector3(x,5,z),Color(0.15,0.24,0.14),Vector3(3,5,3))
	if mode == "column":
		var body := CapsuleMesh.new()
		body.radius = 0.24
		body.height = 1.45
		var head := SphereMesh.new()
		for i in range(24):
			var p := Vector3((i % 2)*1.4-0.7,0,-float(i/2)*1.6)
			mesh(body,p+Vector3(0,0.8,0),Color(0.45,0.22,0.16))
			mesh(head,p+Vector3(0,1.65,0),Color(0.63,0.52,0.36),Vector3(0.42,0.42,0.42))
	if mode == "evidence":
		var marker := BoxMesh.new()
		marker.size = Vector3(2,0.15,1)
		mesh(marker,Vector3(0,0.12,0),Color(0.54,0.40,0.25))
	camera = Camera3D.new()
	camera.fov = 52
	add_child(camera)
	camera.current = true
	var canvas := CanvasLayer.new()
	add_child(canvas)
	var title := Label.new()
	title.position = Vector2(64,50)
	title.add_theme_font_size_override("font_size",52)
	title.add_theme_color_override("font_outline_color",Color.BLACK)
	title.add_theme_constant_override("outline_size",8)
	title.text = heading
	canvas.add_child(title)
	var note := Label.new()
	note.position = Vector2(64,995)
	note.add_theme_font_size_override("font_size",27)
	note.add_theme_color_override("font_outline_color",Color.BLACK)
	note.add_theme_constant_override("outline_size",6)
	note.text = "HISTORIC BATTLES  /  ILLUSTRATIVE RECONSTRUCTION — PROTOTYPE"
	canvas.add_child(note)
	pose()

func pose() -> void:
	var t := clampf(elapsed / seconds,0,1)
	if mode == "frontier":
		camera.position = Vector3(17-8*t,13-3*t,22-12*t)
	elif mode == "column":
		camera.position = Vector3(7-2*t,4,12-8*t)
	elif mode == "evidence":
		camera.position = Vector3(6-2*t,7-2*t,8)
	else:
		camera.position = Vector3(10-4*t,5,18-9*t)
	camera.look_at(Vector3(0,1,-6 if mode == "column" else 0))

func _process(delta: float) -> void:
	elapsed += delta
	pose()
