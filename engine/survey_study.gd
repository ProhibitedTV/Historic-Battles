extends Node3D
## Survey study, not a historical reconstruction. No procedural elevation.
@export var reviewed_tree_meshes: Array[Mesh] = []
@export var candidate_tree_scenes: Array[PackedScene] = []
@export var allow_candidate_vegetation := false
@export var placement_mask: Texture2D
@export var alternate_bark_color: Texture2D
@export var alternate_bark_normal: Texture2D
@export var alternate_bark_roughness: Texture2D
@export var bark_color: Texture2D
@export var bark_normal: Texture2D
@export var bark_roughness: Texture2D
@export var seed_value := 308
@export var candidate_tree_count := 100
@export var view_preset := 0
@export var enhanced_woodland := false
@export var natural_groves := false
@export var cinematic47 := false
@export var historical_weather: Dictionary = {}
@export var historical_bounce := ""
@export var canopy_light_review := false
@export var historical_sky_review := false
@export var historical_sky_path := ""
@export var sourced_fern_scene: PackedScene
@export var diversity_scenes: Array[PackedScene] = []
@export var external_woodland_scenes: Array[PackedScene] = []
@export var preview_pacing := false
@export var editorial_landscape_look := ""
@export var render_warmup_frames := 0
var warmup_remaining := 0
var weather_controller: Node3D
@export var full_body_framing := false
@export var directed_continuity := false
@export var editorial_start_frame := -1
var editorial_local_frame := 0
var editorial_first: Dictionary = {}
var editorial_last: Dictionary = {}
@export var population_study := false
var standing_tree_roots: Array[Vector2] = []
var population: Node3D
var full_body_margin := 1.0
var full_body_samples := 0
@export var study_actor_scene: PackedScene
@export var study_cloth_texture: Texture2D
@export var study_cloth_normal: Texture2D
@export var study_skin_color: Texture2D
@export var study_skin_normal: Texture2D
@export var study_skin_roughness: Texture2D
@export var study_eye_texture: Texture2D
var study_actor: Node3D
@onready var surface = $Surface
@onready var camera: Camera3D = $Camera
var elapsed := 0.0
var seconds := 1.0
var foliage_material: ShaderMaterial
var bark_tints: Array[Color] = []

