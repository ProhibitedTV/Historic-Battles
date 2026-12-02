extends SceneTree
class OuterSurface extends Node3D:
	var x0 := -127.5
	var z0 := -127.5
	var cols := 385
	var rows := 385
	func load_surface() -> bool:return true
	func elevation_at(x: float,z: float) -> float:
		return x*0.05+z*0.035+0.15*sin(x*0.17)*cos(z*0.13)
	func slope_at(_x: float,_z: float) -> float:return 5.0
func _initialize() -> void:
	call_deferred("exercise")
func exercise() -> void:
	var outer := OuterSurface.new()
	root.add_child(outer)
	var inner := OuterSurface.new()
	inner.x0=0.5
	inner.z0=0.5
	inner.cols=129
	inner.rows=129
	root.add_child(inner)
	var meshes: Array[Mesh]=[]
	for i in range(6):
		var mesh := BoxMesh.new()
		mesh.size=Vector3(1.0,4.0+float(i),1.0)
		meshes.append(mesh)
	var forest = preload("res://distant_woodland.gd").new()
	root.add_child(forest)
	var report: Dictionary=forest.populate(inner,outer,meshes,308)
	var count := 0
	var min_aspect := INF
	var max_aspect := 0.0
	for node in forest.get_children():
		var mm: MultiMesh=node.multimesh
		for i in range(mm.instance_count):
			var actual := mm.get_instance_transform(i)
			var pos := actual.origin
			for length in [actual.basis.x.length(),actual.basis.y.length(),actual.basis.z.length()]:
				if length<0.6999 or length>1.5001:
					push_error("Tree scale outside original envelope")
					quit(1)
					return
			var aspect := (actual.basis.x.length()+actual.basis.z.length())/(2.0*actual.basis.y.length())
			min_aspect=minf(min_aspect,aspect)
			max_aspect=maxf(max_aspect,aspect)
			var dx := maxf(maxf(inner.x0-pos.x,pos.x-(inner.x0+inner.cols-1)),0.0)
			var dz := maxf(maxf(inner.z0-pos.z,pos.z-(inner.z0+inner.rows-1)),0.0)
			if Vector2(dx,dz).length()<2.999 or absf(pos.y-outer.elevation_at(pos.x,pos.z))>0.001:
				push_error("Actual distant root invalid")
				quit(1)
				return
			count+=1
	if count!=480 or report.get("instances")!=count or report.get("submitted_triangles")!=count*12:
		push_error("Distant woodland fixture failed")
		quit(1)
		return
	if min_aspect>0.84 or max_aspect<1.19 or absf(min_aspect-float(report["min_relative_aspect"]))>0.001 or absf(max_aspect-float(report["max_relative_aspect"]))>0.001:
		push_error("Missing actual tree proportion variety")
		quit(1)
		return
	print("NATIVE_DISTANT_FIXTURE ",JSON.stringify(report))
	quit(0)
