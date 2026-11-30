extends SceneTree
func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		quit(1)
		return
	var a := load(args[0]) as Mesh
	var b := load(args[1]) as Mesh
	if a == null or b == null:
		push_error("Terrain OBJ import failed")
		quit(1)
		return
	var ba := a.get_aabb()
	var bb := b.get_aabb()
	if absf(ba.size.x - 32.0) > 0.001 or absf(ba.size.z - 32.0) > 0.001 or absf(ba.end.x - bb.position.x) > 0.001:
		push_error("Terrain scale/seam mismatch")
		quit(1)
		return
	if absf(ba.size.y - 9.6) > 0.002:
		push_error("Terrain height range mismatch")
		quit(1)
		return
	var arr := a.surface_get_arrays(0)
	var normals: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	if normals.is_empty():
		quit(1)
		return
	for n in normals:
		if n.y < 0.95:
			push_error("Terrain normals not facing up")
			quit(1)
			return
	print("SURVEY_IMPORT_PASS ", ba, " ", bb)
	quit(0)