func _ready() -> void:
	if not surface.load_surface():
		fail("Native survey surface load failed")
		return
	warmup_remaining = render_warmup_frames
	seconds = maxf(float(get_meta("shot_seconds",1.0)),0.001)
	if not candidate_tree_scenes.is_empty():
		if not allow_candidate_vegetation or not reviewed_tree_meshes.is_empty():
			fail("Candidate vegetation requires explicit isolated study mode")
			return
		for packed in candidate_tree_scenes:
			var instance := packed.instantiate()
			var meshes := instance.find_children("*","MeshInstance3D",true,false)
			if instance is MeshInstance3D:
				meshes.push_front(instance)
			if meshes.size() != 1 or meshes[0].mesh == null:
				instance.free()
				fail("Expected one native tree mesh per candidate scene")
				return
			var mesh: Mesh = meshes[0].mesh
			if bark_color != null:
				if bark_normal == null or bark_roughness == null or mesh.get_surface_count() != 2:
					instance.free()
					fail("Incomplete explicit bark material")
					return
				var material := StandardMaterial3D.new()
				material.albedo_texture = bark_color
				material.normal_enabled = true
				material.normal_texture = bark_normal
				material.roughness_texture = bark_roughness
				material.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
				material.roughness = 1.0
				if alternate_bark_color!=null and alternate_bark_normal!=null and alternate_bark_roughness!=null and reviewed_tree_meshes.size()%2==1:
					material.albedo_texture=alternate_bark_color
					material.normal_texture=alternate_bark_normal
					material.roughness_texture=alternate_bark_roughness
					material.roughness_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_RED
					print("NATIVE_ALTERNATE_BARK_BOUND ",reviewed_tree_meshes.size())
				var palette: Array[Color]=[Color(0.69,0.61,0.49),Color(0.56,0.61,0.47),Color(0.87,0.83,0.72),Color(0.54,0.43,0.34),Color(0.69,0.71,0.60),Color(0.75,0.65,0.56)]
				material.albedo_color=palette[reviewed_tree_meshes.size()%palette.size()]
				bark_tints.append(material.albedo_color)
				mesh.surface_set_material(0,material)
				print("EXPLICIT_BARK_BOUND")
			if enhanced_woodland and mesh.get_surface_count() == 2:
				var leaf_arrays := mesh.surface_get_arrays(1)
				var leaf_uv: PackedVector2Array = leaf_arrays[Mesh.ARRAY_TEX_UV]
				var leaf_vertices: PackedVector3Array = leaf_arrays[Mesh.ARRAY_VERTEX]
				if leaf_uv.is_empty() or leaf_uv.size()!=leaf_vertices.size():
					instance.free()
					fail("Leaf material requires complete modeled blade UVs")
					return
				if foliage_material == null:
					foliage_material = ShaderMaterial.new()
					foliage_material.shader = preload("res://foliage_wind.gdshader")
					foliage_material.set_shader_parameter("midrib_width",0.012)
					foliage_material.set_shader_parameter("lateral_veins",7.0)
					foliage_material.set_shader_parameter("transmission_strength",0.36)
					foliage_material.set_shader_parameter("wind_strength",0.045)
				mesh.surface_set_material(1,foliage_material)
				print("NATIVE_FOLIAGE_BINDING ",JSON.stringify({"shader":foliage_material.shader.resource_path,"uv_vertices":leaf_uv.size(),"midrib_width":foliage_material.get_shader_parameter("midrib_width"),"lateral_veins":foliage_material.get_shader_parameter("lateral_veins"),"transmission_strength":foliage_material.get_shader_parameter("transmission_strength"),"wind_strength":foliage_material.get_shader_parameter("wind_strength")}))
			reviewed_tree_meshes.append(mesh)
			instance.free()
	if not reviewed_tree_meshes.is_empty():
		if placement_mask == null:
			fail("Vegetation requires an explicit ecological mask")
			return
		scatter()
		if enhanced_woodland:
			var detail = preload("res://woodland_detail.gd").new()
			add_child(detail)
			if not detail.populate(surface,seed_value,sourced_fern_scene):
				fail("Ground detail placement failed")
				return
			if not diversity_scenes.is_empty():
				var diversity = preload("res://botanical_diversity.gd").new()
				add_child(diversity)
				var focus_points: Array[Vector2] = []
				var shot_index := clampi(view_preset,0,4)
				for step in range(5):
					var t := float(step)/4.0
					var origin := camera_path(t)
					var uv: Vector2 = SHOT_TARGETS_START[shot_index].lerp(SHOT_TARGETS_END[shot_index],t)
					var target := Vector2(surface.x0+uv.x*(surface.cols-1),surface.z0+uv.y*(surface.rows-1))
					for fraction in [0.22,0.42,0.62]:
						focus_points.append(origin.lerp(target,fraction))
				if not diversity.populate(surface,diversity_scenes,seed_value,focus_points):
					fail("Incomplete native botanical diversity")
					return
			var understory = preload("res://woodland_understory.gd").new()
			add_child(understory)
			var organic: Dictionary=understory.populate(surface,seed_value)
			if organic.is_empty():
				fail("Incomplete V4 understory")
				return
			print("NATIVE_UNDERSTORY ",JSON.stringify(organic))
			var context = get_node_or_null("ContextSurface")
			if context==null:
				fail("Missing native distant survey")
				return
			var distant = preload("res://distant_woodland.gd").new()
			add_child(distant)
			var background: Dictionary=distant.populate(surface,context,reviewed_tree_meshes,seed_value)
			if background.is_empty():
				fail("Incomplete distant forest")
				return
			print("NATIVE_DISTANT_FOREST ",JSON.stringify(background))
			var tints: Array=[]
			for tint in bark_tints:tints.append([tint.r,tint.g,tint.b])
			print("NATIVE_BARK_VARIATION ",JSON.stringify({"colors":tints,"shared_scan":true}))
			var sun := get_node_or_null("Sun") as DirectionalLight3D
			if sun==null:
				fail("Missing woodland light")
				return
			print("NATIVE_WOODLAND_LIGHT ",JSON.stringify({"sun_energy":sun.light_energy,"angular_distance_deg":sun.light_angular_distance}))
			var deadwood = preload("res://deadwood.gd").new()
			add_child(deadwood)
			if not deadwood.populate(surface,seed_value,bark_color,bark_normal,bark_roughness):
				fail("Incomplete grounded deadwood study")
				return
	if not external_woodland_scenes.is_empty():
		if not enhanced_woodland:
			fail("External woodland requires isolated enhanced study")
			return
		var sourced := preload("res://external_woodland.gd").new()
		add_child(sourced)
		var origin := camera_path(0.5)
		var target_uv: Vector2 = SHOT_TARGETS_START[clampi(view_preset,0,4)].lerp(SHOT_TARGETS_END[clampi(view_preset,0,4)],0.5)
		var target := Vector2(surface.x0+target_uv.x*(surface.cols-1),surface.z0+target_uv.y*(surface.rows-1))
		var witness: Dictionary = sourced.populate(surface,external_woodland_scenes,origin,target,standing_tree_roots,seed_value)
		if witness.is_empty():
			fail("External woodland native placement failed")
			return
		print("NATIVE_EXTERNAL_WOODLAND ",JSON.stringify(witness))
	if study_actor_scene != null:
		if not enhanced_woodland or study_cloth_texture == null:
			fail("Character study needs enhanced woodland and explicit cloth")
			return
		if not place_study_actor():return
		var focus := CameraAttributesPractical.new()
		focus.dof_blur_far_enabled = true
		focus.dof_blur_far_distance = 6.5 if full_body_framing else 4.2
		focus.dof_blur_far_transition = 5.0
		focus.dof_blur_amount = 0.075
		camera.attributes = focus
		print("NATIVE_PORTRAIT_FOCUS ",JSON.stringify({"far_enabled":focus.dof_blur_far_enabled,"distance_m":focus.dof_blur_far_distance,"amount":focus.dof_blur_amount}))
	pose(0.0)
	if editorial_start_frame>=0 and study_actor!=null:
		editorial_first=study_actor.sample_editorial(editorial_start_frame-60)
		if editorial_first.is_empty():
			fail("Invalid editorial starting performance")
			return
	if population_study:
		if study_actor==null or not full_body_framing or standing_tree_roots.is_empty():
			fail("Population requires full-quality actor and surveyed forest")
			return
		population=preload("res://woodland_population.gd").new()
		add_child(population)
		if not population.populate(surface,camera,study_actor.position,standing_tree_roots,seed_value):
			fail("Incomplete populated woodland camera study")
			return
	if not historical_weather.is_empty():
		weather_controller = preload("res://historical_weather.gd").new()
		add_child(weather_controller)
		var receipt: Dictionary=weather_controller.configure(historical_weather,$Environment,$Sun,$Terrain.ground_material,foliage_material,surface,camera)
		if receipt.is_empty():
			fail("Historical atmosphere setup failed")
			return
		if not editorial_landscape_look.is_empty():
			var landscape_env: Environment = $Environment.environment
			match editorial_landscape_look:
				"regional-depth":
					landscape_env.volumetric_fog_ambient_inject = 0.38
				"storm-separation":
					landscape_env.volumetric_fog_ambient_inject = 0.20
					landscape_env.tonemap_exposure = 1.38
				_:
					fail("Unknown editorial landscape look")
					return
			receipt["fog_ambient_inject"] = landscape_env.volumetric_fog_ambient_inject
			receipt["tonemap_exposure"] = landscape_env.tonemap_exposure
			print("NATIVE_EDITORIAL_LANDSCAPE_LOOK ", editorial_landscape_look)
		if historical_sky_review:
			var sky_receipt: Dictionary=preload("res://historical_panorama.gd").install($Environment.environment,historical_sky_path,float(historical_weather.sky_energy))
			if sky_receipt.is_empty():
				fail("Historical panorama setup failed")
				return
			if not historical_sky_path.is_empty():
				receipt["sky_shader"]=""
				receipt["sky_mode"]="panorama"
			print("NATIVE_HISTORICAL_SKY ",JSON.stringify(sky_receipt))
		print("NATIVE_HISTORICAL_WEATHER ",JSON.stringify(receipt))
	if canopy_light_review:
		var canopy = preload("res://canopy_light_review.gd")
		var canopy_receipt: Dictionary=canopy.configure($Environment.environment,$Sun)
		if canopy_receipt.is_empty():
			fail("Invalid isolated canopy lighting candidate")
			return
		print("NATIVE_CANOPY_LIGHT ",JSON.stringify(canopy_receipt))
	if not historical_bounce.is_empty():
		if historical_weather.is_empty() or historical_bounce not in ["off","on","no-occlusion"]:
			fail("Invalid historical bounce study")
			return
		var env: Environment=$Environment.environment
		env.sdfgi_enabled=historical_bounce!="off"
		env.sdfgi_use_occlusion=historical_bounce!="no-occlusion"
		env.sdfgi_read_sky_light=true
		env.sdfgi_cascades=4
		env.sdfgi_min_cell_size=.25
		env.sdfgi_energy=.65
		env.volumetric_fog_gi_inject=.25
		var static_meshes:=0
		var static_batches:=0
		for item in find_children("*","GeometryInstance3D",true,false):
			if item is MeshInstance3D or item is MultiMeshInstance3D:
				if item is MultiMeshInstance3D and item.multimesh!=null and item.multimesh.mesh is QuadMesh:continue
				if study_actor!=null and study_actor.is_ancestor_of(item):continue
				item.gi_mode=GeometryInstance3D.GI_MODE_STATIC
				if item is MultiMeshInstance3D:static_batches+=1
				else:static_meshes+=1
		print("NATIVE_HISTORICAL_BOUNCE ",JSON.stringify({"enabled":env.sdfgi_enabled,"energy":env.sdfgi_energy,"sky_read":env.sdfgi_read_sky_light,"occlusion":env.sdfgi_use_occlusion,"cell_m":env.sdfgi_min_cell_size,"cascades":env.sdfgi_cascades,"fog_gi":env.volumetric_fog_gi_inject,"static_meshes":static_meshes,"static_batches":static_batches,"direct_energy":$Sun.light_energy,"exposure":env.tonemap_exposure,"ambient_energy":env.ambient_light_energy}))
	if cinematic47:
		var rig = preload("res://cinematic_lighting47.gd").new()
		add_child(rig)
		var record: Dictionary=rig.configure(surface,$Environment,camera,study_actor,$Sun,foliage_material)
		if record.is_empty():
			fail("Godot 4.7 cinematic lighting unavailable")
			return
		print("NATIVE_CINEMATIC47 ",JSON.stringify(record))
	if editorial_start_frame>=0:
		if foliage_material!=null:foliage_material.set_shader_parameter("wind_seconds",float(editorial_start_frame)/30.0)
		if weather_controller!=null:weather_controller.advance(float(editorial_start_frame)/30.0,camera)
	if render_warmup_frames>0:
		var settings := {}
		for name in ["anti_aliasing/quality/use_taa","anti_aliasing/quality/use_debanding","textures/default_filters/anisotropic_filtering_level","lights_and_shadows/directional_shadow/size","lights_and_shadows/directional_shadow/soft_shadow_filter_quality","environment/volumetric_fog/volume_size","environment/volumetric_fog/volume_depth","environment/ssao/half_size","environment/ssao/quality","environment/ssil/half_size","environment/ssil/quality","environment/subsurface_scattering/subsurface_scattering_quality"]:
			settings[name] = ProjectSettings.get_setting("rendering/"+name)
		print("NATIVE_RENDER_SETTINGS ",JSON.stringify({"settings":settings,"taa":get_viewport().use_taa,"debanding":get_viewport().use_debanding,"warmup_frames":render_warmup_frames}))

