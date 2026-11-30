extends Node3D
## Illustrative regional woodland candidate, not an exact historical site.
@export var terrain_extent := 64.0
@export var cells := 96
@export var tree_count := 145
@export var stand_seed := 308
@export var reviewed_tree_meshes: Array[Mesh] = []
@export var soil_material: Material
@export var allow_procedural_standin := false
var terrain_noise := FastNoiseLite.new()
var rng := RandomNumberGenerator.new()

func height_at(x: float, z: float) -> float:
	return terrain_noise.get_noise_2d(x, z) * 3.2 + terrain_noise.get_noise_2d(x * 3.0 + 80.0, z * 3.0) * 0.22

func _ready() -> void:
	if not allow_procedural_standin and (reviewed_tree_meshes.is_empty() or soil_material == null):
		push_error("Production woodland requires approved tree meshes and soil material")
		get_tree().quit(1)
		return
	rng.seed = stand_seed
	terrain_noise.seed = stand_seed
	terrain_noise.frequency = 0.043
	terrain_noise.fractal_octaves = 4
	build_terrain()
	build_stand()

func build_terrain() -> void:
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	for z in range(cells):
		for x in range(cells):
			var a := Vector2(x, z) / float(cells) * terrain_extent - Vector2.ONE * terrain_extent * 0.5
			var b := Vector2(x + 1, z + 1) / float(cells) * terrain_extent - Vector2.ONE * terrain_extent * 0.5
			for p in [a, Vector2(b.x, a.y), b, a, b, Vector2(a.x, b.y)]:
				var v: Vector2 = p
				surface.set_uv(v / 2.0)
				surface.add_vertex(Vector3(v.x, height_at(v.x, v.y), v.y))
	surface.generate_normals()
	surface.generate_tangents()
	var ground := MeshInstance3D.new()
	ground.mesh = surface.commit()
	if soil_material != null:
		ground.material_override = soil_material
	else:
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(0.19, 0.135, 0.078)
		mat.roughness = 0.92
		ground.material_override = mat
	add_child(ground)

func batch(mesh: Mesh, transforms: Array[Transform3D], colors: Array[Color], material: Material = null) -> void:
	if transforms.is_empty(): return
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = transforms.size()
	for i in range(transforms.size()):
		mm.set_instance_transform(i, transforms[i])
		mm.set_instance_color(i, colors[i])
	var instance := MultiMeshInstance3D.new()
	instance.multimesh = mm
	instance.material_override = material
	add_child(instance)

func material() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.roughness = 0.94
	return m

func branch_transform(a: Vector3, b: Vector3, radius: float) -> Transform3D:
	var axis := b - a
	var up := axis.normalized()
	var right := up.cross(Vector3.FORWARD).normalized()
	if right.length_squared() < 0.1: right = up.cross(Vector3.RIGHT).normalized()
	var forward := right.cross(up).normalized()
	return Transform3D(Basis(right * radius, up * axis.length(), forward * radius), (a + b) * 0.5)

func build_stand() -> void:
	var trunks: Array[Transform3D] = []
	var bark: Array[Color] = []
	var crowns: Array[Transform3D] = []
	var leaves: Array[Color] = []
	var imported: Array[Transform3D] = []
	var imported_colors: Array[Color] = []
	var accepted: Array[Vector2] = []
	for i in range(tree_count * 5):
		if accepted.size() >= tree_count: break
		var p := Vector2(rng.randf_range(-29.0,29.0),rng.randf_range(-29.0,29.0))
		# Preserve a natural open foreground for the camera, not a historical route.
		if absf(p.x) < 3.0 and p.y > -12.0: continue
		var crowded := false
		for old in accepted:
			if p.distance_squared_to(old) < 7.0:
				crowded = true
				break
		if crowded: continue
		accepted.append(p)
		var base := Vector3(p.x,height_at(p.x,p.y)-0.15,p.y)
		var h := rng.randf_range(6.5,13.0)
		var r := rng.randf_range(0.20,0.43)
		var lean := Vector3(rng.randf_range(-0.7,0.7),0,rng.randf_range(-0.7,0.7))
		if not reviewed_tree_meshes.is_empty():
			var factor := rng.randf_range(0.85,1.15)
			imported.append(Transform3D(Basis(Vector3.UP,rng.randf_range(0,TAU)).scaled(Vector3.ONE*factor),base))
			imported_colors.append(Color.WHITE)
			continue
		var tip := base + Vector3.UP * h + lean
		trunks.append(branch_transform(base,tip,r))
		bark.append(Color(0.25,0.19,0.13).lerp(Color(0.43,0.36,0.28),rng.randf()))
		for k in range(5):
			var angle := rng.randf_range(0,TAU)
			var reach := rng.randf_range(1.5,3.1)
			var fork := base + Vector3.UP * h * rng.randf_range(0.49,0.79)
			var end := fork + Vector3(cos(angle)*reach,h*rng.randf_range(0.15,0.30),sin(angle)*reach)
			trunks.append(branch_transform(fork,end,r*0.38))
			bark.append(bark[-1])
			for j in range(3):
				var center := end + Vector3(rng.randf_range(-1.2,1.2),rng.randf_range(0,1.5),rng.randf_range(-1.2,1.2))
				var scale := Vector3(rng.randf_range(1.0,2.2),rng.randf_range(0.65,1.4),rng.randf_range(1.0,2.2))
				crowns.append(Transform3D(Basis(Vector3.UP,angle).scaled(scale),center))
				leaves.append(Color(0.13,0.20,0.075).lerp(Color(0.34,0.38,0.12),rng.randf()))
	if not reviewed_tree_meshes.is_empty():
		# Each mesh represents a separately reviewed species/variant; distribute without duplication.
		for k in range(reviewed_tree_meshes.size()):
			var transforms: Array[Transform3D] = []
			var colors: Array[Color] = []
			for i in range(k,imported.size(),reviewed_tree_meshes.size()):
				transforms.append(imported[i])
				colors.append(imported_colors[i])
			batch(reviewed_tree_meshes[k],transforms,colors)
		return
	var cylinder := CylinderMesh.new()
	cylinder.top_radius = 0.45
	cylinder.bottom_radius = 1.0
	cylinder.height = 1.0
	cylinder.radial_segments = 9
	cylinder.rings = 2
	batch(cylinder,trunks,bark,material())
	var leaf := SphereMesh.new()
	leaf.radius = 1.0
	leaf.height = 2.0
	leaf.radial_segments = 9
	leaf.rings = 5
	batch(leaf,crowns,leaves,material())
