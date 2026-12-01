extends Node3D
class FlatSurface extends Node3D:
	var x0 := -32.0
	var z0 := -32.0
	var cols := 65
	var rows := 65
	func elevation_at(_x: float,_z: float) -> float:return 0.0
var frames := 0
func _ready() -> void:
	var surface := FlatSurface.new()
	add_child(surface)
	var world := WorldEnvironment.new()
	world.environment=Environment.new()
	world.environment.background_mode=Environment.BG_COLOR
	world.environment.background_color=Color(0.3,0.35,0.4)
	world.environment.volumetric_fog_enabled=true
	add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees=Vector3(-42,-35,0)
	sun.shadow_enabled=true
	add_child(sun)
	var cam := Camera3D.new()
	cam.position=Vector3(0,1.4,3.0)
	add_child(cam)
	cam.look_at(Vector3(0,0.9,0))
	cam.current=true
	var actor := Node3D.new()
	add_child(actor)
	var mesh := MeshInstance3D.new()
	var body := CapsuleMesh.new()
	body.height=1.7
	body.radius=.24
	mesh.mesh=body
	mesh.position.y=.85
	actor.add_child(mesh)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size=Vector2(64,64)
	ground.mesh=plane
	add_child(ground)
	var leaves := ShaderMaterial.new()
	leaves.shader=preload("res://foliage_wind.gdshader")
	var rig = preload("res://cinematic_lighting47.gd").new()
	add_child(rig)
	var result: Dictionary=rig.configure(surface,world,cam,actor,sun,leaves)
	if result.is_empty() or result.get("area_light")!=true or result.get("fog_volumes")!=3 or result.get("sdfgi")!=true or not cam.attributes is CameraAttributesPhysical:
		push_error("Cinematic lighting fixture incomplete")
		get_tree().quit(1)
		return
	print("NATIVE_CINEMATIC47_FIXTURE ",JSON.stringify(result))
func _process(_delta: float) -> void:
	frames+=1
	if frames==8:
		var image := get_viewport().get_texture().get_image()
		if image==null or image.is_empty():
			push_error("No native rendered image")
			get_tree().quit(1)
			return
		var lo:=1.0
		var hi:=0.0
		for y in range(0,image.get_height(),4):
			for x in range(0,image.get_width(),4):
				var l:=image.get_pixel(x,y).get_luminance()
				lo=minf(lo,l)
				hi=maxf(hi,l)
		if hi-lo<.025:
			push_error("No visible fixture contrast")
			get_tree().quit(1)
			return
		image.save_png("user://cinematic47.png")
		print("NATIVE_CINEMATIC47_PIXELS ",JSON.stringify({"resolution":[image.get_width(),image.get_height()],"luma_span":hi-lo}))
		get_tree().quit()