func place_study_actor() -> bool:
	# Neutral portrait-scale staging inside the illustrative camera clearing.
	# Search for local level footing; no assertion of an ancient location.
	for i in range(19):
		var t := 0.2+float(i)*0.03
		var x: float = surface.x0+lerpf(0.25,0.75,t)*(surface.cols-1)
		var z: float = surface.z0+lerpf(0.75,0.56,t)*(surface.rows-1)
		var h: float = surface.elevation_at(x,z)
		var slope: float = surface.slope_at(x,z)
		var camera_h: float = surface.elevation_at(x,z+(4.4 if full_body_framing else 2.8))
		if not is_finite(h) or not is_finite(camera_h) or not is_finite(slope) or slope>12.0 or absf(camera_h-h)>0.5:continue
		# Both angles must select the same surveyed footing. Check endpoints
		# of each camera traverse, independent of the requested shot.
		if directed_continuity:
			var valid := true
			for offset: Vector2 in [Vector2(0,2.8),Vector2(.28,2.8),Vector2(0,4.4),Vector2(.45,4.4)]:
				var sample: float = surface.elevation_at(x+offset.x,z+offset.y)
				if not is_finite(sample) or absf(sample-h)>.5:valid=false
			if not valid:continue
		study_actor = preload("res://character_study.gd").new()
		study_actor.actor_scene = study_actor_scene
		study_actor.cloth_texture = study_cloth_texture
		study_actor.cloth_normal = study_cloth_normal
		study_actor.skin_color = study_skin_color
		study_actor.skin_normal = study_skin_normal
		study_actor.skin_roughness = study_skin_roughness
		study_actor.eye_texture = study_eye_texture
		study_actor.warmup_remaining = render_warmup_frames
		study_actor.external_clock=editorial_start_frame>=0
		study_actor.weather_wetness = float(historical_weather.get("wetness",0.0))
		study_actor.position = Vector3(x,h+0.015,z)
		add_child(study_actor)
		print("WOODLAND_ACTOR_GROUND_OFFSET ",study_actor.position.y-h)
		if directed_continuity:
			print("NATIVE_DIRECTED_ANCHOR ",JSON.stringify({"position_m":[x,h+.015,z],"ground_m":h,"slope_deg":slope,"candidate_index":i,"yaw_deg":study_actor.rotation_degrees.y}))
		return true
	fail("No safe level footing for portrait study")
	return false

