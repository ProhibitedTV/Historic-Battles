extends Node3D
## Illustrative original ground flora, stones and fallen leaves; no historical ecology claim.
func material(color: Color, foliage: bool) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.vertex_color_use_as_albedo = true
	mat.roughness = 0.94
	if foliage:
		mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		mat.backlight_enabled = true
		mat.backlight = Color(0.12,0.19,0.05)
	return mat

func triangle(st: SurfaceTool, a: Vector3,b: Vector3,c: Vector3,color: Color) -> void:
	for v in [a,b,c]:
		st.set_color(color)
		st.add_vertex(v)

func fern() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in range(7):
		var angle := float(j)*TAU/7.0
		var along := Vector3(cos(angle),0,sin(angle))
		var side := Vector3(-sin(angle),0,cos(angle))
		for i in range(1,15):
			var t := float(i)/15.0
			var center := along*t*0.42+Vector3.UP*(0.08+sin(t*PI*0.8)*0.23)
			var length := 0.095*sin(t*PI)+0.009
			for sign_value in [-1.0,1.0]:
				var tip := center+side*length*float(sign_value)+along*0.04-Vector3.UP*0.012
				var mid := center.lerp(tip,0.48)
				var ridge := mid+Vector3.UP*0.008
				var shoulder := along*0.011*sin(t*PI)+along*0.004
				var col := Color(0.12+0.06*t,0.25+0.11*t,0.045)
				triangle(st,center,mid-shoulder,ridge,col)
				triangle(st,mid-shoulder,tip,ridge,col)
				triangle(st,tip,mid+shoulder,ridge,col)
				triangle(st,mid+shoulder,center,ridge,col)
	st.generate_normals()
	var mesh := st.commit()
	mesh.surface_set_material(0,material(Color.WHITE,true))
	return mesh

func litter() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rng := RandomNumberGenerator.new()
	rng.seed = 121
	for i in range(14):
		var p := Vector3(rng.randf_range(-0.22,0.22),rng.randf_range(0.012,0.035),rng.randf_range(-0.22,0.22))
		var angle := rng.randf_range(0,TAU)
		var u := Vector3(cos(angle),0,sin(angle))*rng.randf_range(0.035,0.065)
		var v := Vector3(-u.z,0,u.x)*0.5
		var ridge := p+Vector3.UP*0.012
		var col := Color(rng.randf_range(0.20,0.38),rng.randf_range(0.10,0.21),0.045)
		triangle(st,p-u,p+v,ridge,col)
		triangle(st,p+v,p+u,ridge,col)
		triangle(st,p+u,p-v,ridge,col)
		triangle(st,p-v,p-u,ridge,col)
	st.generate_normals()
	var mesh := st.commit()
	mesh.surface_set_material(0,material(Color.WHITE,true))
	return mesh

func sourced_variants(packed: PackedScene) -> Array[Mesh]:
	var result: Array[Mesh]=[]
	var root := packed.instantiate()
	add_child(root)
	var meshes := root.find_children("*","MeshInstance3D",true,false)
	print("BOTANICAL_IMPORTED_MESHES ",meshes.size())
	if root is MeshInstance3D:meshes.push_front(root)
	for child in meshes:
		var item := child as MeshInstance3D
		if item.mesh==null:continue
		var raw := item.mesh
		var transform := global_transform.affine_inverse()*item.global_transform
		var aabb := transform*raw.get_aabb()
		var center := Vector3(aabb.get_center().x,aabb.position.y,aabb.get_center().z)
		print("BOTANICAL_VARIANT_BOUNDS ",JSON.stringify({"name":String(item.name),"size":[aabb.size.x,aabb.size.y,aabb.size.z],"surfaces":raw.get_surface_count()}))
		if aabb.size.y<0.05 or aabb.size.y>2.0 or maxf(aabb.size.x,aabb.size.z)>4.0:continue
		var mesh := ArrayMesh.new()
		var valid := true
		for i in range(raw.get_surface_count()):
			var mat := item.get_active_material(i) as StandardMaterial3D
			if mat==null or mat.albedo_texture==null:
				print("BOTANICAL_MATERIAL_REJECTED ",String(item.name)," surface ",i)
				valid=false
				break
			var arrays := raw.surface_get_arrays(i)
			var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			var normals: PackedVector3Array=arrays[Mesh.ARRAY_NORMAL]
			if normals.size()!=vertices.size():
				valid=false
				break
			var normal_basis := transform.basis.inverse().transposed()
			for j in range(vertices.size()):
				vertices[j]=transform*vertices[j]-center
				normals[j]=(normal_basis*normals[j]).normalized()
			arrays[Mesh.ARRAY_VERTEX]=vertices
			arrays[Mesh.ARRAY_NORMAL]=normals
			var tangents: PackedFloat32Array=arrays[Mesh.ARRAY_TANGENT]
			if tangents.size()==vertices.size()*4:
				for j in range(vertices.size()):
					var t := (transform.basis*Vector3(tangents[j*4],tangents[j*4+1],tangents[j*4+2])).normalized()
					tangents[j*4]=t.x
					tangents[j*4+1]=t.y
					tangents[j*4+2]=t.z
					if transform.basis.determinant()<0:tangents[j*4+3]*=-1.0
				arrays[Mesh.ARRAY_TANGENT]=tangents
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
			mesh.surface_set_material(i,mat)
		if valid and mesh.get_surface_count()>0:result.append(mesh)
	remove_child(root)
	root.free()
	return result

