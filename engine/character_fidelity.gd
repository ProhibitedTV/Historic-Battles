extends RefCounted
## Shot-level fidelity allocation for existing authored actor bounds.
## No placement generation, no historical inference, no automatic downgrade.
## Bounds must include animation, hair and garment envelopes.
const FULL_PX := 360.0
const SKINNED_PX := 100.0
const VAT_PX := 1.0

static func projected(camera: Camera3D, bounds: AABB, output: Vector2i) -> Dictionary:
	if output.x <= 0 or output.y <= 0 or bounds.size.x <= 0 or bounds.size.y <= 0 or bounds.size.z <= 0:
		return {"valid":false}
	var viewport := camera.get_viewport().get_visible_rect().size
	if viewport.x <= 0 or viewport.y <= 0:return {"valid":false}
	# Frustum rejection before projecting. Crossing near plane is treated
	# conservatively as full quality, never mistaken for a tiny distant actor.
	for plane: Plane in camera.get_frustum():
		var outside := true
		for i in range(8):
			if not plane.is_point_over(bounds.get_endpoint(i)):
				outside=false
				break
		if outside:return {"valid":true,"visible":false,"pixels":0.0}
	var lo := Vector2(INF,INF)
	var hi := Vector2(-INF,-INF)
	for i in range(8):
		var p := bounds.get_endpoint(i)
		if camera.is_position_behind(p):
			return {"valid":true,"visible":true,"pixels":float(maxi(output.x,output.y))}
		var q := camera.unproject_position(p)
		if not q.is_finite():return {"valid":false}
		q *= Vector2(output)/viewport
		lo=lo.min(q)
		hi=hi.max(q)
	# Measure the complete projected extent, not just the visible clipped
	# rectangle: an enormous close-up partially outside frame stays full.
	return {"valid":true,"visible":true,"pixels":maxf(hi.x-lo.x,hi.y-lo.y)}

static func tier(pixels: float, visible: bool) -> String:
	if not visible:return "offscreen"
	if pixels >= FULL_PX:return "full"
	if pixels >= SKINNED_PX:return "skinned"
	# Subpixel yet visible actors remain VAT, not silently discarded.
	return "vat"

static func allocate(records: Array, caps: Dictionary) -> Dictionary:
	# Each record includes the maximum projected pixels across the entire
	# authored shot AND explicit visibility/shadow/reflection consideration.
	var counts := {"full":0,"skinned":0,"vat":0,"offscreen":0}
	var assignments := {}
	for row in records:
		if not row is Dictionary:return {"valid":false,"reason":"invalid record"}
		var id: String=str(row.get("id",""))
		var pixels: float=float(row.get("peak_px",-1))
		if id.is_empty() or assignments.has(id) or not is_finite(pixels) or pixels<0:
			return {"valid":false,"reason":"invalid actor identity or projection"}
		if not row.has("visible") or not row.has("indirect_visible") or not row.has("hero"):
			return {"valid":false,"reason":"missing visibility policy"}
		var direct: bool=bool(row["visible"])
		var indirect: bool=bool(row["indirect_visible"])
		var chosen := tier(pixels,direct or indirect)
		# Indirect-only contributors require at least their authored tier,
		# and heroes cannot lose detail just because partially occluded.
		if indirect and not direct:
			var required: String=str(row.get("indirect_tier",""))
			if required not in ["full","skinned","vat"]:return {"valid":false,"reason":"missing indirect tier"}
			chosen=required
		if bool(row["hero"]) and (direct or indirect):chosen="full"
		assignments[id]=chosen
		counts[chosen]+=1
	var over := {}
	for name in ["full","skinned","vat"]:
		if not caps.has(name) or int(caps[name])<0:return {"valid":false,"reason":"missing resource cap"}
		if counts[name]>int(caps[name]):over[name]=counts[name]-int(caps[name])
	return {"valid":true,"within_budget":over.is_empty(),"over_budget":over,"counts":counts,
		"assignments":assignments,"publication_approved":false}