func scatter() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var mask := placement_mask.get_image()
	if mask == null or mask.is_empty():
		fail("Invalid ecological mask")
		return
	var accepted: Array[Vector2] = []
	var batches := {}
	var tree_proportions = preload("res://tree_proportions.gd")
	var min_aspect := INF
	var max_aspect := 0.0
	var grove = preload("res://grove_distribution.gd").new(seed_value)
	for i in range(candidate_tree_count if not natural_groves else 2200):
		if natural_groves and accepted.size()==177:break
		var u := rng.randf_range(0.02,0.98)
		var v := rng.randf_range(0.02,0.98)
		var pixel := mask.get_pixel(int(u*(mask.get_width()-1)),int(v*(mask.get_height()-1)))
		if rng.randf() > pixel.r: continue
		var x: float = surface.x0+u*(surface.cols-1)
		var z: float = surface.z0+v*(surface.rows-1)
		var point := Vector2(x,z)
		var start := Vector2(surface.x0+0.25*(surface.cols-1),surface.z0+0.75*(surface.rows-1))
		var finish := Vector2(surface.x0+0.75*(surface.cols-1),surface.z0+0.56*(surface.rows-1))
		if point.distance_to(Geometry2D.get_closest_point_to_segment(point,start,finish)) < 7.0: continue
		if natural_groves and rng.randf()>grove.density(point):continue
		var crowded := false
		for old in accepted:
			var separation: float=maxf(grove.spacing(point),grove.spacing(old)) if natural_groves else 4.0
			if point.distance_squared_to(old)<separation*separation:
				crowded = true
				break
		if crowded: continue
		var h: float = surface.elevation_at(x,z)
		var slope: float = surface.slope_at(x,z)
		if not is_finite(h) or not is_finite(slope) or slope>28.0: continue
		var variant := i%reviewed_tree_meshes.size()
		var angle := rng.randf_range(0,TAU)
		var factor := rng.randf_range(0.65,1.45) if enhanced_woodland else rng.randf_range(0.9,1.1)
		var basis := Basis(Vector3.UP,angle).scaled(Vector3.ONE*factor)
		if enhanced_woodland:
			basis=tree_proportions.pose(angle,factor,seed_value,accepted.size(),0.65,1.45)
			var aspect: float=tree_proportions.aspect(basis)
			min_aspect=minf(min_aspect,aspect)
			max_aspect=maxf(max_aspect,aspect)
		var placement := Transform3D(basis,Vector3(x,h,z))
		if enhanced_woodland:
			# Coarse spatial cells preserve conservative frustum culling, even when a
			# distant cell shares the same high-detail mesh and material.
			var key := Vector3i(floori((x-surface.x0)/64.0),variant,floori((z-surface.z0)/64.0))
			if not batches.has(key):batches[key] = []
			batches[key].append(placement)
		else:
			var tree := MeshInstance3D.new()
			tree.mesh = reviewed_tree_meshes[variant]
			tree.transform = placement
			add_child(tree)
		accepted.append(point)
	standing_tree_roots=accepted.duplicate()
	if enhanced_woodland:
		var placed := 0
		var max_error := 0.0
		for key: Vector3i in batches:
			var transforms: Array = batches[key]
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.mesh = reviewed_tree_meshes[key.y]
			mm.instance_count = transforms.size()
			var bounds := AABB()
			for index in range(transforms.size()):
				var expected: Transform3D = transforms[index]
				mm.set_instance_transform(index,expected)
				var actual := mm.get_instance_transform(index)
				max_error = maxf(max_error,actual.origin.distance_to(expected.origin))
				max_error = maxf(max_error,actual.basis.x.distance_to(expected.basis.x))
				max_error = maxf(max_error,actual.basis.y.distance_to(expected.basis.y))
				max_error = maxf(max_error,actual.basis.z.distance_to(expected.basis.z))
				var box: AABB = expected*mm.mesh.get_aabb()
				bounds = box if index==0 else bounds.merge(box)
				placed += 1
			# Include the full crown and wind motion in the visibility bounds.
			mm.custom_aabb = bounds.grow(0.25)
			var node := MultiMeshInstance3D.new()
			node.multimesh = mm
			add_child(node)
		if placed!=accepted.size() or max_error>0.001:
			fail("Standing forest batch transform mismatch")
			return
		print("NATIVE_TREE_BATCHES ",JSON.stringify({"instances":placed,"batches":batches.size(),"variants":reviewed_tree_meshes.size(),"cell_m":64,"maximum_transform_error":max_error,"full_mesh":true,"proportion_policy":"bounded-instance-v1","min_relative_aspect":min_aspect,"max_relative_aspect":max_aspect}))
	if natural_groves:
		var receipt: Dictionary=grove.summarize(accepted,Vector2(surface.x0,surface.z0))
		if accepted.size()!=177 or receipt.get("nearest_min_m",0)<2.65 or receipt.get("nearest_p90_m",0)-receipt.get("nearest_p10_m",0)<1.0:
			fail("Incomplete organic grove geometry distribution")
			return
		print("NATIVE_GROVE_DISTRIBUTION ",JSON.stringify(receipt))
	print("SURVEY_TREE_INSTANCES ",accepted.size())
	if allow_candidate_vegetation and accepted.size()<8:
		fail("Insufficient native tree placement witnesses")

