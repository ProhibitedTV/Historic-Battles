extends RefCounted
## Illustrative density field; no historical ecology claim.
var noise := FastNoiseLite.new()
var detail := FastNoiseLite.new()
func _init(seed_value: int) -> void:
	noise.seed=seed_value+742
	noise.frequency=0.037
	noise.fractal_octaves=2
	detail.seed=seed_value+193
	detail.frequency=0.13
	detail.fractal_octaves=2
func density(point: Vector2) -> float:
	return clampf(.52+.67*noise.get_noise_2d(point.x,point.y)+.18*detail.get_noise_2d(point.x,point.y),.08,.98)
func spacing(point: Vector2) -> float:
	return lerpf(6.1,2.65,density(point))
func summarize(points: Array[Vector2],origin: Vector2) -> Dictionary:
	var nearest: Array[float]=[]
	var cells := {}
	var density_sum := 0.0
	for i in range(points.size()):
		var p := points[i]
		var distance := INF
		for j in range(points.size()):
			if i!=j:distance=minf(distance,p.distance_to(points[j]))
		nearest.append(distance)
		var key := Vector2i(floori((p.x-origin.x)/16),floori((p.y-origin.y)/16))
		cells[key]=int(cells.get(key,0))+1
		density_sum+=density(p)
	nearest.sort()
	var n := nearest.size()
	if n<2:return {}
	var histogram: Array[int]=[]
	for value in cells.values():histogram.append(value)
	histogram.sort()
	return {"policy":"multiscale-grove-spacing-v1","instances":n,"nearest_min_m":nearest[0],"nearest_p10_m":nearest[floori((n-1)*.10)],"nearest_p90_m":nearest[floori((n-1)*.90)],"occupied_16m_cells":cells.size(),"maximum_cell_instances":histogram[-1],"mean_density":density_sum/n,"camera_corridor_m":7.0}
