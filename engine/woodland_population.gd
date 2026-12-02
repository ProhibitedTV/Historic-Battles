extends Node3D
## Neutral human presence in one camera study; no recovered positions or military staging.
const TIERS = ["mid","distant"]
const COUNTS = [12,24]
const TRI_LIMITS = [1127,147]
var poses: Array = []
var batches: Array = []
var minima: Array[int] = [999,999]
var maxima: Array[float] = [0.0,0.0]
var samples := 0
var receipts: Array = []

func coverage(camera: Camera3D, feet: Vector3) -> float:
	var head := feet+Vector3(0,1.7,0)
	if camera.is_position_behind(feet) or camera.is_position_behind(head):return 0.0
	var rect := camera.get_viewport().get_visible_rect()
	var a := camera.unproject_position(feet)
	var b := camera.unproject_position(head)
	if not rect.has_point(a) or not rect.has_point(b):return 0.0
	return absf(a.y-b.y)/rect.size.y

# Fit the actual stationary animated sole vertices to the triangular survey,
# not the ground at the actor origin. Keep both feet supported without tilt.
func fit_feet(surface: Node, base: Vector3, basis: Basis, feet: Array) -> Dictionary:
	var required: Array[float] = []
	var contact_heights: Array[float] = []
	for foot: Array in feet:
		var foot_max := -INF
		for raw: Array in foot:
			var local := basis*Vector3(float(raw[0]),float(raw[1]),float(raw[2]))
			var ground: float=surface.elevation_at(base.x+local.x,base.z+local.z)
			if not is_finite(ground):return {}
			var root := ground-local.y
			required.append(root)
			foot_max=maxf(foot_max,root)
		contact_heights.append(foot_max)
	if contact_heights.size()!=2:return {}
	var root_y := maxf(contact_heights[0],contact_heights[1])
	var gap := maxf(root_y-contact_heights[0],root_y-contact_heights[1])
	if gap>.035:return {}
	var penetration := 0.0
	for root in required:penetration=maxf(penetration,root-root_y)
	return {"root_y":root_y,"gap":gap,"penetration":penetration}