# Editorial camera paths in the illustrative woodland clearing. Not historical geography.
const SHOT_NAMES = ["wide-reveal","elevated-drift","ground-dolly","compressed-pan","canopy-overview"]
const SHOT_RANGES = [Vector2(0.10,0.84),Vector2(0.86,0.29),Vector2(0.27,0.52),Vector2(0.76,0.65),Vector2(0.15,0.67)]
const SHOT_OFFSETS = [Vector2(0.0,1.4),Vector2(-1.2,1.1),Vector2(0.8,-0.6),Vector2(-0.8,-0.2),Vector2(1.5,0.0)]
const SHOT_TARGETS_START = [Vector2(0.50,0.25),Vector2(0.43,0.30),Vector2(0.38,0.46),Vector2(0.32,0.34),Vector2(0.56,0.35)]
const SHOT_TARGETS_END = [Vector2(0.65,0.29),Vector2(0.36,0.22),Vector2(0.52,0.46),Vector2(0.65,0.32),Vector2(0.52,0.30)]
const SHOT_LENSES = [48.0,42.0,55.0,34.0,46.0]
const SHOT_HEIGHTS = [8.0,14.0,3.0,6.0,18.0]
var camera_first := Vector3.ZERO
var camera_samples := 0
var minimum_camera_clearance := INF
var last_camera_position := Vector3.ZERO
var accumulated_camera_distance := 0.0

