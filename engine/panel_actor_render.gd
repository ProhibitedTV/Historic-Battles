extends SceneTree
## Exact-frame native audition using source-informed wool PBR maps.
## No woodland/ordinary-life scene or publication promotion.
const Actor=preload("res://cloth_actor.gd")
const PIN="8d4fae684c5e46034babe71bbe943b35e9dece38a8c9222ff746364f5adda19c"
const WOOL_PINS={"albedo.png":"eb65791a2260c379612cbb66c27d59a4355eff2219fe1d7f0a94b0c1ee76a997","normal.png":"0374cd187f8c43999dd82c9b17186c2a7a0248b59643e13cfa553ac366ed301f","roughness.png":"f32f80a153e1cf223c9f731b4a2917712bc7ac99808b1d1ea1653de2cf7722b9"}
func load_wool(folder:String) -> StandardMaterial3D:
	var textures:Dictionary={}
	for name in WOOL_PINS:
		var path:=folder.path_join(name)
		if FileAccess.get_sha256(path)!=WOOL_PINS[name]:return null
		var image:=Image.load_from_file(path)
		if image==null or image.is_empty() or image.get_size()!=Vector2i(512,512):return null
		image.generate_mipmaps(name=="normal.png")
		textures[name]=ImageTexture.create_from_image(image)
	var material:=StandardMaterial3D.new()
	material.albedo_texture=textures["albedo.png"]
	material.normal_enabled=true
	material.normal_texture=textures["normal.png"]
	material.normal_scale=.65
	material.roughness_texture=textures["roughness.png"]
	material.roughness_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_RED
	material.roughness=1.
	material.metallic=0.
	material.metallic_specular=.25
	material.texture_repeat=true
	material.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	material.cull_mode=BaseMaterial3D.CULL_DISABLED
	# Panel chart coordinates approximate rest metres; the source tile
	# represents 32 mm. This is an illustrative weave-scale candidate.
	material.uv1_scale=Vector3(31.25,31.25,1)
	return material

# Render-only overrides: the Blender transparency shader does not survive
# GLTF export as alphaMode. Preserve the actual atlas and rig.
func refine_actor_materials(actor:Node3D) -> Dictionary:
	var eyes:=actor.find_children("SourceHighPolyEyes*","MeshInstance3D",true,false)
	if eyes.size()!=1 or eyes[0].mesh.get_surface_count()!=1:return {}
	var eye=eyes[0].get_active_material(0)
	if not eye is StandardMaterial3D or eye.albedo_texture==null:return {}
	var atlas:Image=eye.albedo_texture.get_image()
	if atlas==null or atlas.is_empty() or atlas.get_size()!=Vector2i(1024,1024):return {}
	if atlas.is_compressed() and atlas.decompress()!=OK:return {}
	var transparent:=0
	var opaque:=0
	for y in range(atlas.get_height()):
		for x in range(atlas.get_width()):
			var alpha:=atlas.get_pixel(x,y).a
			if alpha<.5:transparent+=1
			else:opaque+=1
	if transparent<10000 or opaque<1000000:return {}
	var corrected:StandardMaterial3D=eye.duplicate()
	corrected.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	corrected.alpha_scissor_threshold=.5
	eyes[0].set_surface_override_material(0,corrected)
	var hair_count:=0
	var brow_count:=0
	for instance in actor.find_children("*","MeshInstance3D",true,false):
		var is_hair:bool=instance.name.begins_with("ScalpRootedStrandHair")
		var is_brow:bool=instance.name.begins_with("AnatomicalBrowFibers")
		if not is_hair and not is_brow:continue
		for i in range(instance.mesh.get_surface_count()):
			var material=instance.get_active_material(i)
			if not material is StandardMaterial3D:return {}
			var refined:StandardMaterial3D=material.duplicate()
			refined.roughness=.59 if is_hair else .65
			refined.metallic_specular=.30 if is_hair else .24
			instance.set_surface_override_material(i,refined)
			if is_hair:hair_count+=1
			else:brow_count+=1
	if hair_count!=4 or brow_count!=1:return {}
	return {"eye_atlas_alpha_pixels":transparent,"eye_atlas_opaque_pixels":opaque,"eye_alpha_scissor":.5,"hair_surfaces":hair_count,"brow_surfaces":brow_count}

func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var args:=OS.get_cmdline_user_args()
	if args.size()!=5 or FileAccess.get_sha256(args[2])!=PIN:
		quit(1)
		return
	var textile:=load_wool(args[4])
	if textile==null:
		push_error("Source-informed plain wool material verification failed")
		quit(1)
		return
	var world:=Node3D.new()
	root.add_child(world)
	var actor:=Actor.new()
	world.add_child(actor)
	if textile==null or not actor.configure(args[0],args[1],textile):
		quit(1)
		return
	var presentation:=refine_actor_materials(actor.actor)
	if presentation.is_empty():
		push_error("Reviewed eye/hair material inventory failed")
		quit(1)
		return
	presentation["textile_id"]="wool-plain"
	presentation["textile_maps"]=WOOL_PINS
	presentation["textile_tile_m"]=.032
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
	camera.size=2.40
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
		# Project every cloth vertex and every measured joint. These bounds
		# audit the physical garment and skeleton, not the full skin mesh.
		var lower:=Vector2(INF,INF)
		var upper:=Vector2(-INF,-INF)
		var viewport_size:=Vector2(root.get_texture().get_size())
		var positions:PackedVector3Array=actor.cloth.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		for v in positions:
			var screen:=camera.unproject_position(actor.cloth.global_transform*v)/viewport_size
			lower=lower.min(screen)
			upper=upper.max(screen)
		for j in witness["joints_godot_m"][index]:
			var screen:=camera.unproject_position(actor.global_transform*Vector3(j[0],j[1],j[2]))/viewport_size
			lower=lower.min(screen)
			upper=upper.max(screen)
		if not lower.is_finite() or not upper.is_finite() or lower.x<.02 or lower.y<.02 or upper.x>.98 or upper.y>.98:
			push_error("Native cloth/joint framing cropped")
			quit(1)
			return
		var path:=args[3].path_join("frame-%04d.png"%index)
		if root.get_texture().get_image().save_png(path)!=OK:
			quit(1)
			return
		records.append({"frame":index,"sha256":FileAccess.get_sha256(path),"cloth_joint_bounds":[lower.x,lower.y,upper.x,upper.y]})
	var report:={"actor_sha256":FileAccess.get_sha256(args[1]),"cache_sha256":FileAccess.get_sha256(args[0].path_join("cloth.bin")),"fps":actor.cache.fps,"presentation":presentation,"frames":records,"visual_approved":false,"publication_approved":false}
	var file:=FileAccess.open(args[3].path_join("render.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify(report,"  ")+"\n")
	file.close()
	print("NATIVE_PANEL_RENDER ",records.size())
	world.queue_free()
	await process_frame
	quit(0)
