extends SceneTree
const Cache=preload("res://cloth_cache.gd")
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var args:=OS.get_cmdline_user_args()
	if args.size()!=1:
		quit(1)
		return
	var cache:=Cache.new()
	if not cache.load_cache(args[0]):
		push_error("Cloth cache rejected")
		quit(1)
		return
	var first:=cache.arrays_at(0)
	if first.is_empty():
		quit(1)
		return
	var peak:=0.0
	for i in range(cache.frame_count):
		var arrays:=cache.arrays_at(i)
		var mesh:=cache.mesh_at(i,null)
		if arrays.is_empty() or mesh==null or mesh.surface_get_array_len(0)!=cache.vertex_count or mesh.surface_get_array_index_len(0)!=cache.index_count:
			push_error("Cloth frame native mesh mismatch")
			quit(1)
			return
		var v:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
		for j in range(v.size()):peak=maxf(peak,v[j].distance_to(first[Mesh.ARRAY_VERTEX][j]))
	if peak<=.000001:
		push_error("No measured deformation")
		quit(1)
		return
	if not cache.arrays_at(-1).is_empty() or not cache.arrays_at(cache.frame_count).is_empty():
		quit(1)
		return
	print("NATIVE_CLOTH_CACHE ",JSON.stringify({"frames":cache.frame_count,"vertices":cache.vertex_count,"indices":cache.index_count,"peak_displacement_m":peak,"publication_approved":false}))
	quit(0)