func camera_path(t: float) -> Vector2:
	var index := clampi(view_preset,0,4)
	var route: Vector2 = SHOT_RANGES[index]
	var side: Vector2 = SHOT_OFFSETS[index]
	if preview_pacing:
		var metres := Vector2(0.50*(surface.cols-1),-0.19*(surface.rows-1)).length()
		var full_travel := absf(route.y-route.x)*metres
		var fraction := minf(1.0,maxf(5.0,seconds*1.6)/maxf(full_travel,0.01))
		var midpoint := (route.x+route.y)*0.5
		route=Vector2(lerpf(midpoint,route.x,fraction),lerpf(midpoint,route.y,fraction))
		side=Vector2(lerpf(0.0,side.x,fraction),lerpf(0.0,side.y,fraction))
	var u := lerpf(route.x,route.y,t)
	return Vector2(surface.x0+lerpf(0.25,0.75,u)*(surface.cols-1),surface.z0+lerpf(0.75,0.56,u)*(surface.rows-1)+lerpf(side.x,side.y,t))

func pose_enhanced(t: float) -> void:
	var index := clampi(view_preset,0,4)
	var point := camera_path(t)
	var target_t := t
	if preview_pacing:target_t=0.5+(t-0.5)*0.35
	var target: Vector2 = SHOT_TARGETS_START[index].lerp(SHOT_TARGETS_END[index],target_t)
	var tx: float = surface.x0+target.x*(surface.cols-1)
	var tz: float = surface.z0+target.y*(surface.rows-1)
	var h: float = surface.elevation_at(point.x,point.y)
	var th: float = surface.elevation_at(tx,tz)
	if not is_finite(h) or not is_finite(th):
		fail("Enhanced camera exceeds surveyed coverage")
		return
	# Smooth terrain-following height over a short spatial neighborhood, without
	# lowering the camera below the authored minimum physical clearance.
	var average := h
	var sum_weight := 1.0
	for offset in [-0.025,0.025]:
		var neighbor := camera_path(clampf(t+float(offset),0.0,1.0))
		var sample: float = surface.elevation_at(neighbor.x,neighbor.y)
		if not is_finite(sample):
			fail("Invalid camera lookahead sample")
			return
		average += sample
		sum_weight += 1.0
	var clearance: float = SHOT_HEIGHTS[index]
	if editorial_landscape_look == "regional-depth":
		clearance = 28.0
	camera.fov = SHOT_LENSES[index]
	camera.position = Vector3(point.x,maxf(h,average/sum_weight)+clearance,point.y)
	var aim_height := th+1.0
	if editorial_landscape_look == "regional-depth":
		aim_height = th+18.0
	camera.look_at(Vector3(tx,aim_height,tz))
	var actual := camera.position.y-h
	if actual<clearance-0.001 or not is_finite(actual):
		fail("Enhanced camera clearance violated")
		return
	minimum_camera_clearance = minf(minimum_camera_clearance,actual)
	if camera_samples==0:
		camera_first = camera.position
		print("SURVEY_CAMERA_GROUND_CLEARANCE ",clearance)
	if camera_samples>0:accumulated_camera_distance+=last_camera_position.distance_to(camera.position)
	last_camera_position=camera.position
	camera_samples+=1
	if elapsed>=seconds-0.067:
		print("NATIVE_CAMERA_COMPOSITION ",JSON.stringify({"name":SHOT_NAMES[index],"view":index,"lens_fov_deg":camera.fov,"minimum_clearance_m":minimum_camera_clearance,"travel_m":camera_first.distance_to(camera.position),"path_distance_m":accumulated_camera_distance,"paced":preview_pacing,"duration_s":seconds,"samples":camera_samples,"start":[camera_first.x,camera_first.y,camera_first.z],"end":[camera.position.x,camera.position.y,camera.position.z]}))

