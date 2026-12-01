extends Node3D
## A neutral studio test, never a historical identity or approved costume.
@export var actor_scene: PackedScene
@export var cloth_texture: Texture2D
@export var cloth_normal: Texture2D
@export var skin_color: Texture2D
@export var skin_normal: Texture2D
@export var skin_roughness: Texture2D
@export var eye_texture: Texture2D
var player: AnimationPlayer
var clip := ""
var elapsed := 0.0
var warmup_remaining := 0
var external_clock := false
var skeletons: Array[Node] = []
@export_range(0.0,1.0) var weather_wetness := 0.0
func _ready() -> void:
	var actor := actor_scene.instantiate()
	add_child(actor)
	var bound := 0
	var hair_surfaces := 0
	var hair_triangles := 0
	var brow_triangles := 0
	var eyes_bound := 0
	var wet_hair := 0
	var wet_cloth := 0
	for item in actor.find_children("*","MeshInstance3D",true,false):
		var mesh := item as MeshInstance3D
		for i in range(mesh.mesh.get_surface_count()):
			var original := mesh.mesh.surface_get_material(i)
			if original != null and original.resource_name.contains("Woven cloth"):
				var material := StandardMaterial3D.new()
				material.albedo_texture = cloth_texture
				material.roughness = 0.88
				if weather_wetness>0.0:
					material.albedo_color=Color.WHITE.lerp(Color(.58,.57,.54),weather_wetness)
					material.roughness=lerpf(.88,.64,weather_wetness)
					wet_cloth+=1
				if cloth_normal != null:
					material.normal_enabled = true
					material.normal_texture = cloth_normal
					material.normal_scale = 0.55
					print("CHARACTER_WEAVE_NORMAL_BOUND")
				material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
				mesh.set_surface_override_material(i,material)
				bound += 1
			elif original != null and original.resource_name.contains("Sourced brown eye candidate"):
				if eye_texture==null:
					fail("Missing explicit eye texture")
					return
				var eye := StandardMaterial3D.new()
				eye.albedo_texture=eye_texture
				eye.albedo_color=Color(0.88,0.84,0.80)
				# The exact source atlas includes an alpha-zero outer corneal shell.
				# Opaque override previously hid the actual iris and pupil beneath it.
				eye.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
				eye.alpha_scissor_threshold=0.5
				eye.cull_mode=BaseMaterial3D.CULL_DISABLED
				eye.metallic_specular=0.3
				eye.roughness=0.28
				print("CHARACTER_EYE_SOURCE_ALPHA_BOUND ",eye.alpha_scissor_threshold)
				eye.clearcoat_enabled=true
				eye.clearcoat=0.25
				eye.clearcoat_roughness=0.12
				# Native overcast portrait shows hard white eye highlights. Keep
				# the exact sourced iris and alpha, but soften the reflection lobe.
				if weather_wetness>0.0:
					eye.metallic_specular=0.22
					eye.roughness=0.36
					eye.clearcoat=0.10
					eye.clearcoat_roughness=0.32
				eye.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
				mesh.set_surface_override_material(i,eye)
				eyes_bound+=1
			elif original != null and original.resource_name.contains("Anatomical eyebrow fibers"):
				var arrays := mesh.mesh.surface_get_arrays(i)
				var indices: PackedInt32Array=arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
				var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
				brow_triangles+=floori(float(indices.size() if not indices.is_empty() else vertices.size())/3.0)
			elif original != null and original.resource_name.contains("Strand hair fiber"):
				hair_surfaces+=1
				if weather_wetness>0.0 and original is StandardMaterial3D:
					var wet := original.duplicate() as StandardMaterial3D
					wet.albedo_color=wet.albedo_color.lerp(wet.albedo_color*Color(.66,.66,.66),weather_wetness)
					wet.roughness=lerpf(wet.roughness,.38,weather_wetness)
					wet.metallic_specular=.42
					mesh.set_surface_override_material(i,wet)
					wet_hair+=1
				var arrays := mesh.mesh.surface_get_arrays(i)
				var indices: PackedInt32Array=arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
				var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
				hair_triangles+=floori(float(indices.size() if not indices.is_empty() else vertices.size())/3.0)
			elif original != null and original.resource_name.contains("Neutral anatomical"):
				var skin := StandardMaterial3D.new()
				skin.albedo_color = Color(0.56,0.38,0.28)
				skin.roughness = 0.58
				skin.subsurf_scatter_enabled = true
				skin.subsurf_scatter_strength = 0.085
				if skin_color!=null and skin_normal!=null and skin_roughness!=null:
					skin.albedo_color=Color.WHITE
					skin.albedo_texture=skin_color
					skin.normal_enabled=true
					skin.normal_texture=skin_normal
					skin.normal_scale=0.38
					skin.roughness=1.0
					skin.roughness_texture=skin_roughness
					skin.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
					skin.uv1_scale=Vector3(4,4,1)
					print("CHARACTER_SKIN_MICRODETAIL_BOUND")
				var colors: PackedColorArray = mesh.mesh.surface_get_arrays(i)[Mesh.ARRAY_COLOR] if mesh.mesh.surface_get_arrays(i)[Mesh.ARRAY_COLOR]!=null else PackedColorArray()
				if not colors.is_empty():
					skin.vertex_color_use_as_albedo=true
					var tinted := 0
					for color in colors:
						if minf(color.r,minf(color.g,color.b))<0.85:tinted+=1
					if tinted<20:
						fail("Incomplete facial pigment colors")
						return
					print("CHARACTER_FACIAL_PIGMENT_BOUND ",tinted)
				if weather_wetness>0.0:
					skin.clearcoat_enabled=true
					# A uniform sharp wet coat reads as a pale forehead patch in
					# the completed overcast candidate. Reserve stronger wet sheen
					# for storm conditions and keep broad, subdued skin reflections.
					skin.clearcoat=.08*weather_wetness if weather_wetness<.7 else .18*weather_wetness
					skin.clearcoat_roughness=.55 if weather_wetness<.7 else .40
					skin.metallic_specular=.22 if weather_wetness<.7 else .35
				mesh.set_surface_override_material(i,skin)
				print("CHARACTER_SKIN_SCATTER_BOUND")
	if eye_texture!=null:
		if eyes_bound!=1:
			fail("Expected single bilateral eye material")
			return
		print("CHARACTER_SOURCED_EYES_BOUND ",eyes_bound)
	if brow_triangles>0:
		print("CHARACTER_BROW_FIBERS_BOUND ",brow_triangles)
	if hair_surfaces>0:
		print("CHARACTER_STRAND_HAIR_BOUND ",JSON.stringify({"surfaces":hair_surfaces,"triangles":hair_triangles}))
	if weather_wetness>0.0:
		if wet_cloth!=1 or wet_hair!=hair_surfaces:
			fail("Incomplete wet character surface binding")
			return
		print("NATIVE_WET_CHARACTER ",JSON.stringify({"wetness":weather_wetness,"cloth_surfaces":wet_cloth,"hair_surfaces":wet_hair,"eyes_unchanged":true}))
	if bound != 1:
		fail("Expected one explicit cloth material, got "+str(bound))
		return
	skeletons=actor.find_children("*","Skeleton3D",true,false)
	var players := actor.find_children("*","AnimationPlayer",true,false)
	if players.size()!=1:
		fail("Missing character animation player")
		return
	player = players[0] as AnimationPlayer
	for name in player.get_animation_list():
		if String(name).contains("NeutralArmStudy"): clip=String(name)
	if clip.is_empty():
		fail("Missing character study clip")
		return
	player.play(clip)
	player.pause()
	player.seek(0.0,true)
	print("CHARACTER_CLOTH_BOUND ",bound)