func populate(surface: Node, seed_value: int, sourced: PackedScene=null) -> bool:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value+4021
	var stone := SphereMesh.new()
	stone.radius = 0.13
	stone.height = 0.18
	stone.radial_segments = 7
	stone.rings = 4
	stone.material = material(Color(0.28,0.27,0.23),false)
	var variants: Array[Mesh]=[]
	if sourced!=null:
		variants=sourced_variants(sourced)
		if variants.is_empty():
			print("BOTANICAL_NO_VALID_VARIANTS")
			return false
	var prototypes: Array[Mesh] = [fern(),litter(),stone]
	var quotas: Array[int] = [700,2300,450]
	var totals: Array[int] = []
	var max_litter_gap := 0.0
	var litter_minimum := 1.0
	var aligned := 0
	var litter_vertices: PackedVector3Array = prototypes[1].surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	for kind in range(prototypes.size()):
		var transforms: Array[Transform3D] = []
		var colors: Array[Color] = []
		for i in range(quotas[kind]*5):
			if transforms.size() >= quotas[kind]: break
			var x: float = surface.x0+rng.randf_range(0.03,0.97)*(surface.cols-1)
			var z: float = surface.z0+rng.randf_range(0.03,0.97)*(surface.rows-1)
			var h: float = surface.elevation_at(x,z)
			var slope: float = surface.slope_at(x,z)
			if not is_finite(h) or not is_finite(slope) or slope>25.0: continue
			# Cluster rather than distribute flora evenly.
			if kind==0 and sin(x*0.19)*cos(z*0.14)<-0.22: continue
			var scale_value := rng.randf_range(0.55,1.5)
			var normal: Vector3 = surface.normal_at(x,z)
			if normal.length_squared()<0.99:continue
			var angle := rng.randf_range(0,TAU)
			var orient := Basis(Vector3.UP,angle)
			# Ferns grow upwards; fallen leaves and stones follow the actual triangle.
			if kind!=0:
				orient = Basis(Quaternion(Vector3.UP,normal))*orient
			var transform := Transform3D(orient.scaled(Vector3.ONE*scale_value),Vector3(x,h,z))
			if kind==1:
				var min_gap := INF
				var max_gap := -INF
				for vertex in litter_vertices:
					var world: Vector3 = transform*vertex
					var ground: float = surface.elevation_at(world.x,world.z)
					if not is_finite(ground):
						min_gap = -INF
						break
					var gap := world.y-ground
					min_gap = minf(min_gap,gap)
					max_gap = maxf(max_gap,gap)
				if not is_finite(min_gap) or not is_finite(max_gap):continue
				# Reject patches that straddle too sharp a ridge rather than float.
				var offset := 0.004-min_gap
				if max_gap+offset>0.095:continue
				transform.origin.y += offset
				max_litter_gap = maxf(max_litter_gap,max_gap+offset)
				litter_minimum = minf(litter_minimum,min_gap+offset)
				aligned += 1
			elif kind==2:
				# Sink the lower stone surface into the measured ground.
				transform.origin.y -= 0.025*scale_value
			transforms.append(transform)
			var tone := rng.randf_range(0.75,1.0)
			colors.append(Color(tone,tone,tone,1))
		if transforms.is_empty(): continue
		if kind==0 and not variants.is_empty():
			var total := 0
			var error := 0.0
			var submitted := 0
			var batches := 0
			var buckets := {}
			for i in range(transforms.size()):
				var pose := transforms[i]
				var key := Vector3i(floori(pose.origin.x/16.0),i%variants.size(),floori(pose.origin.z/16.0))
				if not buckets.has(key):buckets[key]=[]
				buckets[key].append(pose)
			for key: Vector3i in buckets:
				var batch := MultiMesh.new()
				batch.transform_format=MultiMesh.TRANSFORM_3D
				batch.mesh=variants[key.y]
				var entries: Array=buckets[key]
				batch.instance_count=entries.size()
				var bounds := AABB()
				for i in range(entries.size()):
					var pose: Transform3D=entries[i]
					batch.set_instance_transform(i,pose)
					error=maxf(error,batch.get_instance_transform(i).origin.distance_to(pose.origin))
					var box: AABB=pose*batch.mesh.get_aabb()
					bounds=box if i==0 else bounds.merge(box)
				batch.custom_aabb=bounds.grow(0.05)
				var triangles := 0
				for index in range(batch.mesh.get_surface_count()):
					var arrays := batch.mesh.surface_get_arrays(index)
					var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
					var indices: PackedInt32Array=arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
					triangles+=floori(float(indices.size() if not indices.is_empty() else vertices.size())/3.0)
				submitted+=triangles*batch.instance_count
				var node := MultiMeshInstance3D.new()
				node.multimesh=batch
				add_child(node)
				total+=batch.instance_count
				batches+=1
			if total!=quotas[0] or error>.001:
				print("BOTANICAL_BATCH_REJECTED ",total," transform error ",error)
				return false
			totals.append(total)
			print("NATIVE_SOURCED_FERNS ",JSON.stringify({"instances":total,"textured_variants":variants.size(),"maximum_root_error_m":error,"submitted_triangles":submitted,"batches":batches,"cell_m":16}))
			continue
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = prototypes[kind]
		mm.instance_count = transforms.size()
		for i in range(transforms.size()):
			mm.set_instance_transform(i,transforms[i])
			mm.set_instance_color(i,colors[i])
		var node := MultiMeshInstance3D.new()
		node.multimesh = mm
		add_child(node)
		totals.append(transforms.size())
	print("WOODLAND_DETAIL_COUNTS ",JSON.stringify(totals))
	print("WOODLAND_GROUND_CONTACT ",JSON.stringify({"aligned_litter":aligned,"max_gap_m":max_litter_gap,"min_gap_m":litter_minimum}))
	return totals==quotas
