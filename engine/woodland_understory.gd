extends Node3D
## Illustrative temperate forest strata, not an ancient species distribution.
const QUOTAS: Array[int] = [4200,720,160,4200]
const CELL := 16.0
const FAMILY_NAMES: Array[String] = ["grass","shrub","sapling","leaf_litter"]

func tri(st: SurfaceTool,a: Vector3,b: Vector3,c: Vector3,tone: Color) -> void:
	for p in [a,b,c]:
		st.set_color(tone)
		st.add_vertex(p)

func leaf(st: SurfaceTool,base: Vector3,tip: Vector3,wide: Vector3,tone: Color) -> void:
	var mid := base.lerp(tip,0.47)
	var ridge := mid+Vector3.UP*wide.length()*0.22
	tri(st,base,mid-wide,ridge,tone)
	tri(st,mid-wide,tip,ridge,tone)
	tri(st,tip,mid+wide,ridge,tone.darkened(0.08))
	tri(st,mid+wide,base,ridge,tone.darkened(0.08))

func stem(st: SurfaceTool,a: Vector3,b: Vector3,radius: float,tone: Color) -> void:
	var axis := (b-a).normalized()
	var u := axis.cross(Vector3.FORWARD).normalized()
	if u.length_squared()<0.5:u=axis.cross(Vector3.RIGHT).normalized()
	var v := axis.cross(u).normalized()
	for i in range(6):
		var p := (u*cos(float(i)*TAU/6.0)+v*sin(float(i)*TAU/6.0))*radius
		var q := (u*cos(float(i+1)*TAU/6.0)+v*sin(float(i+1)*TAU/6.0))*radius
		tri(st,a+p,a+q,b+p*0.35,tone)
		tri(st,a+q,b+q*0.35,b+p*0.35,tone)

func prototype(kind: int,variant: int) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed=9407+kind*100+variant
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	if kind==0:
		for i in range(18):
			var angle := rng.randf_range(0.0,TAU)
			var along := Vector3(cos(angle),0,sin(angle))
			var side := Vector3(-along.z,0,along.x)
			var root := along*rng.randf_range(0.015,0.11)
			var h: float = rng.randf_range(0.12,0.48)*[0.75,1.0,1.25][variant]
			var end := root+along*rng.randf_range(0.10,0.26)+Vector3.UP*h*0.78
			var mid := root.lerp(end,0.46)+Vector3.UP*h*0.19
			var half_width: Vector3 = side*rng.randf_range(0.005,0.014)*[0.65,1.0,1.35][variant]
			var tone := Color(rng.randf_range(0.12,0.27),rng.randf_range(0.20,0.35),rng.randf_range(0.035,0.09))
			tri(st,root-half_width,root+half_width,mid+half_width*0.70,tone)
			tri(st,root-half_width,mid+half_width*0.70,mid-half_width*0.70,tone)
			tri(st,mid-half_width*0.70,mid+half_width*0.70,end,tone)
	elif kind==1 or kind==2:
		var tall := kind==2
		var height: float = (rng.randf_range(1.15,1.95) if tall else rng.randf_range(0.46,0.87))*[0.80,1.0,1.18][variant]
		var spread: float = height*(0.34 if tall else 0.75)*[1.35,1.0,0.65][variant]
		var brown := Color(0.19,0.12,0.065)
		var top := Vector3(0.04,height,0.025)
		stem(st,Vector3.ZERO,top,0.025 if tall else 0.014,brown)
		for i in range(14 if tall else 10):
			var angle := float(i)*2.39996+rng.randf_range(-0.38,0.38)
			var along := Vector3(cos(angle),0,sin(angle))
			var side := Vector3(-along.z,0,along.x)
			var t := rng.randf_range(0.22,0.84)
			var a := top*t
			var b := a+along*spread*(1.12-t*0.65)+Vector3.UP*height*0.17
			var mid := a.lerp(b,0.52)+Vector3.UP*0.06
			stem(st,a,mid,0.011 if tall else 0.007,brown)
			stem(st,mid,b,0.006 if tall else 0.004,brown)
			for j in range(9):
				var p := mid.lerp(b,float(j)/9.0)
				var sign_value := -1.0 if j%2==0 else 1.0
				var end: Vector3 = p+side*sign_value*rng.randf_range(0.075,0.14)*[0.75,1.0,1.35][variant]+along*0.045+Vector3.UP*rng.randf_range(-0.025,0.05)
				var tone := Color(rng.randf_range(0.08,0.20),rng.randf_range(0.19,0.34),rng.randf_range(0.035,0.085))
				leaf(st,p,end,along*rng.randf_range(0.022,0.04)*[1.35,1.0,0.65][variant],tone)
	else:
		for i in range(28):
			var angle := rng.randf_range(0.0,TAU)
			var along := Vector3(cos(angle),0,sin(angle))
			var side := Vector3(-along.z,0,along.x)
			var root := Vector3(rng.randf_range(-0.24,0.24),rng.randf_range(0.004,0.018),rng.randf_range(-0.24,0.24))
			var tip := root+along*rng.randf_range(0.06,0.15)+Vector3.UP*rng.randf_range(0.004,0.018)
			var tone := Color(rng.randf_range(0.13,0.37),rng.randf_range(0.06,0.20),rng.randf_range(0.025,0.065))
			leaf(st,root,tip,side*rng.randf_range(0.018,0.045),tone)
	st.generate_normals()
	var mesh := st.commit()
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo=true
	mat.cull_mode=BaseMaterial3D.CULL_DISABLED
	mat.roughness=0.88 if kind<3 else 0.97
	if kind<3:
		mat.backlight_enabled=true
		mat.backlight=Color(0.09,0.15,0.035)
	mesh.surface_set_material(0,mat)
	return mesh

