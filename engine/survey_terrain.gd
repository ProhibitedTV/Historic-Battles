extends Node3D
## Imported surveyed tiles are already in one local metre-coordinate frame.
@export var terrain_tiles: Array[Mesh] = []
@export var ground_material: Material

func _ready() -> void:
	if terrain_tiles.is_empty() or ground_material == null:
		push_error("Survey terrain requires catalogued meshes and reviewed ground material")
		get_tree().quit(1)
		return
	for tile in terrain_tiles:
		if tile == null:
			push_error("Missing terrain tile")
			get_tree().quit(1)
			return
		var instance := MeshInstance3D.new()
		instance.mesh = tile
		instance.material_override = ground_material
		add_child(instance)
