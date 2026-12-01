extends Node3D
## Isolated abstract cuboid LOD diagnostic. Not a human or historical scene.
var frame := 0
var camera: Camera3D
var use_hlod := false

func _ready() -> void:
	use_hlod = "--hlod" in OS.get_cmdline_user_args()
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(0.75,0.48,0.27)
	var detail := MeshInstance3D.new()
	detail.name = "Detail"
	var box := BoxMesh.new()
	box.size = Vector3(1.6,1.2,0.8)
	box.subdivide_width = 24
	box.subdivide_height = 24
	box.subdivide_depth = 24
	detail.mesh = box
	detail.material_override = mat
	add_child(detail)
	if use_hlod:
		var proxy := MeshInstance3D.new()
		proxy.name = "Proxy"
		var low := BoxMesh.new()
		low.size = box.size
		proxy.mesh = low
		proxy.material_override = mat
		add_child(proxy)
		if not preload("res://native_static_hlod.gd").bind_detail_to_proxy(detail,proxy,7.0,0.5):
			push_error("HLOD binding failed")
			get_tree().quit(1)
			return
		print("NATIVE_HLOD_BINDING ",JSON.stringify({"distance":proxy.visibility_range_begin,"margin":proxy.visibility_range_begin_margin,"dependency":str(detail.visibility_parent),"fade_mode":proxy.visibility_range_fade_mode}))
	camera = Camera3D.new()
	camera.position = Vector3(0,0,3)
	add_child(camera)
	camera.current = true
	camera.look_at(Vector3.ZERO)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.12,0.19,0.25)
	add_child(env)

func _process(_delta: float) -> void:
	frame += 1
	if frame == 9:
		camera.position.z = 12.0
	if frame == 17:
		camera.position.z = 3.0
	if frame in [6,14,22]:
		print("NATIVE_HLOD_SAMPLE ",JSON.stringify({"frame":frame,"distance":camera.position.z,"primitives":Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),"draw_calls":Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),"objects":Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)}))