func pose(t: float) -> void:
	if study_actor != null:
		camera.fov = 36.0
		var center := study_actor.position+Vector3(0,0.88 if full_body_framing else 1.13,0)
		camera.position = center+Vector3(0.45*sin(t*PI*0.5) if full_body_framing else 0.28*sin(t*PI*0.5),0.35 if full_body_framing else 0.15,4.4 if full_body_framing else 2.8)
		camera.look_at(center)
		var eye_point := study_actor.position+Vector3(0,1.7 if full_body_framing else 1.55,0)
		var foot_point := study_actor.position+Vector3(0,0.02,0)
		var head_uv := camera.unproject_position(eye_point)
		var foot_uv := camera.unproject_position(foot_point)
		var raster := get_viewport().get_visible_rect().size
		var ground: float=surface.elevation_at(camera.position.x,camera.position.z)
		if not is_finite(ground) or camera.position.y-ground<0.3:
			fail("Portrait camera ground clearance violated")
			return
		if full_body_framing:
			if raster.x<=0 or raster.y<=0 or camera.is_position_behind(eye_point) or camera.is_position_behind(foot_point):
				fail("Full-body scale reference outside camera")
				return
			var head := head_uv/raster
			var foot := foot_uv/raster
			var margin := minf(minf(minf(head.x,1.0-head.x),minf(head.y,1.0-head.y)),minf(minf(foot.x,1.0-foot.x),minf(foot.y,1.0-foot.y)))
			full_body_margin=minf(full_body_margin,margin)
			full_body_samples+=1
			if margin<0.05 or absf(head.y-foot.y)<0.45 or absf(head.y-foot.y)>0.8:
				fail("Full-body scale reference clipped or incorrectly sized")
				return
		if elapsed>=seconds-0.067:
			print("NATIVE_PORTRAIT_COMPOSITION ",JSON.stringify({"camera_distance_m":camera.position.distance_to(center),"ground_clearance_m":camera.position.y-ground,"head_uv":[head_uv.x/raster.x,head_uv.y/raster.y],"foot_uv":[foot_uv.x/raster.x,foot_uv.y/raster.y],"physical":camera.attributes is CameraAttributesPhysical,"fov_deg":camera.fov,"framing":"full-body" if full_body_framing else "portrait","coverage_samples":full_body_samples,"minimum_frame_margin":full_body_margin,"projected_height_fraction":absf(head_uv.y-foot_uv.y)/raster.y}))
		return
	if enhanced_woodland:
		pose_enhanced(t)
		return
	if view_preset == 1 or view_preset == 3:
		t = 1.0-t
	var x: float = surface.x0 + lerpf(0.25,0.75,t)*(surface.cols-1)
	var z: float = surface.z0 + lerpf(0.75,0.56,t)*(surface.rows-1)
	var tx: float = surface.x0+0.55*(surface.cols-1)
	var tz: float = surface.z0+0.22*(surface.rows-1)
	var h: float = surface.elevation_at(x,z)
	var th: float = surface.elevation_at(tx,tz)
	if not is_finite(h) or not is_finite(th):
		fail("Camera exceeds surveyed coverage")
		return
	var clearance: float = [8.0,14.0,3.0,6.0,18.0][clampi(view_preset,0,4)]
	if enhanced_woodland:
		camera.fov = [48.0,42.0,55.0,38.0,46.0][clampi(view_preset,0,4)]
	camera.position = Vector3(x,h+clearance,z)
	camera.look_at(Vector3(tx,th+1.0,tz))
	if elapsed == 0.0:
		print("SURVEY_CAMERA_GROUND_CLEARANCE ",camera.position.y-h)

