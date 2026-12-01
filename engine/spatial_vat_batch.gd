extends Node3D
## Generic spatial partition for static, authored animated decorative instances.
## No placement generation. All cells share one mesh, shader and animation clock.
@export var body_mesh: Mesh
@export var ambient_material: ShaderMaterial
@export var authored_transforms: Array[Transform3D] = []
@export var seed_value := 308
@export var cell_m := 16.0
@export var animation_margin_m := 0.15
var elapsed := 0.0
var ready_ok := false

func _ready() -> void:
	if body_mesh == null or ambient_material == null or ambient_material.shader == null or authored_transforms.is_empty() or cell_m<=0 or animation_margin_m<0:
		push_error("Invalid spatial VAT inputs")
		get_tree().quit(1)
		return
	var groups := {}
	var custom := PackedColorArray()
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	for i in range(authored_transforms.size()):
		var placement: Transform3D = authored_transforms[i]
		var cell := Vector3i(floori(placement.origin.x/cell_m),floori(placement.origin.y/cell_m),floori(placement.origin.z/cell_m))
		if not groups.has(cell):groups[cell]=[]
		groups[cell].append(i)
		custom.append(Color(rng.randf(),rng.randf_range(0.85,1.15),rng.randf_range(0.65,1.0),1.0))
	var total := 0
	var error := 0.0
	var custom_error := 0.0
	var seen := {}
	var local_bounds := body_mesh.get_aabb().grow(animation_margin_m)
	for cell: Vector3i in groups:
		var members: Array = groups[cell]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = body_mesh
		mm.instance_count = members.size()
		var bounds := AABB()
		for j in range(members.size()):
			var i: int = members[j]
			if seen.has(i):
				push_error("Duplicate instance assignment")
				get_tree().quit(1)
				return
			seen[i]=true
			var placement: Transform3D = authored_transforms[i]
			mm.set_instance_transform(j,placement)
			mm.set_instance_custom_data(j,custom[i])
			var actual := mm.get_instance_transform(j)
			error=maxf(error,actual.origin.distance_to(placement.origin))
			error=maxf(error,actual.basis.x.distance_to(placement.basis.x))
			error=maxf(error,actual.basis.y.distance_to(placement.basis.y))
			error=maxf(error,actual.basis.z.distance_to(placement.basis.z))
			var actual_custom := mm.get_instance_custom_data(j)
			custom_error=maxf(custom_error,absf(actual_custom.r-custom[i].r))
			custom_error=maxf(custom_error,absf(actual_custom.g-custom[i].g))
			custom_error=maxf(custom_error,absf(actual_custom.b-custom[i].b))
			var box: AABB = placement*local_bounds
			bounds=box if j==0 else bounds.merge(box)
			total+=1
		mm.custom_aabb=bounds
		var node := MultiMeshInstance3D.new()
		node.multimesh=mm
		node.material_override=ambient_material
		add_child(node)
	if total!=authored_transforms.size() or seen.size()!=total or error>.001 or custom_error>.001:
		push_error("Spatial VAT partition readback failed")
		get_tree().quit(1)
		return
	ready_ok=true
	print("NATIVE_SPATIAL_VAT ",JSON.stringify({"instances":total,"cells":groups.size(),"cell_m":cell_m,"max_transform_error":error,"max_custom_error":custom_error,"custom_data":true,"cpu_per_frame_transform_updates":0,"shared_material_clock":true}))

func _process(delta: float) -> void:
	if not ready_ok:return
	elapsed+=delta
	ambient_material.set_shader_parameter("film_seconds",elapsed)
