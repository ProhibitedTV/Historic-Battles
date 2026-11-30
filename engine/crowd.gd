extends MultiMeshInstance3D
## Distant background extras only; close subjects use rigged actors.
## Artist-authored non-combat placements; no inferred historical positions.
@export var body_mesh: Mesh
@export var placements: PackedVector3Array
@export var seed_value := 308
@export var ambient_sway := 0.015
var phases := PackedFloat32Array()
var elapsed := 0.0

func _ready() -> void:
	if body_mesh == null or placements.is_empty():
		push_error("Crowd requires reviewed mesh and authored placements")
		return
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = body_mesh
	mm.instance_count = placements.size()
	multimesh = mm
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	for p in placements:
		phases.append(rng.randf_range(0.0, TAU))
	update_instances()

func update_instances() -> void:
	for i in range(placements.size()):
		var yaw := sin(elapsed + phases[i]) * ambient_sway
		multimesh.set_instance_transform(i, Transform3D(Basis(Vector3.UP, yaw), placements[i]))

func _process(delta: float) -> void:
	if multimesh == null:
		return
	elapsed += delta
	update_instances()
