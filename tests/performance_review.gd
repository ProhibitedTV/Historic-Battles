extends Node3D
## Exact imported performance, fixed-time playback for native visual inspection.
## Review only, not an approved historical scene.
var player: AnimationPlayer
var duration: float
var frame := 0
const FPS := 10.0

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		push_error("PERFORMANCE_REVIEW missing clip name")
		get_tree().quit(1)
		return
	var clip := args[0]
	var lengths := {"QuietBreathing": 4.8, "AttentiveGlance": 5.6, "QuietListening": 6.4}
	if not lengths.has(clip):
		push_error("PERFORMANCE_REVIEW unknown clip")
		get_tree().quit(1)
		return
	duration = float(lengths[clip])
	var scene := load("res://" + clip + ".glb") as PackedScene
	if scene == null:
		push_error("PERFORMANCE_REVIEW missing model")
		get_tree().quit(1)
		return
	var actor := scene.instantiate()
	add_child(actor)
	var players := actor.find_children("*", "AnimationPlayer", true, false)
	if players.size() != 1:
		push_error("PERFORMANCE_REVIEW wrong animation inventory")
		get_tree().quit(1)
		return
	player = players[0] as AnimationPlayer
	var action := ""
	for name in player.get_animation_list():
		if String(name).contains(clip):
			action = String(name)
	if action.is_empty():
		push_error("PERFORMANCE_REVIEW missing authored action")
		get_tree().quit(1)
		return
	player.play(action)
	player.speed_scale = 0.0
	player.seek(0.0, true)
	# Camera frames head and garment, with a plain neutral environment.
	var camera := Camera3D.new()
	add_child(camera)
	camera.position = Vector3(0.0, 1.29, 2.65)
	camera.look_at(Vector3(0.0, 1.03, 0.0))
	camera.fov = 36.0
	camera.current = true
	var world := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.10, 0.12, 0.13)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.8, 0.83, 0.86)
	env.ambient_light_energy = 0.42
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	world.environment = env
	add_child(world)
	for spec in [[Vector3(-3, 4, 3), 1.2], [Vector3(3, 2, -1), 0.55]]:
		var light := DirectionalLight3D.new()
		add_child(light)
		light.position = spec[0]
		light.look_at(Vector3(0, 1.1, 0))
		light.light_energy = float(spec[1])
		light.shadow_enabled = true
	var floor_mesh := PlaneMesh.new()
	floor_mesh.size = Vector2(12, 12)
	var ground := MeshInstance3D.new()
	ground.mesh = floor_mesh
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.16, 0.17, 0.16)
	mat.roughness = 0.95
	ground.material_override = mat
	add_child(ground)
	print("PERFORMANCE_REVIEW_READY ", clip, " seconds=", duration)

func _process(_delta: float) -> void:
	if player == null:
		return
	# Evaluate the exact authored action at deterministic movie time.
	player.seek(minf(float(frame) / FPS, duration), true)
	frame += 1
