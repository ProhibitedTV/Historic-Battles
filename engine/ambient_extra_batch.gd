extends MultiMeshInstance3D
## Generic background film extras. No per-frame CPU transform writes.
## A reviewed compatible shader must consume INSTANCE_CUSTOM for ambient animation.
@export var body_mesh: Mesh
@export var ambient_material: ShaderMaterial
@export var authored_transforms: Array[Transform3D] = []
@export var seed_value := 308
@export var animation_margin_m := 0.15
var elapsed := 0.0

func _ready() -> void:
	if body_mesh == null or ambient_material == null or ambient_material.shader == null or authored_transforms.is_empty():
		push_error("Ambient batch requires a mesh, animation material and authored transforms")
		get_tree().quit(1)
		return
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = body_mesh
	mm.instance_count = authored_transforms.size()
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var bounds := AABB()
	var max_error := 0.0
	for i in range(authored_transforms.size()):
		var placement := authored_transforms[i]
		mm.set_instance_transform(i,placement)
		# Phase, playback rate and amplitude are assigned once, not per frame.
		mm.set_instance_custom_data(i,Color(rng.randf(),rng.randf_range(0.85,1.15),rng.randf_range(0.65,1.0),1.0))
		var actual := mm.get_instance_transform(i)
		max_error = maxf(max_error,actual.origin.distance_to(placement.origin))
		max_error = maxf(max_error,actual.basis.x.distance_to(placement.basis.x))
		max_error = maxf(max_error,actual.basis.y.distance_to(placement.basis.y))
		max_error = maxf(max_error,actual.basis.z.distance_to(placement.basis.z))
		var box: AABB = placement*body_mesh.get_aabb()
		bounds = box if i==0 else bounds.merge(box)
	if max_error>0.001:
		push_error("Ambient batch transform readback failed")
		get_tree().quit(1)
		return
	mm.custom_aabb = bounds.grow(animation_margin_m)
	material_override = ambient_material
	multimesh = mm
	print("NATIVE_AMBIENT_BATCH ",JSON.stringify({"instances":mm.instance_count,"max_transform_error":max_error,"custom_data":mm.use_custom_data,"cpu_per_frame_transform_updates":0}))

func _process(delta: float) -> void:
	if multimesh == null:return
	elapsed += delta
	ambient_material.set_shader_parameter("film_seconds",elapsed)
