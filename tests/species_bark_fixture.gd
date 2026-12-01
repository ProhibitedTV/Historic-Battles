extends Node3D
var frame:=0
func load_map(path: String) -> ImageTexture:
	var im:=Image.load_from_file(path)
	if im==null or im.is_empty():
		push_error("Missing bark map "+path)
		get_tree().quit(1)
		return null
	im.generate_mipmaps()
	return ImageTexture.create_from_image(im)
func _ready() -> void:
	var env:=WorldEnvironment.new()
	env.environment=Environment.new()
	env.environment.background_mode=Environment.BG_COLOR
	env.environment.background_color=Color(.115,.12,.13)
	env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color=Color(.64,.68,.73)
	env.environment.ambient_light_energy=.48
	add_child(env)
	var camera:=Camera3D.new()
	add_child(camera)
	camera.position=Vector3(0,1.2,4.9)
	camera.look_at(Vector3(0,1.2,0))
	camera.fov=40
	camera.current=true
	var sun:=DirectionalLight3D.new()
	add_child(sun)
	sun.rotation_degrees=Vector3(-28,-44,0)
	sun.light_energy=1.15
	for i in range(2):
		var name_id: String=["oak","beech"][i]
		var cylinder:=CylinderMesh.new()
		cylinder.top_radius=.48
		cylinder.bottom_radius=.53
		cylinder.height=2.4
		cylinder.radial_segments=96
		cylinder.rings=12
		var material:=StandardMaterial3D.new()
		material.albedo_texture=load_map("res://maps/"+name_id+"/basecolor.png")
		material.normal_texture=load_map("res://maps/"+name_id+"/normal.png")
		material.roughness_texture=load_map("res://maps/"+name_id+"/roughness.png")
		material.normal_enabled=true
		material.normal_scale=1.0
		material.roughness=1.0
		material.roughness_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_RED
		material.uv1_scale=Vector3(3.0,2.4,1)
		material.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		cylinder.material=material
		var node:=MeshInstance3D.new()
		node.mesh=cylinder
		node.position=Vector3(-.69+1.38*i,1.2,0)
		add_child(node)
		print("NATIVE_SPECIES_BARK ",JSON.stringify({"species":name_id,"normal_enabled":material.normal_enabled,"maps":3,"tile_metres":1.0,"texture_size":[material.albedo_texture.get_width(),material.albedo_texture.get_height()]}))
func _process(_delta: float) -> void:
	frame+=1
	if frame==32:
		var im:=get_viewport().get_texture().get_image()
		if im==null or im.is_empty() or im.save_png("res://bark-comparison.png")!=OK:
			push_error("Missing native bark render")
			get_tree().quit(1)
			return
		get_tree().quit()
