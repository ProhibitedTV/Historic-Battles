extends Node3D
## Original fallen wood study. Surveyed geometry remains unchanged.
const SIDES := 18
const RINGS := 7
const COUNT := 24

func bark_material(color: Texture2D,normal: Texture2D,roughness: Texture2D) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = color
	mat.albedo_color = Color(0.72,0.66,0.57)
	mat.normal_enabled = true
	mat.normal_texture = normal
	mat.normal_scale = 0.85
	mat.roughness_texture = roughness
	mat.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
	mat.roughness = 1.0
	return mat

func put(st: SurfaceTool,point: Vector3,uv: Vector2) -> void:
	st.set_uv(uv)
	st.add_vertex(point)

func log_mesh(length_m: float,radius: float,phase: float,bark: Material) -> ArrayMesh:
	var rings: Array[PackedVector3Array] = []
	for i in range(RINGS):
		var t := float(i)/float(RINGS-1)
		var row := PackedVector3Array()
		for j in range(SIDES):
			var angle := TAU*float(j)/float(SIDES)
			var r := radius*lerpf(1.0,0.72,t)*(1.0+0.065*sin(angle*5.0+phase)+0.04*cos(angle*3.0+t*4.0))
			var bend := sin(t*PI)*radius*0.16
			var fracture := 0.0
			if i==0 or i==RINGS-1:
				fracture=radius*(0.32*sin(angle*3.0+phase)+0.21*cos(angle*7.0-phase)+0.15*sin(angle*11.0+phase))
			row.append(Vector3(cos(angle)*r+bend,length_m*(t-0.5)+fracture,sin(angle)*r))
		rings.append(row)
	var sides := SurfaceTool.new()
	sides.begin(Mesh.PRIMITIVE_TRIANGLES)
	sides.set_smooth_group(0)
	for i in range(RINGS-1):
		for j in range(SIDES):
			var k := (j+1)%SIDES
			var u0 := float(j)/SIDES*TAU*radius
			var u1 := float(j+1)/SIDES*TAU*radius
			var v0 := float(i)/(RINGS-1)*length_m
			var v1 := float(i+1)/(RINGS-1)*length_m
			put(sides,rings[i][j],Vector2(u0,v0))
			put(sides,rings[i][k],Vector2(u1,v0))
			put(sides,rings[i+1][j],Vector2(u0,v1))
			put(sides,rings[i][k],Vector2(u1,v0))
			put(sides,rings[i+1][k],Vector2(u1,v1))
			put(sides,rings[i+1][j],Vector2(u0,v1))
	sides.generate_normals()
	sides.generate_tangents()
	var mesh := sides.commit()
	mesh.surface_set_material(0,bark)
	var min_span := INF
	for end in [0,RINGS-1]:
		var lo := INF
		var hi := -INF
		for vertex in rings[int(end)]:
			lo=minf(lo,vertex.y)
			hi=maxf(hi,vertex.y)
		min_span=minf(min_span,hi-lo)
	mesh.set_meta("fracture_span_m",min_span)
	var cap := SurfaceTool.new()
	cap.begin(Mesh.PRIMITIVE_TRIANGLES)
	for end in [0,RINGS-1]:
		var row := rings[int(end)]
		var center := Vector3(0,length_m*(-0.5 if int(end)==0 else 0.5),0)
		for band in range(6):
			var inner := float(band)/6.0
			var outer := float(band+1)/6.0
			var tone := 0.82 if band%2==0 else 0.60
			if band==5:tone=0.43
			var color := Color(0.22,0.14,0.075)*tone
			color.a = 1.0
			for j in range(SIDES):
				var k := (j+1)%SIDES
				color=Color(0.22,0.14,0.075)*tone*(0.72+0.28*absf(sin(float(j)*2.4+phase)))
				color.a=1.0
				var points := [center.lerp(row[j],inner),center.lerp(row[j],outer),center.lerp(row[k],outer)]
				if int(end)==0:points.reverse()
				for point in points:
					cap.set_color(color)
					cap.add_vertex(point)
				if band>0:
					points = [center.lerp(row[j],inner),center.lerp(row[k],outer),center.lerp(row[k],inner)]
					if int(end)==0:points.reverse()
					for point in points:
						cap.set_color(color)
						cap.add_vertex(point)
	cap.generate_normals()
	cap.commit(mesh)
	var grain := StandardMaterial3D.new()
	grain.vertex_color_use_as_albedo = true
	grain.roughness = 0.96
	grain.cull_mode = BaseMaterial3D.CULL_DISABLED
	mesh.surface_set_material(1,grain)
	return mesh

