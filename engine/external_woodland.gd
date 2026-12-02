extends Node3D
## Isolated scanned asset comparison. No alteration of existing approved woodland.
const NAMES := ["dead_tree_trunk","tree_stump_01","single_root","rock_moss_set_01","fern_02"]
const COUNTS := [1,1,1,6,4]
func populate(surface,scenes:Array[PackedScene],origin:Vector2,target:Vector2,roots:Array[Vector2],seed_value:int)->Dictionary:
	if scenes.size()!=NAMES.size():return {}
	var rng:=RandomNumberGenerator.new()
	rng.seed=seed_value+9041
	var forward:Vector2=(target-origin).normalized()
	var side:=Vector2(-forward.y,forward.x)
	var used:Array[Vector2]=[]
	var radii:Array[float]=[]
	var records:Array=[]
	var total_triangles:=0
	var max_gap:=0.0
	for family in range(scenes.size()):
		var source:=scenes[family].instantiate()
		var meshes:=source.find_children("*","MeshInstance3D",true,false)
		if source is MeshInstance3D:meshes.push_front(source)
		if meshes.size()!=COUNTS[family]:
			source.free()
			return {}
		for item in meshes:
			var mesh:Mesh=item.mesh
			if mesh==null:
				source.free()
				return {}
			var bounds:=mesh.get_aabb()
			if bounds.size.x<=0 or bounds.size.y<=0 or bounds.size.z<=0 or bounds.size.length()>15:
				source.free()
				return {}
			var triangles:=0
			var support:=PackedVector3Array()
			var material_count:=0
			for k in range(mesh.get_surface_count()):
				var arrays:=mesh.surface_get_arrays(k)
				var vertices:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
				var indices:PackedInt32Array=arrays[Mesh.ARRAY_INDEX]
				triangles+=int((indices.size() if not indices.is_empty() else vertices.size())/3)
				var material:=mesh.surface_get_material(k) as StandardMaterial3D
				if material!=null and material.albedo_texture!=null and material.normal_enabled and material.normal_texture!=null:material_count+=1
				for v in vertices:
					if v.y<=bounds.position.y+minf(0.025,bounds.size.y*0.06):support.append(v)
			if support.is_empty() or material_count!=mesh.get_surface_count():
				source.free()
				return {}
			var centre:=bounds.get_center()
			var placed:=false
			for attempt in range(320):
				# Native review 15610085392 showed rocks dominating the near
				# foreground. Preserve authored scale, use midground flanks.
				var along:=rng.randf_range(5.0,19.0)
				var lateral:=rng.randf_range(-7.0,7.0)
				if family==3:
					along=rng.randf_range(13.0,27.0)
					lateral=rng.randf_range(4.0,11.0)*(1.0 if rng.randf()<.5 else -1.0)
				var at:=origin+forward*along+side*lateral
				var occupied:=false
				var radius:=Vector2(bounds.size.x,bounds.size.z).length()*0.5
				for i in range(used.size()):
					if used[i].distance_to(at)<maxf(radius+1.5,radius+radii[i]+.35):occupied=true
				for p in roots:
					if p.distance_to(at)<radius+0.75:occupied=true
				if occupied:continue
				var yaw:=rng.randf_range(0.0,TAU)
				# Fit the authored support to the local terrain tangent instead of
				# floating the long scan level across a slope. Keep the same gap gate.
				var hx0:float=surface.elevation_at(at.x-0.5,at.y)
				var hx1:float=surface.elevation_at(at.x+0.5,at.y)
				var hz0:float=surface.elevation_at(at.x,at.y-0.5)
				var hz1:float=surface.elevation_at(at.x,at.y+0.5)
				if not is_finite(hx0+hx1+hz0+hz1):continue
				var normal:=Vector3(hx0-hx1,1.0,hz0-hz1).normalized()
				if normal.dot(Vector3.UP)<cos(deg_to_rad(12.0)):continue
				var basis:=Basis(Quaternion(Vector3.UP,normal))*Basis(Vector3.UP,yaw)
				var low:=INF
				var high:=-INF
				for v in support:
					var offset:Vector3=basis*(v-Vector3(centre.x,0,centre.z))
					var height:float=surface.elevation_at(at.x+offset.x,at.y+offset.z)
					if not is_finite(height):
						low=INF
						break
					var floor_y:=height-offset.y
					low=minf(low,floor_y)
					high=maxf(high,floor_y)
				if not is_finite(low) or high-low>0.09:continue
				var instance:=MeshInstance3D.new()
				instance.mesh=mesh
				add_child(instance)
				var shift:=basis*Vector3(centre.x,0,centre.z)
				instance.transform=Transform3D(basis,Vector3(at.x,high,at.y)-shift)
				used.append(at)
				radii.append(radius)
				max_gap=maxf(max_gap,high-low)
				total_triangles+=triangles
				records.append({"asset":NAMES[family],"mesh":str(item.name),"triangles":triangles,"size_m":[bounds.size.x,bounds.size.y,bounds.size.z],"support_vertices":support.size(),"max_support_gap_m":high-low,"albedo_normal_surfaces":material_count,"along_m":along,"lateral_m":lateral,"radius_m":radius,"centre_xz":[at.x,at.y]})
				placed=true
				break
			if not placed:
				source.free()
				return {}
		source.free()
	if total_triangles>300000 or records.size()!=13:return {}
	return {"placement_policy":"midground-rock-flanks-v2","records":records,"triangles":total_triangles,"max_support_gap_m":max_gap,"count":records.size(),"visual_approved":false,"historical_approved":false}
