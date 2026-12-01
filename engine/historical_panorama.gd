extends RefCounted
## Isolated matched native sky experiment. No production use.
static func install(env: Environment, path: String, energy: float) -> Dictionary:
	if env==null or env.sky==null:return {}
	var mode := "procedural"
	var digest := ""
	var dimensions := []
	var applied_energy := energy
	if not path.is_empty():
		var image := Image.load_from_file(path)
		if image==null or image.is_empty() or image.get_width()!=4096 or image.get_height()!=2048:return {}
		digest=FileAccess.get_sha256(path)
		if digest!="717958e9dfd092fcead82ff4691f3d615088803dd1888bb638ba948669021140":return {}
		dimensions=[image.get_width(),image.get_height()]
		var material := PanoramaSkyMaterial.new()
		material.panorama=ImageTexture.create_from_image(image)
		material.energy_multiplier=energy*.28
		applied_energy=material.energy_multiplier
		var sky := Sky.new()
		sky.sky_material=material
		sky.process_mode=Sky.PROCESS_MODE_QUALITY
		sky.radiance_size=Sky.RADIANCE_SIZE_256
		env.sky=sky
		mode="panorama"
	env.sky_rotation=Vector3.ZERO
	return {"mode":mode,"sha256":digest,"dimensions":dimensions,"energy":applied_energy,"sky_rotation":[env.sky_rotation.x,env.sky_rotation.y,env.sky_rotation.z],"ambient":env.ambient_light_source==Environment.AMBIENT_SOURCE_SKY,"reflections":env.reflected_light_source==Environment.REFLECTION_SOURCE_SKY,"tonemap_exposure":env.tonemap_exposure,"fog_density":env.volumetric_fog_density,"radiance_size":env.sky.radiance_size}
