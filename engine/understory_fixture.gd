extends SceneTree
func _initialize() -> void:
	call_deferred("exercise")
func exercise() -> void:
	var surface = preload("res://survey_surface.gd").new()
	root.add_child(surface)
	surface.x0=0.5
	surface.z0=0.5
	surface.rows=129
	surface.cols=129
	surface.elevation_origin=100.0
	for z in range(129):
		for x in range(129):
			surface.heights.append(100.0+float(x)*0.06+float(z)*0.035+0.12*sin(float(x)*0.21)*cos(float(z)*0.19))
	var under = preload("res://woodland_understory.gd").new()
	root.add_child(under)
	var report: Dictionary=under.populate(surface,308)
	if report.get("counts")!=[4200,720,160,4200] or report.get("grounded_roots")!=5080 or report.get("aligned_leaf_litter")!=4200 or report.get("max_leaf_gap_m",1)>0.091:
		push_error("Understory native fixture failed")
		quit(1)
		return
	print("NATIVE_UNDERSTORY_FIXTURE ",JSON.stringify(report))
	quit(0)
