extends Node3D
## Illustrative background forest; native surveyed elevations, full sealed tree meshes.
const COUNT := 480
const CELL := 32.0

func populate(inner: Node,outer: Node,meshes: Array[Mesh],seed_value: int) -> Dictionary:
	if not outer.load_surface() or meshes.size()<6:return {}
	var rng := RandomNumberGenerator.new()
	rng.seed=seed_value+40171
	var accepted: Array[Vector2]=[]
	var buckets := {}
	var min_distance := INF
	var max_root := 0.0
	var tree_proportions = preload("res://tree_proportions.gd")
	var min_aspect := INF
	var max_aspect := 0.0
	for attempt in range(COUNT*40):
		if accepted.size()>=COUNT:break
		var x: float=outer.x0+rng.randf_range(5.0,float(outer.cols-6))
		var z: float=outer.z0+rng.randf_range(5.0,float(outer.rows-6))
		var dx: float=maxf(maxf(inner.x0-x,x-(inner.x0+inner.cols-1)),0.0)
		var dz: float=maxf(maxf(inner.z0-z,z-(inner.z0+inner.rows-1)),0.0)
		var distance := Vector2(dx,dz).length()
		if distance<3.0:continue
		var point := Vector2(x,z)
		var crowded := false
		for other in accepted:
			if other.distance_squared_to(point)<20.25:
				crowded=true
				break
		if crowded:continue
		var h: float=outer.elevation_at(x,z)
		var slope: float=outer.slope_at(x,z)
		if not is_finite(h) or not is_finite(slope) or slope>30.0:continue
		var variant := accepted.size()%meshes.size()
		var scale_value := rng.randf_range(0.7,1.5)
		var basis: Basis=tree_proportions.pose(rng.randf_range(0.0,TAU),scale_value,seed_value+40171,accepted.size(),0.7,1.5)
		var aspect: float=tree_proportions.aspect(basis)
		min_aspect=minf(min_aspect,aspect)
		max_aspect=maxf(max_aspect,aspect)
		var pose := Transform3D(basis,Vector3(x,h,z))
		var key := Vector3i(floori((x-outer.x0)/CELL),variant,floori((z-outer.z0)/CELL))
		if not buckets.has(key):buckets[key]=[]
		buckets[key].append(pose)
		accepted.append(point)
		min_distance=minf(min_distance,distance)
		max_root=maxf(max_root,absf(pose.origin.y-h))
	var count := 0
	var error := 0.0
	var total_triangles := 0
	for key: Vector3i in buckets:
		var entries: Array=buckets[key]
		var mm := MultiMesh.new()
		mm.transform_format=MultiMesh.TRANSFORM_3D
		mm.mesh=meshes[key.y]
		mm.instance_count=entries.size()
		var bounds := AABB()
		for i in range(entries.size()):
			var expected: Transform3D=entries[i]
			mm.set_instance_transform(i,expected)
			var actual := mm.get_instance_transform(i)
			error=maxf(error,actual.origin.distance_to(expected.origin))
			error=maxf(error,actual.basis.x.distance_to(expected.basis.x))
			error=maxf(error,actual.basis.y.distance_to(expected.basis.y))
			error=maxf(error,actual.basis.z.distance_to(expected.basis.z))
			var box: AABB=expected*mm.mesh.get_aabb()
			bounds=box if i==0 else bounds.merge(box)
		mm.custom_aabb=bounds.grow(0.25)
		var node := MultiMeshInstance3D.new()
		node.multimesh=mm
		add_child(node)
		count+=mm.instance_count
		var mesh_triangles := 0
		for surface_index in range(mm.mesh.get_surface_count()):
			var arrays := mm.mesh.surface_get_arrays(surface_index)
			var indices: PackedInt32Array=arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
			var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			mesh_triangles+=floori(float(indices.size() if not indices.is_empty() else vertices.size())/3.0)
		total_triangles+=mesh_triangles*mm.instance_count
	if count!=COUNT or error>0.001:return {}
	return {"instances":count,"submitted_triangles":total_triangles,"batches":buckets.size(),"cell_m":CELL,"minimum_inner_distance_m":min_distance,"maximum_root_error_m":max_root,"maximum_transform_error":error,"full_mesh":true,"survey_rows":outer.rows,"survey_cols":outer.cols,"proportion_policy":"bounded-instance-v1","min_relative_aspect":min_aspect,"max_relative_aspect":max_aspect}
