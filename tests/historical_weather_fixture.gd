extends Node3D
class TestSurface extends Node3D:
	var x0 := -8.0
	var z0 := -8.0
	var cols := 17
	var rows := 17
	func elevation_at(x: float,z: float) -> float:
		return -.13*exp(-(x*x+z*z)/.12)
var frame := 0
var weather: Node3D
var world: WorldEnvironment
var sun: DirectionalLight3D
var camera: Camera3D
var surface: Node3D
var ground: ShaderMaterial
var leaves: ShaderMaterial
var profiles: Dictionary
func _ready() -> void:
	profiles=JSON.parse_string(FileAccess.get_file_as_string("res://atmosphere.json"))["profiles"]
	surface=TestSurface.new()
	add_child(surface)
	world=WorldEnvironment.new()
	world.environment=Environment.new()
	world.environment.background_mode=Environment.BG_SKY
	world.environment.volumetric_fog_enabled=true
	add_child(world)
	sun=DirectionalLight3D.new()
	sun.shadow_enabled=true
	add_child(sun)
	camera=Camera3D.new()
	add_child(camera)
	camera.position=Vector3(0,1.6,4.0)
	camera.look_at(Vector3(0,.7,0))
	camera.current=true
	ground=ShaderMaterial.new()
	ground.shader=preload("res://survey_ground.gdshader")
	leaves=ShaderMaterial.new()
	leaves.shader=preload("res://foliage_wind.gdshader")
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for iz in range(-32,32):
		for ix in range(-32,32):
			var x := float(ix)*.25
			var z := float(iz)*.25
			for p in [Vector2(x,z),Vector2(x+.25,z),Vector2(x,z+.25),Vector2(x+.25,z),Vector2(x+.25,z+.25),Vector2(x,z+.25)]:
				st.set_normal(Vector3.UP)
				st.add_vertex(Vector3(p.x,surface.elevation_at(p.x,p.y),p.y))
	var terrain := MeshInstance3D.new()
	terrain.mesh=st.commit()
	var mat := StandardMaterial3D.new()
	mat.albedo_color=Color(.25,.20,.13)
	mat.cull_mode=BaseMaterial3D.CULL_DISABLED
	terrain.material_override=mat
	add_child(terrain)
	weather=preload("res://historical_weather.gd").new()
	add_child(weather)
	var receipt: Dictionary=weather.configure(profiles.overcast,world,sun,ground,leaves,surface,camera)
	if receipt.is_empty() or receipt.rain_instances!=0 or abs(float(receipt.fog_ambient_inject)-.55)>.001 or abs(float(receipt.tonemap_exposure)-1.0)>.001:
		fail("Overcast fixture failed")
		return
	print("NATIVE_WEATHER_FIXTURE_OVERCAST ",JSON.stringify(receipt))
func _process(delta: float) -> void:
	frame+=1
	if frame==24:
		if not capture("overcast.png"):return
		var receipt: Dictionary=weather.configure(profiles.storm,world,sun,ground,leaves,surface,camera)
		if receipt.is_empty() or receipt.rain_instances!=3200 or receipt.puddles.count<1 or receipt.shared_gust!=true or abs(float(receipt.fog_ambient_inject)-.28)>.001 or abs(float(receipt.tonemap_exposure)-1.30)>.001 or abs(float(receipt.rain_sky_energy)-float(profiles.storm.sky_energy))>.001:
			fail("Storm fixture failed")
			return
		print("NATIVE_WEATHER_FIXTURE_STORM ",JSON.stringify(receipt))
	if frame>24:
		weather.advance(float(frame-24)/30.0,camera)
		if abs(float(leaves.get_shader_parameter("wind_seconds"))-float(weather.rain_material.get_shader_parameter("rain_seconds")))>.00001:
			fail("Rain and foliage clocks diverged")
			return
	if frame==56:
		if not capture("storm.png"):return
	if frame==64:
		if not capture("storm-later.png"):return
		get_tree().quit()
func capture(name: String) -> bool:
	var im := get_viewport().get_texture().get_image()
	if im==null or im.is_empty() or im.save_png("res://"+name)!=OK:
		fail("Weather fixture capture failed")
		return false
	return true
func fail(message: String) -> void:
	push_error(message)
	set_process(false)
	get_tree().quit(1)