func _process(delta: float) -> void:
	if warmup_remaining>0:
		warmup_remaining -= 1
		if warmup_remaining==0:print("NATIVE_RENDER_WARMUP_COMPLETE")
		return
	elapsed += delta
	var scene_seconds := elapsed
	if editorial_start_frame>=0:
		editorial_local_frame+=1
		scene_seconds=float(editorial_start_frame+editorial_local_frame)/30.0
		if study_actor!=null:
			editorial_last=study_actor.sample_editorial(editorial_start_frame-60+editorial_local_frame)
			if editorial_last.is_empty():
				fail("Invalid editorial performance sample")
				return
	if foliage_material != null:
		foliage_material.set_shader_parameter("wind_seconds",scene_seconds)
	pose(smoothstep(0.0,1.0,clampf(elapsed/seconds,0.0,1.0)))
	if weather_controller!=null:weather_controller.advance(scene_seconds,camera)
	if editorial_start_frame>=0 and editorial_local_frame==60:
		print("NATIVE_EDIT_CLOCK ",JSON.stringify({"start_frame":editorial_start_frame,"end_frame":editorial_start_frame+editorial_local_frame,"first_pose":editorial_first,"last_pose":editorial_last}))
	if population!=null:
		population.advance(elapsed,camera)
		if elapsed>=seconds-.067:population.witness()

func fail(message: String) -> void:
	push_error(message)
	set_process(false)
	get_tree().quit(1)
