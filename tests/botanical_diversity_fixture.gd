extends Node3D
class FlatSurface extends Node3D:
	var x0 := -64.0
	var z0 := -64.0
	var cols := 129
	var rows := 129
	func elevation_at(_x: float,_z: float) -> float:return 0.0
	func slope_at(_x: float,_z: float) -> float:return 0.0
func _ready() -> void:
	var sources: Array[PackedScene]=[]
	for i in range(3):
		var packed := load("res://plant-"+str(i)+".tscn") as PackedScene
		if packed==null:
			get_tree().quit(1)
			return
		sources.append(packed)
	var surface := FlatSurface.new()
	add_child(surface)
	var layer = preload("res://botanical_diversity.gd").new()
	add_child(layer)
	var focus: Array[Vector2] = [Vector2(-18,-12),Vector2(0,0),Vector2(18,12)]
	if not layer.populate(surface,sources,308,focus):
		push_error("Diversity fixture failed")
		get_tree().quit(1)
		return
	print("DIVERSITY_FIXTURE_COMPLETE")
	get_tree().quit()
