extends SceneTree
## Native image evidence for the exact sampled actor; no finished-scene approval.
const Actor=preload("res://cloth_actor.gd")
# Reuse the actual correspondence-reviewed texture maps, but only after the
# native motion actor matches the exact fitted control's body topology and UVs.
# This is a presentation candidate; no change to rig, cache or VAT.
func apply_reviewed_skin(actor:Node3D, reference:String, diffuse:String, normal:String) -> bool:
	if FileAccess.get_sha256(reference)!="0e10ab23b8f83d62c5c89e8f78e3ef9736233ad3e2733567d4de5f837c78c972" or FileAccess.get_sha256(diffuse)!="268ee6d1ea9665f8050d040c7b47971884428628021418ae52f68912859f5e60" or FileAccess.get_sha256(normal)!="2bf3632a4bfb1631d9ae15568c7de5c7254c780e5168f1546827f32d50f5212d":
		return false
	var doc:=GLTFDocument.new()
	var state:=GLTFState.new()
	if doc.append_from_file(reference,state)!=OK:return false
	var control:=doc.generate_scene(state)
	if control==null:return false
	var source_bodies:=actor.find_children("MakeHumanBody*","MeshInstance3D",true,false)
	var control_bodies:=control.find_children("MakeHumanBody*","MeshInstance3D",true,false)
	var valid:=source_bodies.size()==1 and control_bodies.size()==1
	if valid:
		var mesh:Mesh=source_bodies[0].mesh
		var ref_mesh:Mesh=control_bodies[0].mesh
		valid=mesh!=null and ref_mesh!=null and mesh.get_surface_count()==ref_mesh.get_surface_count() and mesh.get_surface_count()>0
		if valid:
			for i in range(mesh.get_surface_count()):
				var a:=mesh.surface_get_arrays(i)
				var b:=ref_mesh.surface_get_arrays(i)
				var av:PackedVector3Array=a[Mesh.ARRAY_VERTEX]
				var bv:PackedVector3Array=b[Mesh.ARRAY_VERTEX]
				if a[Mesh.ARRAY_INDEX]!=b[Mesh.ARRAY_INDEX] or a[Mesh.ARRAY_TEX_UV]!=b[Mesh.ARRAY_TEX_UV] or av.size()!=bv.size():
					print("SKIN_CORRESPONDENCE topology or UV mismatch surface ",i)
					valid=false
					break
				var maximum:=0.0
				for j in range(av.size()):
					maximum=maxf(maximum,av[j].distance_to(bv[j]))
				print("SKIN_CORRESPONDENCE vertices ",av.size()," max position error m ",maximum)
				# Actual sealed GLBs have identical index/UV bytes and differ
				# by 2.271 micrometres in POSITION after round-trip export.
				if not is_finite(maximum) or maximum>.000005:
					valid=false
					break
	control.free()
	if not valid:return false
	var albedo:=Image.load_from_file(diffuse)
	var detail:=Image.load_from_file(normal)
	if albedo==null or detail==null or albedo.is_empty() or detail.is_empty():return false
	var skin:=StandardMaterial3D.new()
	skin.albedo_texture=ImageTexture.create_from_image(albedo)
	skin.roughness=.55
	skin.vertex_color_use_as_albedo=false
	skin.normal_enabled=true
	skin.normal_texture=ImageTexture.create_from_image(detail)
	skin.normal_scale=.45
	source_bodies[0].material_override=skin
	return true

func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var args:=OS.get_cmdline_user_args()
	if args.size()!=4 and args.size()!=5 and args.size()!=8:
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
	var skin_review:=args.size()==8
	if skin_review and not apply_reviewed_skin(actor.actor,args[5],args[6],args[7]):
		push_error("Reviewed skin source correspondence failed")
		quit(1)
		return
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
	if skin_review:
		environment.environment.ambient_light_energy=.55
		key.light_energy=.8
		fill.light_energy=.45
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
	var motion:=args.size()>=5 and args[4]=="motion"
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
	var receipt:={"actor_sha256":FileAccess.get_sha256(args[1]),"wrap_sha256":FileAccess.get_sha256(args[2]),"cache_binary_sha256":FileAccess.get_sha256(args[0].path_join("cloth.bin")),"fps":actor.cache.fps,"continuous_motion":motion,"reviewed_skin_applied":skin_review,"source_start_seconds":actor.actor_start_seconds,"frames":frames,"visual_approved":false,"historical_approved":false,"publication_approved":false}
	var file:=FileAccess.open(args[3].path_join("render.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify(receipt,"  ")+"\n")
	file.close()
	print("NATIVE_CLOTH_RENDER ",JSON.stringify(receipt))
	world.queue_free()
	await process_frame
	quit(0)
