extends Node3D
## Independent illustrative vegetation layer. Retain full source mesh and textures.
const IDS = ["shrub_04","shrub_03","grass_medium_02"]
const QUOTAS = [40,160,480]
const LIMITS = [1200000,1400000,4000000]
func triangles(mesh: Mesh) -> int:
	var count := 0
	for i in range(mesh.get_surface_count()):
		var arrays := mesh.surface_get_arrays(i)
		var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
		count+=floori(float(indices.size() if not indices.is_empty() else verts.size())/3.0)
	return count
func populate(surface: Node, sources: Array[PackedScene], seed_value: int, focus_points: Array[Vector2] = []) -> bool:
	if sources.size()!=IDS.size():return false
	var loader = preload("res://woodland_detail.gd").new()
	add_child(loader)
	var report := []
	for k in range(IDS.size()):
		var variants: Array[Mesh] = loader.sourced_variants(sources[k])
		if variants.is_empty():return false
		var rng := RandomNumberGenerator.new()
		rng.seed=seed_value+8500+k*73
		var buckets := {}
		var layout := HashingContext.new()
		layout.start(HashingContext.HASH_SHA256)
		var occupied := {}
		var count := 0
		var submitted := 0
		var foreground_count := 0
		var min_space: float = [1.5,0.75,0.35][k]
		var separation := min_space*min_space
		for attempt in range(QUOTAS[k]*40):
			if count>=QUOTAS[k]:break
			var x: float=surface.x0+rng.randf_range(.05,.95)*(surface.cols-1)
			var z: float=surface.z0+rng.randf_range(.05,.95)*(surface.rows-1)
			# Allocate part of the existing inventory to the visible camera-to-target
			# corridor, preserving the same total mesh and triangle budget.
			if not focus_points.is_empty() and count<QUOTAS[k]/2:
				var anchor: Vector2 = focus_points[rng.randi_range(0,focus_points.size()-1)]
				x=anchor.x+rng.randf_range(-11.0,11.0)
				z=anchor.y+rng.randf_range(-11.0,11.0)
				if x<surface.x0+1 or z<surface.z0+1 or x>surface.x0+surface.cols-2 or z>surface.z0+surface.rows-2:continue
			if sin(x*.16+k*1.3)*cos(z*.21-k*.7)<-.15:continue
			var h: float=surface.elevation_at(x,z)
			var slope: float=surface.slope_at(x,z)
			if not is_finite(h) or not is_finite(slope) or slope>24.0:continue
			var cell := Vector2i(floori(x/min_space),floori(z/min_space))
			var clear := true
			for dz in range(-1,2):
				for dx in range(-1,2):
					for prior: Vector2 in occupied.get(cell+Vector2i(dx,dz),[]):
						if prior.distance_squared_to(Vector2(x,z))<separation:clear=false
			if not clear:continue
			if not occupied.has(cell):occupied[cell]=[]
			occupied[cell].append(Vector2(x,z))
			var variant := count%variants.size()
			var scale_value := rng.randf_range(.76,1.16)
			var pose := Transform3D(Basis(Vector3.UP,rng.randf_range(0,TAU)).scaled(Vector3.ONE*scale_value),Vector3(x,h-.005,z))
			var key := Vector3i(floori(x/16),variant,floori(z/16))
			if not buckets.has(key):buckets[key]=[]
			buckets[key].append(pose)
			layout.update(var_to_bytes([variant,pose]))
			if not focus_points.is_empty() and count<QUOTAS[k]/2:foreground_count+=1
			count+=1
			submitted+=triangles(variants[variant])
		if count!=QUOTAS[k] or submitted>LIMITS[k]:return false
		var error := 0.0
		for key: Vector3i in buckets:
			var mm := MultiMesh.new()
			mm.transform_format=MultiMesh.TRANSFORM_3D
			mm.mesh=variants[key.y]
			var entries: Array=buckets[key]
			mm.instance_count=entries.size()
			var bounds := AABB()
			for i in range(entries.size()):
				var pose: Transform3D=entries[i]
				mm.set_instance_transform(i,pose)
				var observed := mm.get_instance_transform(i)
				var ground: float=surface.elevation_at(observed.origin.x,observed.origin.z)
				error=maxf(error,absf(observed.origin.y-ground+.005))
				var box: AABB=observed*mm.mesh.get_aabb()
				bounds=box if i==0 else bounds.merge(box)
			mm.custom_aabb=bounds.grow(.05)
			var node := MultiMeshInstance3D.new()
			node.multimesh=mm
			add_child(node)
		if error>.001:return false
		report.append({"asset":IDS[k],"instances":count,"variants":variants.size(),"triangles":submitted,"batches":buckets.size(),"root_error_m":error,"cell_m":16,"minimum_spacing_m":min_space,"camera_corridor_allocated":foreground_count,"layout_sha256":layout.finish().hex_encode()})
	loader.queue_free()
	print("NATIVE_BOTANICAL_DIVERSITY ",JSON.stringify(report))
	return true
