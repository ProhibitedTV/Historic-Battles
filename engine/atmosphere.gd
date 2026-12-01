extends WorldEnvironment
## Restrained documentary lighting, artist-tunable; weather is illustrative.
@export var cinematic_quality := false
@export var fog_density := 0.015
@export var fog_length := 80.0
@export var sky_color := Color(0.47, 0.55, 0.62)

func _ready() -> void:
	var env := Environment.new()
	var sky := Sky.new()
	var material := ProceduralSkyMaterial.new()
	material.sky_top_color = sky_color
	material.sky_horizon_color = Color(0.69, 0.71, 0.71)
	material.ground_bottom_color = Color(0.18, 0.17, 0.15)
	sky.sky_material = material
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.volumetric_fog_enabled = true
	env.volumetric_fog_density = fog_density
	env.volumetric_fog_length = fog_length
	env.ssao_enabled = true
	env.ssil_enabled = true
	if cinematic_quality:
		env.ssao_radius = 1.2
		env.ssao_intensity = 1.6
		env.ssil_radius = 3.0
		env.volumetric_fog_anisotropy = 0.3
		env.tonemap_exposure = 1.0
	environment = env