func _process(delta: float) -> void:
	if external_clock or player == null or clip.is_empty():return
	if warmup_remaining>0:
		warmup_remaining -= 1
		return
	elapsed += delta
	player.seek(minf(elapsed,player.get_animation(clip).length),true)
# One source performance spans the two human-scale angles. Sample by the
# integer edit frame, not independent per-shot accumulated delta.
func sample_editorial(frame: int) -> Dictionary:
	if player==null or clip.is_empty() or skeletons.size()!=1 or frame<0 or frame>120:return {}
	var duration := player.get_animation(clip).length
	if duration<=0.0:return {}
	var seconds := duration*float(frame)/120.0
	player.seek(seconds,true)
	var skeleton := skeletons[0] as Skeleton3D
	var pose: Array = []
	for i in range(skeleton.get_bone_count()):
		pose.append(skeleton.get_bone_pose(i))
	var hash := HashingContext.new()
	hash.start(HashingContext.HASH_SHA256)
	hash.update(var_to_bytes(pose))
	return {"performance_frame":frame,"sample_seconds":seconds,"source_duration_s":duration,"clip":clip,"bone_count":pose.size(),"pose_sha256":hash.finish().hex_encode()}

func fail(message: String) -> void:
	push_error(message)
	get_tree().quit(1)
