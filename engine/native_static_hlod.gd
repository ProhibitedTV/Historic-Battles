extends RefCounted
## Native HLOD for reviewed static decorative geometry. Not a character-quality override.
## Both representations must have an independently approved matching silhouette.
static func bind_detail_to_proxy(detail: GeometryInstance3D, proxy: GeometryInstance3D, distance_m: float, margin_m: float) -> bool:
	if detail == null or proxy == null or detail == proxy or not detail.is_inside_tree() or not proxy.is_inside_tree():
		return false
	if not is_finite(distance_m) or not is_finite(margin_m) or distance_m <= 0.0 or margin_m < 0.0 or margin_m >= distance_m:
		return false
	if detail.global_position.distance_to(proxy.global_position) > 0.001:
		return false
	if not detail.visibility_parent.is_empty() or not proxy.visibility_parent.is_empty():
		return false
	# The proxy owns the native visibility threshold. Detail inherits its dependency.
	# Hysteresis, not transparent fading: keep opaque geometry in the opaque path.
	proxy.visibility_range_begin = distance_m
	proxy.visibility_range_begin_margin = margin_m
	proxy.visibility_range_end = 0.0
	proxy.visibility_range_end_margin = 0.0
	proxy.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
	detail.visibility_range_begin = 0.0
	detail.visibility_range_end = 0.0
	detail.visibility_range_begin_margin = 0.0
	detail.visibility_range_end_margin = 0.0
	detail.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
	detail.visibility_parent = detail.get_path_to(proxy)
	return detail.get_node_or_null(detail.visibility_parent) == proxy
