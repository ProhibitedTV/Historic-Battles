extends SceneTree
func _initialize() -> void:
	var grove = preload("res://grove_distribution.gd").new(308)
	var rng := RandomNumberGenerator.new()
	rng.seed=308
	var points: Array[Vector2]=[]
	for i in range(2200):
		if points.size()==177:break
		var point:=Vector2(rng.randf_range(2.56,125.44),rng.randf_range(2.56,125.44))
		if rng.randf()>grove.density(point):continue
		if point.distance_to(Geometry2D.get_closest_point_to_segment(point,Vector2(32,96),Vector2(96,71.68)))<7.0:continue
		var clear:=true
		for old in points:
			var separation: float=maxf(grove.spacing(point),grove.spacing(old))
			if point.distance_squared_to(old)<separation*separation:
				clear=false
				break
		if clear:points.append(point)
	var receipt: Dictionary=grove.summarize(points,Vector2.ZERO)
	print("NATIVE_GROVE_FIXTURE ",JSON.stringify(receipt))
	if points.size()!=177 or receipt.get("nearest_min_m",0)<2.65 or receipt.get("nearest_p90_m",0)-receipt.get("nearest_p10_m",0)<1:
		push_error("Organic grove distribution failed")
		quit(1)
		return
	quit()