func populate(surface: Node, camera: Camera3D, hero: Vector3, trees: Array[Vector2], seed: int) -> bool:
	var forward := -camera.global_transform.basis.z
	forward.y=0
	forward=forward.normalized()
	var right := Vector3(-forward.z,0,forward.x)
	var rng := RandomNumberGenerator.new()
	rng.seed=seed+7943
	var occupied: Array[Vector2]=[Vector2(hero.x,hero.z)]
	for tier in range(2):
		var asset: Dictionary=preload("res://vat_asset.gd").load_asset("res://population-"+TIERS[tier],true)
		if asset.is_empty():
			print("POPULATION_REJECTED asset ",TIERS[tier])
			return false
		var metadata: Dictionary=asset["metadata"]
		var triangles: int=int(metadata["triangles"])
		if triangles!=TRI_LIMITS[tier]:
			print("POPULATION_REJECTED triangles ",TIERS[tier])
			return false
		var mesh: Mesh=asset["mesh"]
		var support = JSON.parse_string(FileAccess.get_file_as_string("res://population-"+TIERS[tier]+"/sole-support.json"))
		if not support is Dictionary or support.get("stationary")!=true or int(support.get("samples",0))!=int(metadata["height"]):return false
		var feet: Array=support["feet"]
		if feet.size()!=2 or feet[0].size()<3 or feet[1].size()<3:return false
		var max_sole_gap := 0.0
		var max_sole_penetration := 0.0
		var transforms: Array[Transform3D]=[]
		var points: Array[Vector3]=[]
		var max_root_error := 0.0
		var tree_clearance := INF
		var rejects := {"terrain":0,"spacing":0,"tree":0,"framing":0,"sole":0}
		for attempt in range(12000):
			if transforms.size()==COUNTS[tier]:break
			var depth := rng.randf_range(14.0,34.0) if tier==0 else rng.randf_range(36.0,65.0)
			var sign_value := -1.0 if rng.randf()<.5 else 1.0
			var lateral := depth*rng.randf_range(.12,.50)*sign_value
			var pos := camera.global_position+forward*depth+right*lateral
			var point := Vector2(pos.x,pos.z)
			var h: float=surface.elevation_at(pos.x,pos.z)
			var slope: float=surface.slope_at(pos.x,pos.z)
			if not is_finite(h) or not is_finite(slope) or slope>12.0:
				rejects["terrain"]+=1
				continue
			var clear := true
			for prior in occupied:
				if point.distance_to(prior)<1.5:
					clear=false
					break
			if not clear:
				rejects["spacing"]+=1
				continue
			var nearest := INF
			for tree in trees:nearest=minf(nearest,point.distance_to(tree))
			if nearest<2.0:
				rejects["tree"]+=1
				continue
			pos.y=h
			var size := coverage(camera,pos)
			if size<(.06 if tier==0 else .025) or size>(.20 if tier==0 else .085):
				rejects["framing"]+=1
				continue
			var basis := Basis(Vector3.UP,rng.randf_range(-PI,PI))
			var fit := fit_feet(surface,pos,basis,feet)
			if fit.is_empty():
				rejects["sole"]+=1
				continue
			var fitted_y: float=fit["root_y"]
			var placement := Transform3D(basis,Vector3(pos.x,fitted_y,pos.z))
			max_sole_gap=maxf(max_sole_gap,float(fit["gap"]))
			max_sole_penetration=maxf(max_sole_penetration,float(fit["penetration"]))
			transforms.append(placement)
			points.append(pos)
			occupied.append(point)
			tree_clearance=minf(tree_clearance,nearest)
			max_root_error=maxf(max_root_error,absf(placement.origin.y-fitted_y))
		print("NATIVE_POPULATION_PLACEMENT ",JSON.stringify({"tier":TIERS[tier],"accepted":transforms.size(),"requested":COUNTS[tier],"rejects":rejects}))
		if transforms.size()!=COUNTS[tier] or max_root_error>.001:return false
		var batch = preload("res://spatial_vat_batch.gd").new()
		batch.body_mesh=mesh
		batch.ambient_material=asset["material"]
		batch.authored_transforms=transforms
		batch.animation_margin_m=float(asset["margin"])+.02
		batch.cell_m=16.0
		batch.seed_value=seed+tier*61
		add_child(batch)
		if not batch.ready_ok:return false
		# Use one scene clock for both background tiers; no update during warmup.
		batch.set_process(false)
		batches.append(batch)
		poses.append(points)
		var hash := HashingContext.new()
		hash.start(HashingContext.HASH_SHA256)
		hash.update(var_to_bytes(transforms))
		receipts.append({"tier":TIERS[tier],"count":transforms.size(),"triangles_per_mesh":triangles,"triangle_inventory":triangles*transforms.size(),"sole_samples":support["samples"],"sole_vertices":[feet[0].size(),feet[1].size()],"max_sole_gap_m":max_sole_gap,"max_sole_penetration_m":max_sole_penetration,"max_rest_root_error_m":max_root_error,"minimum_tree_root_distance_m":tree_clearance,"layout_sha256":hash.finish().hex_encode(),"vat_sha256":FileAccess.get_sha256("res://population-"+TIERS[tier]+"/vat.json")})
	return true

func advance(seconds: float,camera: Camera3D) -> void:
	samples+=1
	for tier in range(2):
		batches[tier].ambient_material.set_shader_parameter("film_seconds",seconds)
		var visible := 0
		for point: Vector3 in poses[tier]:
			var fraction := coverage(camera,point)
			if fraction>0.0:
				visible+=1
				maxima[tier]=maxf(maxima[tier],fraction)
		minima[tier]=mini(minima[tier],visible)

func witness() -> void:
	print("NATIVE_WOODLAND_POPULATION ",JSON.stringify({"tiers":receipts,"coverage_samples":samples,"minimum_in_frustum":minima,"maximum_height_fraction":maxima,"shared_film_clock":true,"foreground_actors":1,"rendered_primitives":Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),"draw_calls":Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),"video_memory_bytes":Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED),"historical_approved":false,"occlusion_verified":false}))
