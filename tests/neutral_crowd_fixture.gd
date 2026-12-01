extends Node3D
## Neutral studio load test. Repeated candidate mesh, not historical cast or staging.
var total := 1024
var cell_m := 16.0
var frame := 0
var last_tick := 0
var samples: Array[float] = []

func _ready() -> void:
	var plan = JSON.parse_string(FileAccess.get_file_as_string("res://crowd-study.json"))
	if not plan is Dictionary:
		get_tree().quit(1)
		return
	total = int(plan["count"])
	cell_m = float(plan["cell_m"])
	var asset := preload("res://vat_asset.gd").load_asset("res://fixture-vat")
	if asset.is_empty():
		push_error("Neutral human VAT asset did not load")
		get_tree().quit(1)
		return
	var batch = preload("res://spatial_vat_batch.gd").new()
	batch.body_mesh = asset["mesh"]
	batch.ambient_material = asset["material"]
	batch.animation_margin_m = asset["margin"]+0.02
	batch.cell_m = cell_m
	var transforms: Array[Transform3D] = []
	var columns := ceili(sqrt(float(total)))
	var rng := RandomNumberGenerator.new()
	rng.seed = 308
	# Regular test studio slots only. Stable, jittered neutral sample transforms.
	for i in range(total):
		var x := (float(i%columns)-float(columns-1)*0.5)*2.0
		var z := (floorf(float(i)/float(columns))-float(columns-1)*0.5)*2.0
		var jitter := Vector3(rng.randf_range(-0.15,0.15),0,rng.randf_range(-0.15,0.15))
		transforms.append(Transform3D(Basis(Vector3.UP,rng.randf_range(-0.3,0.3)),Vector3(x,0,z)+jitter))
	batch.authored_transforms = transforms
	add_child(batch)
	var cam := Camera3D.new()
	var extent := float(columns)*2.0
	cam.position = Vector3(0,extent*1.9,extent*0.9)
	cam.fov = 42.0
	cam.far = extent*5.0
	add_child(cam)
	cam.look_at(Vector3.ZERO)
	cam.current = true
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-55,-35,0)
	light.light_energy = 1.2
	add_child(light)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.17,0.24,0.31)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.65,0.65,0.65)
	env.environment.ambient_light_energy = 0.9
	add_child(env)
	print("NEUTRAL_CROWD_ASSET ",JSON.stringify({"triangles":asset["metadata"]["triangles"],"vertices":asset["metadata"]["width"],"samples":asset["metadata"]["height"],"count":total}))
	last_tick = Time.get_ticks_usec()

func _process(_delta: float) -> void:
	frame += 1
	var tick := Time.get_ticks_usec()
	if frame>=4:
		samples.append(float(tick-last_tick)/1000.0)
	last_tick=tick
	if frame==11:
		print("NEUTRAL_CROWD_METRICS ",JSON.stringify({"instances":total,"frame_samples_ms":samples,"rendered_primitives":Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),"rendered_objects":Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME),"texture_memory_bytes":Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED),"buffer_memory_bytes":Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED),"draw_calls":Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),"video_memory_bytes":Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED),"engine":Engine.get_version_info()["string"],"adapter":RenderingServer.get_video_adapter_name()}))
