extends Node3D
var rain: MultiMeshInstance3D
var rain_material: ShaderMaterial
var accumulation: Node3D
var gust_leaves: ShaderMaterial
## Separate historical interpretation, never a claim of measured ancient weather.
func configure(p: Dictionary, world: WorldEnvironment, sun: DirectionalLight3D, ground: Material, leaves: ShaderMaterial, surface: Node = null, camera: Camera3D = null) -> Dictionary:
	if world.environment==null or not ground is ShaderMaterial or leaves==null:return {}
	var env := world.environment
	var ground_shader := ground as ShaderMaterial
	var sky := Sky.new()
	var material := ShaderMaterial.new()
	material.shader=preload("res://historical_overcast.gdshader")
	material.set_shader_parameter("cloud_cover",float(p.cloud_cover))
	material.set_shader_parameter("sky_energy",float(p.sky_energy))
	sky.sky_material=material
	sky.process_mode=Sky.PROCESS_MODE_QUALITY
	env.sky=sky
	env.ambient_light_source=Environment.AMBIENT_SOURCE_SKY
	env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
	env.ambient_light_energy=1.0
	# Camera exposure calibration, not a change to the sourced weather profile.
	# Native storm artifact 15550679835 fails 3 decoded frames at 8.37–8.63
	# contrast. A bounded +0.38 stop correction retains the dimmer storm sky,
	# extinction, wet surfaces and restrained rain; verify actual footage.
	env.tonemap_exposure=1.30 if float(p.wetness)>.7 else 1.0
	env.volumetric_fog_density=float(p.fog_density)
	env.volumetric_fog_anisotropy=0.12
	env.volumetric_fog_albedo=Color(0.76,0.79,0.81)
	# Keep the commissioned extinction density. Reduce uniform
	# storm in-scattering so nearby wet surfaces retain separation from distance.
	env.volumetric_fog_ambient_inject=0.28 if float(p.wetness)>.7 else 0.55
	# Survey axes: +X east, +Z south; point the light away from the sun.
	var elevation := deg_to_rad(float(p.solar_elevation))
	var azimuth := deg_to_rad(float(p.solar_azimuth))
	var toward_sun := Vector3(sin(azimuth)*cos(elevation),sin(elevation),-cos(azimuth)*cos(elevation))
	sun.look_at(sun.global_position-toward_sun,Vector3.UP)
	sun.light_energy=float(p.sun_energy)
	sun.light_angular_distance=float(p.sun_angular_distance)
	ground_shader.set_shader_parameter("historical_wetness",float(p.wetness))
	leaves.set_shader_parameter("historical_wetness",float(p.wetness))
	leaves.set_shader_parameter("seasonal_transition",float(p.seasonal_transition))
	leaves.set_shader_parameter("wind_strength",float(p.wind_strength))
	gust_leaves=leaves
	leaves.set_shader_parameter("historical_gust_enabled",float(p.wetness)>.7)
	var puddles: Dictionary={"count":0,"rim_samples":0,"minimum_rim_clearance_m":0.0}
	if float(p.wetness)>.7:
		if surface==null or camera==null:return {}
		rain_material=ShaderMaterial.new()
		rain_material.shader=preload("res://historical_rain.gdshader")
		rain_material.set_shader_parameter("rain_sky_energy",float(p.sky_energy))
		var quad := QuadMesh.new()
		quad.size=Vector2(.009,.29)
		quad.material=rain_material
		var mm := MultiMesh.new()
		mm.transform_format=MultiMesh.TRANSFORM_3D
		mm.mesh=quad
		mm.instance_count=3200
		var rng := RandomNumberGenerator.new()
		rng.seed=9217
		for i in range(mm.instance_count):
			mm.set_instance_transform(i,Transform3D(Basis.IDENTITY,Vector3(rng.randf_range(-12.0,12.0),rng.randf_range(-6.0,6.0),rng.randf_range(-16.0,16.0))))
		mm.custom_aabb=AABB(Vector3(-512,-256,-512),Vector3(1024,512,1024))
		rain=MultiMeshInstance3D.new()
		rain.multimesh=mm
		rain.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(rain)
		advance(0.0,camera)
		accumulation = preload("res://survey_puddles.gd").new()
		add_child(accumulation)
		puddles=accumulation.populate(surface)
	return {"rain_instances":rain.multimesh.instance_count if rain!=null else 0,"puddles":puddles,"sky_shader":material.shader.resource_path,"cloud_cover":material.get_shader_parameter("cloud_cover"),"sky_energy":material.get_shader_parameter("sky_energy"),"sun_energy":sun.light_energy,"sun_angular_distance":sun.light_angular_distance,"fog_density":env.volumetric_fog_density,"wetness":ground_shader.get_shader_parameter("historical_wetness"),"leaf_wetness":leaves.get_shader_parameter("historical_wetness"),"wind_strength":leaves.get_shader_parameter("wind_strength"),"seasonal_transition":leaves.get_shader_parameter("seasonal_transition"),"solar_elevation":float(p.solar_elevation),"solar_azimuth":float(p.solar_azimuth),"sun_vector":[sun.global_transform.basis.z.x,sun.global_transform.basis.z.y,sun.global_transform.basis.z.z],"sky_ambient":env.ambient_light_source==Environment.AMBIENT_SOURCE_SKY,"visible_rain":rain!=null,"fog_ambient_inject":env.volumetric_fog_ambient_inject,"tonemap_exposure":env.tonemap_exposure,"shared_gust":leaves.get_shader_parameter("historical_gust_enabled"),"rain_sky_energy":rain_material.get_shader_parameter("rain_sky_energy") if rain_material!=null else 0.0}

func advance(seconds: float, camera: Camera3D) -> void:
	if gust_leaves!=null:gust_leaves.set_shader_parameter("wind_seconds",seconds)
	if rain_material==null:return
	rain_material.set_shader_parameter("rain_seconds",seconds)
	rain_material.set_shader_parameter("rain_center",camera.global_position)
	if accumulation!=null:accumulation.advance(seconds)
