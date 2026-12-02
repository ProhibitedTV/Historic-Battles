extends SceneTree
## Native image evidence for the exact sampled actor; no finished-scene approval.
const Actor=preload("res://cloth_actor.gd")
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var args:=OS.get_cmdline_user_args()
	if args.size()!=4 and args.size()!=5:
		quit(1)
		return
	var document:=GLTFDocument.new()
	var state:=GLTFState.new()
	if document.append_from_file(args[2],state)!=OK:
		quit(1)
		return
	var wrap:=document.generate_scene(state)
	var meshes:Array=[wrap] if wrap is MeshInstance3D else wrap.find_children("*","MeshInstance3D",true,false)
	if meshes.size()!=1:
		quit(1)
		return
	var textile:Material=meshes[0].get_active_material(0)
	var world:=Node3D.new()
	root.add_child(world)
	var actor:=Actor.new()
	world.add_child(actor)
	if not actor.configure(args[0],args[1],textile):
		quit(1)
		return
	wrap.free()
	var environment:=WorldEnvironment.new()
	environment.environment=Environment.new()
	environment.environment.background_mode=Environment.BG_COLOR
	environment.environment.background_color=Color(.035,.04,.045)
	environment.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	environment.environment.ambient_light_color=Color(.7,.74,.78)
	environment.environment.ambient_light_energy=.3
	environment.environment.tonemap_mode=Environment.TONE_MAPPER_ACES
	world.add_child(environment)
	var key:=DirectionalLight3D.new()
	key.rotation_degrees=Vector3(-35,-30,0)
	key.light_energy=1.3
	key.shadow_enabled=true
	world.add_child(key)
	var fill:=OmniLight3D.new()
	fill.position=Vector3(-2,1.8,2)
	fill.light_energy=2
	fill.omni_range=6
	world.add_child(fill)
	var floor:=MeshInstance3D.new()
	var plane:=PlaneMesh.new()
	plane.size=Vector2(6,6)
	floor.mesh=plane
	floor.position.y=-.005
	var matte:=StandardMaterial3D.new()
	matte.albedo_color=Color(.10,.105,.11)
	matte.roughness=.9
	floor.material_override=matte
	world.add_child(floor)
	var camera:=Camera3D.new()
	world.add_child(camera)
	camera.position=Vector3(.18,1.14,3.1)
	camera.look_at(Vector3(0,.95,0))
	camera.fov=38
	camera.current=true
	DirAccess.make_dir_recursive_absolute(args[3])
	for i in range(8):await process_frame
	var motion:=args.size()==5 and args[4]=="motion"
	var indices:Array=range(actor.cache.frame_count) if motion else [0,actor.cache.frame_count/2,actor.cache.frame_count-1]
	var frames:=[]
	for index in indices:
		if not actor.set_frame(index):
			quit(1)
			return
		await process_frame
		await RenderingServer.frame_post_draw
		var path:=args[3].path_join("frame-%04d.png"%index)
		if root.get_texture().get_image().save_png(path)!=OK:
			quit(1)
			return
		frames.append({"cache_index":index,"path":path.get_file(),"sha256":FileAccess.get_sha256(path)})
	var receipt:={"actor_sha256":FileAccess.get_sha256(args[1]),"wrap_sha256":FileAccess.get_sha256(args[2]),"cache_binary_sha256":FileAccess.get_sha256(args[0].path_join("cloth.bin")),"fps":actor.cache.fps,"continuous_motion":motion,"source_start_seconds":actor.actor_start_seconds,"frames":frames,"visual_approved":false,"historical_approved":false,"publication_approved":false}
	var file:=FileAccess.open(args[3].path_join("render.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify(receipt,"  ")+"\n")
	file.close()
	print("NATIVE_CLOTH_RENDER ",JSON.stringify(receipt))
	world.queue_free()
	await process_frame
	quit(0)
