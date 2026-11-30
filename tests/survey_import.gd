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
	var surface = load("res://survey_surface.gd").new()
	surface.metadata_path = "res://survey/terrain.json"
	surface.grid_path = "res://survey/heights.f32"
	if not surface.load_surface():
		push_error("Native surface sampler load failed")
		surface.free()
		quit(1)
		return
	# Known planar fixture: elevation 80 + col*0.1 - row*0.2.
	var origin: float = surface.elevation_origin
	for p in [Vector2(0.5,0.5),Vector2(12.75,19.25),Vector2(32.5,32.5),Vector2(64.5,64.5)]:
		var expected: float = 80.0+(p.x-0.5)*0.1-(p.y-0.5)*0.2-origin
		if absf(surface.elevation_at(p.x,p.y)-expected)>0.0001:
			push_error("Surface interpolation mismatch")
			surface.free()
			quit(1)
			return
	if not is_nan(surface.elevation_at(-1.0,0.5)):
		push_error("Sampler extrapolated outside survey")
		surface.free()
		quit(1)
		return
	surface.free()
	print("SURVEY_IMPORT_PASS ", ba, " ", bb, " native sampled elevations and bounds")
	quit(0)