func populate(surface: Node,seed_value: int,color: Texture2D,normal: Texture2D,roughness: Texture2D) -> bool:
	if color==null or normal==null or roughness==null:return false
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value+8731
	var bark := bark_material(color,normal,roughness)
	var accepted: Array[Vector2] = []
	var minimum := INF
	var maximum := -INF
	var length_min := INF
	var length_max := 0.0
	var samples := 0
	var min_fracture := INF
	for attempt in range(720):
		if accepted.size()>=COUNT:break
		var x: float = surface.x0+rng.randf_range(0.06,0.94)*(surface.cols-1)
		var z: float = surface.z0+rng.randf_range(0.06,0.94)*(surface.rows-1)
		var center := Vector2(x,z)
		# Preserve neutral portrait/camera clearing; no historic spatial claim.
		var clearing_a := Vector2(surface.x0+0.25*(surface.cols-1),surface.z0+0.75*(surface.rows-1))
		var clearing_b := Vector2(surface.x0+0.75*(surface.cols-1),surface.z0+0.56*(surface.rows-1))
		if center.distance_to(Geometry2D.get_closest_point_to_segment(center,clearing_a,clearing_b))<4.0:continue
		var crowded := false
		for old in accepted:
			if center.distance_squared_to(old)<25.0:
				crowded = true
				break
		if crowded:continue
		var angle := rng.randf_range(0,TAU)
		var direction := Vector2(cos(angle),sin(angle))
		var horizontal_length := rng.randf_range(1.2,3.4)
		var radius := rng.randf_range(0.10,0.23)
		var a := center-direction*horizontal_length*0.5
		var b := center+direction*horizontal_length*0.5
		var ha: float = surface.elevation_at(a.x,a.y)
		var hb: float = surface.elevation_at(b.x,b.y)
		if not is_finite(ha) or not is_finite(hb) or absf(hb-ha)>horizontal_length*0.4:continue
		var start := Vector3(a.x,ha+radius*0.76,a.y)
		var finish := Vector3(b.x,hb+radius*0.55,b.y)
		var length_m := start.distance_to(finish)
		var axis := (finish-start).normalized()
		var right := axis.cross(Vector3.UP).normalized()
		var front := right.cross(axis).normalized()
		var transform := Transform3D(Basis(right,axis,front),(start+finish)*0.5)
		# Sample the approximate underside of the tapered centerline, not just its endpoints.
		var low := INF
		var high := -INF
		for i in range(13):
			var t := float(i)/12.0
			var r := radius*lerpf(1.0,0.72,t)
			var bottom := start.lerp(finish,t)-front*r
			var h: float = surface.elevation_at(bottom.x,bottom.z)
			if not is_finite(h):
				low = -INF
				break
			var gap := bottom.y-h
			low = minf(low,gap)
			high = maxf(high,gap)
		if low< -0.12 or high>0.06 or not is_finite(low) or not is_finite(high):continue
		var instance := MeshInstance3D.new()
		instance.mesh = log_mesh(length_m,radius,rng.randf_range(0,TAU),bark)
		min_fracture=minf(min_fracture,float(instance.mesh.get_meta("fracture_span_m",0.0)))
		instance.transform = transform
		add_child(instance)
		accepted.append(center)
		minimum = minf(minimum,low)
		maximum = maxf(maximum,high)
		length_min = minf(length_min,length_m)
		length_max = maxf(length_max,length_m)
		samples += 13
	if accepted.size()!=COUNT:return false
	print("NATIVE_DEADWOOD ",JSON.stringify({"count":accepted.size(),"support_samples":samples,"min_underside_gap_m":minimum,"max_underside_gap_m":maximum,"min_length_m":length_min,"max_length_m":length_max,"bark_maps":3,"end_grain_surfaces":accepted.size(),"min_fracture_span_m":min_fracture}))
	return true
