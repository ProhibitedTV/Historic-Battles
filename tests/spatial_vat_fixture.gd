extends Node3D
## Partitioned abstract panel benchmark. Same camera, geometry and phases as baseline.
var frame := 0
var instance_total := 1024
var started := 0
var samples: Array[float] = []
func _ready() -> void:
	var asset := preload("res://vat_asset.gd").load_asset("res://fixture-vat")
	if asset.is_empty():
		push_error("VAT load failed")
		get_tree().quit(1)
		return
	var batch = preload("res://spatial_vat_batch.gd").new()
	batch.cell_m = 16.0
	batch.body_mesh = asset["mesh"]
	batch.ambient_material = asset["material"]
	batch.animation_margin_m = asset["margin"]+0.02
	var transforms: Array[Transform3D] = []
	for i in range(1024):
		transforms.append(Transform3D(Basis.IDENTITY,Vector3((i%32-15.5)*0.7,0,-float(i/32)*0.7)))
	# Synthetic offscreen panels exercise renderer culling without changing the picture.
	if "--offscreen-panels" in OS.get_cmdline_user_args():
		for i in range(512):
			transforms.append(Transform3D(Basis.IDENTITY,Vector3(1000.0+float(i%32)*0.7,0,-float(i/32)*0.7)))
	instance_total = transforms.size()
	batch.authored_transforms = transforms
	add_child(batch)
	var cam := Camera3D.new()
	cam.position = Vector3(0,17,20)
	add_child(cam)
	cam.look_at(Vector3(0,0,-9))
	cam.current = true
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-50,-25,0)
	add_child(light)
	var environment := WorldEnvironment.new()
	environment.environment = Environment.new()
	environment.environment.background_mode = Environment.BG_COLOR
	environment.environment.background_color = Color(0.17,0.24,0.31)
	environment.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.environment.ambient_light_color = Color(0.6,0.65,0.75)
	environment.environment.ambient_light_energy = 0.8
	add_child(environment)
	started = Time.get_ticks_usec()
func _process(_delta: float) -> void:
	frame += 1
	if frame>=4:
		samples.append(float(Time.get_ticks_usec()-started)/1000.0)
	started=Time.get_ticks_usec()
	if frame==15:
		print("VAT_FIXTURE_METRICS ",JSON.stringify({"instances":instance_total,"frame_samples":samples,"rendered_primitives":Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),"rendered_objects":Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME),"texture_memory_bytes":Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED),"buffer_memory_bytes":Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED),"draw_calls":Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),"video_memory_bytes":Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED),"engine":Engine.get_version_info()["string"]}))
