extends Node
## Separate historical interpretation, never a claim of measured ancient weather.
func configure(p: Dictionary, world: WorldEnvironment, sun: DirectionalLight3D, ground: Material, leaves: ShaderMaterial) -> Dictionary:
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
	env.reflected_light_source=Environment.REFLECTED_SOURCE_SKY
	env.ambient_light_energy=1.0
	env.volumetric_fog_density=float(p.fog_density)
	env.volumetric_fog_anisotropy=0.12
	env.volumetric_fog_albedo=Color(0.76,0.79,0.81)
	env.volumetric_fog_ambient_inject=0.55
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
	return {"sky_shader":material.shader.resource_path,"cloud_cover":material.get_shader_parameter("cloud_cover"),"sky_energy":material.get_shader_parameter("sky_energy"),"sun_energy":sun.light_energy,"sun_angular_distance":sun.light_angular_distance,"fog_density":env.volumetric_fog_density,"wetness":ground_shader.get_shader_parameter("historical_wetness"),"leaf_wetness":leaves.get_shader_parameter("historical_wetness"),"wind_strength":leaves.get_shader_parameter("wind_strength"),"seasonal_transition":leaves.get_shader_parameter("seasonal_transition"),"solar_elevation":float(p.solar_elevation),"solar_azimuth":float(p.solar_azimuth),"sun_vector":[sun.global_transform.basis.z.x,sun.global_transform.basis.z.y,sun.global_transform.basis.z.z],"sky_ambient":env.ambient_light_source==Environment.AMBIENT_SOURCE_SKY,"visible_rain":false}
