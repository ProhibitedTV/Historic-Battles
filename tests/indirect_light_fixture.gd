extends Node3D
## Controlled emissive bounce study, not a historical lighting prescription.
var world: WorldEnvironment
var camera: Camera3D
var frame := 0
var receiver: MeshInstance3D
func panel(pos: Vector3, dimensions: Vector3, color: Color, emission := 0.0) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size=dimensions
	node.mesh=box
	var material := StandardMaterial3D.new()
	material.albedo_color=color
	material.roughness=1.0
	if emission>0.0:
		material.emission_enabled=true
		material.emission=Color(1.0,.65,.35)
		material.emission_energy_multiplier=emission
	node.material_override=material
	node.gi_mode=GeometryInstance3D.GI_MODE_STATIC
	node.position=pos
	add_child(node)
	return node
func _ready() -> void:
	world=WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color.BLACK
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color.BLACK
	env.ambient_light_energy=0.0
	env.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
	env.sdfgi_enabled=false
	env.sdfgi_read_sky_light=false
	env.sdfgi_use_occlusion=true
	env.sdfgi_cascades=4
	env.sdfgi_min_cell_size=.125
	world.environment=env
	add_child(world)
	camera=Camera3D.new()
	add_child(camera)
	camera.position=Vector3(0,1.2,4.2)
	camera.look_at(Vector3(0,1.2,0))
	camera.fov=45
	camera.current=true
	receiver=panel(Vector3(0,1.2,0),Vector3(1.5,1.5,.22),Color(.7,.7,.7))
	panel(Vector3(0,-.12,0),Vector3(8,.24,8),Color(.45,.45,.45))
	# Source lies to the side of the receiver; no light nodes and no sky.
	panel(Vector3(-1.55,1.2,1.15),Vector3(.24,2.0,1.8),Color(.4,.3,.2),6.0)
	print("INDIRECT_FIXTURE_GEOMETRY ",JSON.stringify({"direct_lights":0,"ambient_energy":env.ambient_light_energy,"sky_read":env.sdfgi_read_sky_light,"receiver_center":[0,1.2,0],"source_emission":6.0}))
func _process(_delta: float) -> void:
	frame+=1
	if frame==32:
		if not capture("gi-off.png"):return
		world.environment.sdfgi_enabled=true
	if frame==160:
		if not capture("gi-on.png"):return
		get_tree().quit()
func capture(name: String) -> bool:
	var image := get_viewport().get_texture().get_image()
	if image==null or image.is_empty() or image.save_png("res://"+name)!=OK:
		push_error("Indirect fixture capture failed")
		get_tree().quit(1)
		return false
	return true
