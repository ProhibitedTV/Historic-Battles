extends RefCounted
## Instance-level proportions only. Sealed tree mesh/material data stays unchanged.
static func pose(angle: float, factor: float, seed_value: int, index: int, minimum: float, maximum: float) -> Basis:
	var rng := RandomNumberGenerator.new()
	rng.seed=seed_value+104729*(index+1)
	# Draw from a separate stream; never perturb the accepted terrain placements.
	var habit := rng.randf()
	var wide := lerpf(0.80,1.20,habit)
	var tall := lerpf(1.12,0.88,habit)
	var asymmetry := rng.randf_range(0.91,1.09)
	var proportions := Vector3(clampf(factor*wide*asymmetry,minimum,maximum),clampf(factor*tall,minimum,maximum),clampf(factor*wide/asymmetry,minimum,maximum))
	return Basis(Vector3.UP,angle)*Basis.from_scale(proportions)

static func aspect(basis: Basis) -> float:
	return (basis.x.length()+basis.z.length())/(2.0*basis.y.length())
