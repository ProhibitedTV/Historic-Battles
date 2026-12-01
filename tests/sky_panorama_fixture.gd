extends Node3D
var frame:=0
var world:WorldEnvironment
var assets:=["overcast_soil_puresky","kloofendal_overcast_puresky"]
func install(index:int)->void:
	var image:=Image.load_from_file("res://"+assets[index]+"/sky.hdr")
	if image==null or image.is_empty() or image.get_width()!=4096 or image.get_height()!=2048:
		push_error("Invalid native HDR panorama")
		get_tree().quit(1)
		return
	var mat:=PanoramaSkyMaterial.new()
	mat.panorama=ImageTexture.create_from_image(image)
	mat.energy_multiplier=1.0
	var sky:=Sky.new()
	sky.sky_material=mat
	sky.process_mode=Sky.PROCESS_MODE_QUALITY
	sky.radiance_size=Sky.RADIANCE_SIZE_256
	world.environment.sky=sky
	print("NATIVE_SKY_PANORAMA ",JSON.stringify({"asset":assets[index],"width":image.get_width(),"height":image.get_height(),"format":image.get_format(),"sky_ambient":world.environment.ambient_light_source==Environment.AMBIENT_SOURCE_SKY,"sky_reflection":world.environment.reflected_light_source==Environment.REFLECTION_SOURCE_SKY,"direct_lights":0}))
func _ready()->void:
	world=WorldEnvironment.new()
	world.environment=Environment.new()
	world.environment.background_mode=Environment.BG_SKY
	world.environment.ambient_light_source=Environment.AMBIENT_SOURCE_SKY
	world.environment.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
	add_child(world)
	var camera:=Camera3D.new()
	add_child(camera)
	camera.position=Vector3(0,1.5,5)
	camera.look_at(Vector3(0,1.7,0))
	camera.fov=52
	camera.current=true
	for i in range(3):
		var node:=MeshInstance3D.new()
		var sphere:=SphereMesh.new()
		sphere.radius=.65
		sphere.height=1.3
		node.mesh=sphere
		var material:=StandardMaterial3D.new()
		material.albedo_color=Color(.65,.65,.65)
		material.roughness=[.05,.35,.9][i]
		material.metallic=1.0 if i==0 else 0.0
		node.material_override=material
		node.position=Vector3((i-1)*1.5,1.2,0)
		add_child(node)
	install(0)
func capture(name:String)->void:
	var im:=get_viewport().get_texture().get_image()
	if im==null or im.is_empty() or im.save_png("res://"+name+".png")!=OK:
		push_error("Sky capture failed")
		get_tree().quit(1)
func _process(_delta:float)->void:
	frame+=1
	if frame==64:
		capture(assets[0])
		install(1)
	if frame==128:
		capture(assets[1])
		get_tree().quit()
