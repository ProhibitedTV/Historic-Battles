extends RefCounted
## Independent clear-sky photographic lighting comparison, not historical weather.
static func configure(env: Environment,sun: DirectionalLight3D) -> Dictionary:
	if env==null or sun==null or not env.ssao_enabled or not env.ssil_enabled or not sun.shadow_enabled:return {}
	if absf(env.ambient_light_energy-1.15)>0.001 or absf(sun.light_angular_distance-3.5)>0.001:return {}
	var before := {"ambient":env.ambient_light_energy,"angular_distance_deg":sun.light_angular_distance,"ssao_intensity":env.ssao_intensity,"ssil_radius":env.ssil_radius}
	# Retain direct energy, exposure, sky and fog. Less ambient wash;
	# a smaller light disc produces better-separated leaf shadows.
	env.ambient_light_energy=0.86
	sun.light_angular_distance=1.15
	env.ssao_intensity=1.35
	env.ssil_radius=2.4
	return {"policy":"canopy-light-v1","before":before,"ambient":env.ambient_light_energy,"angular_distance_deg":sun.light_angular_distance,"ssao_intensity":env.ssao_intensity,"ssil_radius":env.ssil_radius,"sun_energy":sun.light_energy,"exposure":env.tonemap_exposure,"fog_density":env.volumetric_fog_density,"sky_unchanged":true,"visual_approved":false}
