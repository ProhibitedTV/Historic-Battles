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

# Dried, curled blades with asymmetrical lobes, folded edges and a raised vein.
# Eight triangles per leaf; keep the physical ground-contact test on every vertex.
func fallen_leaf(st: SurfaceTool,base: Vector3,tip: Vector3,wide: Vector3,tone: Color,roll: float) -> void:
	var axis := tip-base
	var a := base+axis*0.28
	var b := base+axis*0.67
	var ridge_a := a+Vector3.UP*wide.length()*0.15
	var ridge_b := b+Vector3.UP*wide.length()*0.12
	var l1 := a-wide*0.68+Vector3.UP*roll
	var r1 := a+wide*0.81+Vector3.UP*roll*0.36
	var l2 := b-wide*0.90+Vector3.UP*roll*0.54
	var r2 := b+wide*0.73+Vector3.UP*roll*0.88
	tri(st,base,l1,ridge_a,tone.darkened(0.16))
	tri(st,base,ridge_a,r1,tone)
	tri(st,l1,l2,ridge_a,tone.darkened(0.10))
	tri(st,l2,ridge_b,ridge_a,tone)
	tri(st,ridge_a,ridge_b,r2,tone.lightened(0.025))
	tri(st,ridge_a,r2,r1,tone.darkened(0.06))
	tri(st,l2,tip,ridge_b,tone.darkened(0.18))
	tri(st,ridge_b,tip,r2,tone)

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
		# Three visibly distinct grass/sedge-like forms, not species claims.
		# Broad basal bunches, arching narrow leaves, sparse upright shoots.
		var blades: int = [16,14,12][variant]
		var spread: float = [0.13,0.20,0.085][variant]
		for i in range(blades):
			var angle := rng.randf_range(0.0,TAU)
			var along := Vector3(cos(angle),0,sin(angle))
			var side := Vector3(-along.z,0,along.x)
			var root := along*rng.randf_range(0.012,spread)
			var h: float = rng.randf_range(0.10,0.36)*[0.78,1.12,1.28][variant]
			var reach: float = rng.randf_range(0.07,0.19)*[1.15,1.55,0.65][variant]
			var bend: float = rng.randf_range(-0.035,0.035)
			var p1 := root+along*reach*0.21+Vector3.UP*h*0.55
			var p2 := root+along*reach*0.62+Vector3.UP*h*0.91+side*bend
			var end: Vector3 = root+along*reach+Vector3.UP*h*float([0.64,0.48,1.05][variant])+side*bend*1.8
			var w: Vector3 = side*rng.randf_range(0.0035,0.0095)*[1.18,0.68,0.88][variant]
			var tone := Color(rng.randf_range(0.10,0.22),rng.randf_range(0.15,0.29),rng.randf_range(0.035,0.085))
			# Occasional senescent blades inside otherwise living bunches.
			if rng.randf()<0.18:tone=Color(0.25,0.22,0.095).lerp(tone,0.25)
			var lower := tone.darkened(0.12)
			tri(st,root-w,root+w,p1+w*0.88,lower)
			tri(st,root-w,p1+w*0.88,p1-w*0.88,lower)
			tri(st,p1-w*0.88,p1+w*0.88,p2+w*0.43,tone)
			tri(st,p1-w*0.88,p2+w*0.43,p2-w*0.43,tone)
			tri(st,p2-w*0.43,p2+w*0.43,end,tone.lightened(0.045))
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
			var curl := rng.randf_range(0.002,0.018)
			if i%5==0:tone=tone.lerp(Color(0.075,0.052,0.031),0.62)
			fallen_leaf(st,root,tip,side*rng.randf_range(0.018,0.045),tone,curl)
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
	var habitat := FastNoiseLite.new()
	habitat.seed=seed_value+839
	habitat.frequency=0.095
	habitat.fractal_octaves=3
	var counts: Array[int]=[]
	var corridor_counts: Array[int]=[]
	var patch_counts: Array[int]=[]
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
		var near_corridor := 0
		var patch_cells := {}
		for attempt in range(QUOTAS[kind]*25):
			if accepted>=QUOTAS[kind]:break
			var x: float=surface.x0+rng.randf_range(0.035,0.965)*(surface.cols-1)
			var z: float=surface.z0+rng.randf_range(0.035,0.965)*(surface.rows-1)
			var p := Vector2(x,z)
			var distance := p.distance_to(Geometry2D.get_closest_point_to_segment(p,start,finish))
			var patch := clampf(habitat.get_noise_2d(x,z)*0.5+0.5,0.0,1.0)
			# Redistribute the same inventory into irregular patches and a
			# broad review corridor, rather than blanket uniform density.
			var habitat_weight := lerpf(0.08,0.96,smoothstep(0.29,0.73,patch))
			var corridor_weight := lerpf(0.32,1.0,1.0-smoothstep(8.0,32.0,distance))
			if kind==3:
				habitat_weight=lerpf(0.30,0.97,1.0-smoothstep(0.22,0.78,patch))
			if rng.randf()>habitat_weight*corridor_weight:continue
			if kind in [1,2] and distance<4.0:continue
			var h: float=surface.elevation_at(x,z)
			var slope: float=surface.slope_at(x,z)
			if not is_finite(h) or not is_finite(slope) or slope>25.0:continue
			var scale_value := rng.randf_range(0.65,1.35)
			if kind==0:scale_value*=lerpf(0.72,1.32,patch)
			if kind==3:scale_value*=lerpf(1.05,1.35,1.0-patch)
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
			if distance<=16.0:near_corridor+=1
			var patch_cell := Vector2i(floori((x-surface.x0)/4.0),floori((z-surface.z0)/4.0))
			patch_cells[patch_cell]=int(patch_cells.get(patch_cell,0))+1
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
		corridor_counts.append(near_corridor)
		patch_counts.append(patch_cells.size())
	return {"distribution_policy":"organic-floor-v6","litter_geometry":"curled-eight-triangle-v1","corridor_counts":corridor_counts,"occupied_4m_cells":patch_counts,"families":FAMILY_NAMES,"counts":counts,"triangles":triangles,"batches":batch_count,"cell_m":CELL,"grounded_roots":roots,"max_root_offset_m":max_root_gap,"aligned_leaf_litter":litter_checked,"max_leaf_gap_m":max_litter_gap}
