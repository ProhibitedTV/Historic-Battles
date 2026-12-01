extends Node3D
class FlatSurface extends Node3D:
	var x0 := -64.0
	var z0 := -64.0
	var cols := 129
	var rows := 129
	func elevation_at(_x: float,_z: float) -> float:return 0.0
	func slope_at(_x: float,_z: float) -> float:return 0.0
	func normal_at(_x: float,_z: float) -> Vector3:return Vector3.UP
func _ready() -> void:
	var packed := load("res://entry.tscn") as PackedScene
	if packed==null:
		push_error("No imported botanical scene")
		get_tree().quit(1)
		return
	var surface := FlatSurface.new()
	add_child(surface)
	var detail = preload("res://woodland_detail.gd").new()
	add_child(detail)
	if not detail.populate(surface,308,packed):
		push_error("Sourced fern batch fixture failed")
		get_tree().quit(1)
		return
	print("BOTANICAL_NATIVE_FIXTURE_COMPLETE")
	get_tree().quit()
