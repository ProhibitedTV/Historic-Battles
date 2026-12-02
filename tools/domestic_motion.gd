extends Node3D
# Illustrative domestic architecture. No historical event or excavated object claim.
var camera: Camera3D
var start: Vector3
var finish: Vector3
var target: Vector3
var frames := 0
var frame := 0
const WARMUP := 16
func fail(msg: String) -> void:
	push_error(msg)
	get_tree().quit(1)
func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size()!=2 or RenderingServer.get_current_rendering_method()!="forward_plus":
		fail("Expected native domestic motion order")
		return
	frames=int(args[1])
	if frames<48 or frames>1200:
		fail("Invalid domestic motion duration")
		return
	var house := (load("res://art/domestic/post_built_house/post_built_house.tscn") as PackedScene).instantiate()
	add_child(house)
	var env := Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color(.32,.38,.43)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color(.73,.79,.84)
	env.ambient_light_energy=.35
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	env.ssao_enabled=true
	env.ssil_enabled=true
	var world:=WorldEnvironment.new()
	world.environment=env
	add_child(world)
	var sun:=DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-38,-24,0)
	sun.light_energy=.85
	sun.shadow_enabled=true
	add_child(sun)
	camera=Camera3D.new()
	add_child(camera)
	camera.current=true
	camera.near=.05
	match args[0]:
		"exterior":
			start=Vector3(8.9,3.0,-11.5)
			finish=Vector3(7.7,3.1,-12.3)
			target=Vector3(0,1.9,0)
			camera.fov=48
			var ground:=MeshInstance3D.new()
			var plane:=PlaneMesh.new()
			plane.size=Vector2(40,40)
			ground.mesh=plane
			ground.position.y=-.165
			var mat:=StandardMaterial3D.new()
			mat.albedo_color=Color(.24,.21,.16)
			mat.roughness=.95
			ground.material_override=mat
			add_child(ground)
		"interior":
			start=Vector3(.75,1.5,-3.65)
			finish=Vector3(.2,1.55,-3.35)
			target=Vector3(-1.8,.85,1.1)
			camera.fov=64
		_:
			fail("Unknown domestic view")
			return
	# Test camera center and six axial offset segments against actual authored mesh triangles.
	# These rays are a discrete clearance witness, not a complete capsule sweep.
	var checked:=0
	for item in house.find_children("*","MeshInstance3D",true,false):
		var mesh_node:=item as MeshInstance3D
		if mesh_node.mesh==null:continue
		var faces:PackedVector3Array=mesh_node.mesh.get_faces()
		for i in range(0,faces.size(),3):
			var a:Vector3=mesh_node.global_transform*faces[i]
			var b:Vector3=mesh_node.global_transform*faces[i+1]
			var c:Vector3=mesh_node.global_transform*faces[i+2]
			for offset in [Vector3.ZERO,Vector3.RIGHT*.10,Vector3.LEFT*.10,Vector3.UP*.10,Vector3.DOWN*.10,Vector3.FORWARD*.10,Vector3.BACK*.10]:
				checked+=1
				if Geometry3D.segment_intersects_triangle(start+offset,finish+offset,a,b,c)!=null:
					fail("Domestic camera path intersects source geometry")
					return
	camera.position=start
	camera.look_at(target)
	var settings:={}
	for name in ["anti_aliasing/quality/use_taa","anti_aliasing/quality/use_debanding","textures/default_filters/anisotropic_filtering_level","lights_and_shadows/directional_shadow/size","lights_and_shadows/directional_shadow/soft_shadow_filter_quality","environment/volumetric_fog/volume_size","environment/volumetric_fog/volume_depth","environment/ssao/half_size","environment/ssao/quality","environment/ssil/half_size","environment/ssil/quality","environment/subsurface_scattering/subsurface_scattering_quality"]:
		settings[name]=ProjectSettings.get_setting("rendering/"+name)
	print("NATIVE_RENDER_SETTINGS ",JSON.stringify({"settings":settings,"taa":get_viewport().use_taa,"debanding":get_viewport().use_debanding,"warmup_frames":WARMUP}))
	print("DOMESTIC_CAMERA_PATH ",JSON.stringify({"view":args[0],"start":[start.x,start.y,start.z],"end":[finish.x,finish.y,finish.z],"travel_m":start.distance_to(finish),"triangle_segment_tests":checked,"intersection_count":0,"historical_approved":false}))
func _process(_delta:float) -> void:
	if camera==null or frames<48:return
	if frame<WARMUP:
		frame+=1
		if frame==WARMUP:print("NATIVE_RENDER_WARMUP_COMPLETE")
		return
	var t:=clampf(float(frame-WARMUP)/float(frames-1),0.0,1.0)
	camera.position=start.lerp(finish,t)
	camera.look_at(target)
	if frame==WARMUP+frames-1:print("DOMESTIC_MOTION_COMPLETE ",frames)
	frame+=1
