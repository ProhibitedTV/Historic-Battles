extends Node3D
## Isolated 4.7 cinematic comparison; never silently modify the base lighting.
func configure(surface: Node, world: WorldEnvironment, cam: Camera3D, actor: Node3D, sun: DirectionalLight3D, leaves: ShaderMaterial) -> Dictionary:
	if not ClassDB.class_exists("AreaLight3D") or not ProjectSettings.get_setting("rendering/lights_and_shadows/use_physical_light_units",false):return {}
	var env := world.environment
	if env==null or not env.volumetric_fog_enabled:return {}
	env.sdfgi_enabled=true
	env.sdfgi_cascades=4
	env.sdfgi_min_cell_size=0.25
	env.sdfgi_use_occlusion=true
	env.sdfgi_read_sky_light=true
	env.volumetric_fog_gi_inject=0.8
	# Physical sky and direct sunlight are calibrated together in lux.
	sun.light_intensity_lux=45000.0
	var center := Vector3(surface.x0+float(surface.cols-1)*0.50,0,surface.z0+float(surface.rows-1)*0.65)
	center.y=surface.elevation_at(center.x,center.z)
	if not is_finite(center.y):return {}
	if actor!=null:center=actor.position
	var probe := ReflectionProbe.new()
	probe.size=Vector3(22,14,22)
	probe.position=center+Vector3(0,3,0)
	probe.update_mode=ReflectionProbe.UPDATE_ONCE
	probe.ambient_mode=ReflectionProbe.AMBIENT_DISABLED
	probe.enable_shadows=true
	add_child(probe)
	var fog_count := 0
	for offset in [Vector2(-9,7),Vector2(9,-7),Vector2(-16,-12)]:
		var p := center+Vector3(offset.x,0,offset.y)
		var ground: float=surface.elevation_at(p.x,p.z)
		if not is_finite(ground):continue
		var fog := FogVolume.new()
		fog.shape=RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID
		fog.size=Vector3(12,3.5,9)
		fog.position=Vector3(p.x,ground+1.1,p.z)
		var mat := FogMaterial.new()
		mat.density=0.018
		mat.albedo=Color(0.83,0.87,0.84)
		fog.material=mat
		add_child(fog)
		fog_count+=1
	var fill = null
	if actor!=null:
		# Broad low-energy bounced-light approximation, not a second sun.
		fill=ClassDB.instantiate("AreaLight3D")
		fill.area_size=Vector2(3.0,2.0)
		fill.area_range=9.0
		fill.light_energy=1.0
		fill.light_intensity_lumens=1800.0
		fill.light_color=Color(0.89,0.94,1.0)
		fill.shadow_enabled=true
		add_child(fill)
		fill.position=center+Vector3(-2,2.8,2.0)
		fill.look_at(center+Vector3.UP*1.2)
	var lens := CameraAttributesPhysical.new()
	lens.auto_exposure_enabled=false
	lens.exposure_sensitivity=100.0
	lens.exposure_shutter_speed=180.0
	lens.exposure_aperture=8.0 if actor!=null else 11.0
	lens.frustum_focal_length=50.0 if actor!=null else 28.0
	lens.frustum_focus_distance=3.0 if actor!=null else 24.0
	lens.frustum_near=0.05
	lens.frustum_far=300.0
	cam.attributes=lens
	if leaves!=null:leaves.set_shader_parameter("transmission_strength",0.48)
	return {"exposure_policy":"calibrated-portrait-v2","engine":Engine.get_version_info()["string"],"sdfgi":env.sdfgi_enabled,"cascades":env.sdfgi_cascades,"cell_m":env.sdfgi_min_cell_size,"occlusion":env.sdfgi_use_occlusion,"fog_gi":env.volumetric_fog_gi_inject,"fog_volumes":fog_count,"probe_size":[probe.size.x,probe.size.y,probe.size.z],"probe_update_once":probe.update_mode==ReflectionProbe.UPDATE_ONCE,"sun_lux":sun.light_intensity_lux,"area_light":fill!=null,"area_size":[3,2] if fill!=null else [],"area_lumens":fill.light_intensity_lumens if fill!=null else 0,"physical_exposure":cam.attributes==lens,"aperture":lens.exposure_aperture,"iso":lens.exposure_sensitivity,"shutter_denominator":lens.exposure_shutter_speed,"focal_mm":lens.frustum_focal_length,"focus_m":lens.frustum_focus_distance,"transmission":leaves.get_shader_parameter("transmission_strength") if leaves!=null else 0.0}