func populate(surface: Node,seed_value: int) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed=seed_value+92017
	var counts: Array[int]=[]
	var triangles: Array[int]=[]
	var batch_count := 0
	var roots := 0
	var litter_checked := 0
	var max_litter_gap := 0.0
	var max_root_gap := 0.0
	var start := Vector2(surface.x0+0.25*(surface.cols-1),surface.z0+0.75*(surface.rows-1))
	var finish := Vector2(surface.x0+0.75*(surface.cols-1),surface.z0+0.56*(surface.rows-1))
	for kind in range(QUOTAS.size()):
		var prototypes: Array[ArrayMesh]=[]
		for i in range(3):prototypes.append(prototype(kind,i))
		var buckets := {}
		var accepted := 0
		var rendered_triangles := 0
		for attempt in range(QUOTAS[kind]*25):
			if accepted>=QUOTAS[kind]:break
			var x: float=surface.x0+rng.randf_range(0.035,0.965)*(surface.cols-1)
			var z: float=surface.z0+rng.randf_range(0.035,0.965)*(surface.rows-1)
			var p := Vector2(x,z)
			var patch := sin(x*0.43+sin(z*0.17))*cos(z*0.39+x*0.09)
			if kind<3 and rng.randf()>lerpf(0.24,0.93,(patch+1.0)*0.5):continue
			if kind in [1,2] and p.distance_to(Geometry2D.get_closest_point_to_segment(p,start,finish))<4.0:continue
			var h: float=surface.elevation_at(x,z)
			var slope: float=surface.slope_at(x,z)
			if not is_finite(h) or not is_finite(slope) or slope>25.0:continue
			var scale_value := rng.randf_range(0.65,1.35)
			var orient := Basis(Vector3.UP,rng.randf_range(0.0,TAU))
			var variant := attempt%3
			if kind==3:
				var normal: Vector3=surface.normal_at(x,z)
				if normal.length_squared()<0.99:continue
				orient=Basis(Quaternion(Vector3.UP,normal))*orient
			var placement := Transform3D(orient.scaled(Vector3.ONE*scale_value),Vector3(x,h,z))
			if kind==3:
				var lo := INF
				var hi := -INF
				var vertices: PackedVector3Array=prototypes[variant].surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
				for vertex in vertices:
					var world: Vector3=placement*vertex
					var ground: float=surface.elevation_at(world.x,world.z)
					if not is_finite(ground):
						lo=-INF
						break
					lo=minf(lo,world.y-ground)
					hi=maxf(hi,world.y-ground)
				if not is_finite(lo) or hi-lo+0.003>0.09:continue
				placement.origin.y+=0.003-lo
				max_litter_gap=maxf(max_litter_gap,hi-lo+0.003)
				litter_checked+=1
			else:
				placement.origin.y-=0.012
				max_root_gap=maxf(max_root_gap,absf(placement.origin.y-h))
				roots+=1
			var key := Vector3i(floori((x-surface.x0)/CELL),variant,floori((z-surface.z0)/CELL))
			if not buckets.has(key):buckets[key]=[]
			buckets[key].append(placement)
			accepted+=1
			rendered_triangles+=floori(float(prototypes[variant].surface_get_array_len(0))/3.0)
		var actual_count := 0
		for key: Vector3i in buckets:
			var entries: Array=buckets[key]
			var mm := MultiMesh.new()
			mm.transform_format=MultiMesh.TRANSFORM_3D
			mm.mesh=prototypes[key.y]
			mm.instance_count=entries.size()
			var bounds := AABB()
			for i in range(entries.size()):
				var expected: Transform3D=entries[i]
				mm.set_instance_transform(i,expected)
				if mm.get_instance_transform(i).origin.distance_to(expected.origin)>0.001:return {}
				var box: AABB=expected*mm.mesh.get_aabb()
				bounds=box if i==0 else bounds.merge(box)
			mm.custom_aabb=bounds.grow(0.05)
			var node := MultiMeshInstance3D.new()
			node.multimesh=mm
			add_child(node)
			actual_count+=mm.instance_count
			batch_count+=1
		if accepted!=QUOTAS[kind] or actual_count!=accepted:return {}
		counts.append(actual_count)
		triangles.append(rendered_triangles)
	return {"families":FAMILY_NAMES,"counts":counts,"triangles":triangles,"batches":batch_count,"cell_m":CELL,"grounded_roots":roots,"max_root_offset_m":max_root_gap,"aligned_leaf_litter":litter_checked,"max_leaf_gap_m":max_litter_gap}
