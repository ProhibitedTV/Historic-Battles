extends Camera3D
## Keyframed camera interpolation normalized to the parent shot duration.
@export var start_position := Vector3(0, 2, 8)
@export var end_position := Vector3(2, 2.3, 5)
@export var start_target := Vector3(0, 1.5, 0)
@export var end_target := Vector3(0, 1.5, 0)
@export var start_fov := 48.0
@export var end_fov := 42.0
var elapsed := 0.0
var shot_duration := 1.0

func _ready() -> void:
	var ancestor := get_parent()
	while ancestor != null:
		if ancestor.has_meta("shot_seconds"):
			shot_duration = maxf(float(ancestor.get_meta("shot_seconds")), 0.001)
			break
		ancestor = ancestor.get_parent()
	current = true
	apply_pose(0.0)

func apply_pose(t: float) -> void:
	var eased := smoothstep(0.0, 1.0, t)
	position = start_position.lerp(end_position, eased)
	var target := start_target.lerp(end_target, eased)
	if position.distance_squared_to(target) > 0.0001:
		var parent_3d := get_parent() as Node3D
		look_at(parent_3d.to_global(target) if parent_3d != null else target)
	fov = lerpf(start_fov, end_fov, eased)

func _process(delta: float) -> void:
	elapsed += delta
	apply_pose(clampf(elapsed / shot_duration, 0.0, 1.0))
