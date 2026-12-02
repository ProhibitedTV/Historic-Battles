extends SceneTree
## Exact-frame native audition only. The retired garment provides material,
## not geometry. No woodland/ordinary-life scene or publication promotion.
const Actor=preload("res://cloth_actor.gd")
const PIN="8d4fae684c5e46034babe71bbe943b35e9dece38a8c9222ff746364f5adda19c"
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var args:=OS.get_cmdline_user_args()
	if args.size()!=4 or FileAccess.get_sha256(args[2])!=PIN:
		quit(1)
		return
	var source:=GLTFDocument.new()
	var state:=GLTFState.new()
	if source.append_from_file(args[2],state)!=OK:
		quit(1)
		return
	var control:=source.generate_scene(state)
	if control==null:
		quit(1)
		return
	var tunics:=control.find_children("IndependentTwoPanelTunic*","MeshInstance3D",true,false)
	if tunics.size()!=1:
		control.free()
		quit(1)
		return
	var textile:Material=tunics[0].get_active_material(0)
	control.free()
	var world:=Node3D.new()
	root.add_child(world)
	var actor:=Actor.new()
	world.add_child(actor)
	if textile==null or not actor.configure(args[0],args[1],textile):
		quit(1)
		return
	var witness=JSON.parse_string(FileAccess.get_file_as_string(args[0].path_join("actor-samples.json")))
	var names:Array=witness["bone_names"]
	var root_index:=names.find("root")
	if root_index<0:
		quit(1)
		return
	var root_start:Array=witness["joints_godot_m"][0][root_index]
	var origin:=Vector3(root_start[0],root_start[1],root_start[2])
	var environment:=WorldEnvironment.new()
	environment.environment=Environment.new()
	environment.environment.background_mode=Environment.BG_COLOR
	environment.environment.background_color=Color(.075,.08,.08)
	environment.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	environment.environment.ambient_light_color=Color(.83,.86,.91)
	environment.environment.ambient_light_energy=.55
	environment.environment.tonemap_mode=Environment.TONE_MAPPER_ACES
	world.add_child(environment)
	var key:=DirectionalLight3D.new()
	key.rotation_degrees=Vector3(-42,-28,0)
	key.light_energy=1.1
	key.shadow_enabled=true
	world.add_child(key)
	var floor:=MeshInstance3D.new()
	var plane:=PlaneMesh.new()
	plane.size=Vector2(20,20)
	floor.mesh=plane
	floor.position.y=-.005
	var matte:=StandardMaterial3D.new()
	matte.albedo_color=Color(.13,.13,.12)
	matte.roughness=.95
	floor.material_override=matte
	world.add_child(floor)
	var camera:=Camera3D.new()
	world.add_child(camera)
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.size=2.25
	camera.current=true
	DirAccess.make_dir_recursive_absolute(args[3])
	var records:=[]
	for i in range(8):await process_frame
	for index in range(actor.cache.frame_count):
		if not actor.set_frame(index):
			quit(1)
			return
		var p:Array=witness["joints_godot_m"][index][root_index]
		var travel:=Vector3(p[0],p[1],p[2])-origin
		travel.y=0
		camera.position=Vector3(1.65,1.13,3.1)+travel
		camera.look_at(Vector3(0,.85,0)+travel)
		await process_frame
		await RenderingServer.frame_post_draw
		var path:=args[3].path_join("frame-%04d.png"%index)
		if root.get_texture().get_image().save_png(path)!=OK:
			quit(1)
			return
		records.append({"frame":index,"sha256":FileAccess.get_sha256(path)})
	var report:={"actor_sha256":FileAccess.get_sha256(args[1]),"cache_sha256":FileAccess.get_sha256(args[0].path_join("cloth.bin")),"fps":actor.cache.fps,"frames":records,"visual_approved":false,"publication_approved":false}
	var file:=FileAccess.open(args[3].path_join("render.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify(report,"  ")+"\n")
	file.close()
	print("NATIVE_PANEL_RENDER ",records.size())
	world.queue_free()
	await process_frame
	quit(0)
