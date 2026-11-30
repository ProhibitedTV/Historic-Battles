extends Node3D
## Survey study, not a historical reconstruction. No procedural elevation.
@export var reviewed_tree_meshes: Array[Mesh] = []
@export var placement_mask: Texture2D
@export var seed_value := 308
@export var candidate_tree_count := 100
@onready var surface = $Surface
@onready var camera: Camera3D = $Camera
var elapsed := 0.0
var seconds := 1.0

func _ready() -> void:
	if not surface.load_surface():
		fail("Native survey surface load failed")
		return
	seconds = maxf(float(get_meta("shot_seconds",1.0)),0.001)
	if not reviewed_tree_meshes.is_empty():
		if placement_mask == null:
			fail("Vegetation requires an explicit ecological mask")
			return
		scatter()
	pose(0.0)

func scatter() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var mask := placement_mask.get_image()
	if mask == null or mask.is_empty():
		fail("Invalid ecological mask")
		return
	for i in range(candidate_tree_count):
		var u := rng.randf_range(0.02,0.98)
		var v := rng.randf_range(0.02,0.98)
		var pixel := mask.get_pixel(int(u*(mask.get_width()-1)),int(v*(mask.get_height()-1)))
		if rng.randf() > pixel.r: continue
		var x: float = surface.x0+u*(surface.cols-1)
		var z: float = surface.z0+v*(surface.rows-1)
		var h: float = surface.elevation_at(x,z)
		var slope: float = surface.slope_at(x,z)
		if not is_finite(h) or not is_finite(slope) or slope>28.0: continue
		var tree := MeshInstance3D.new()
		tree.mesh = reviewed_tree_meshes[i%reviewed_tree_meshes.size()]
		tree.position = Vector3(x,h,z)
		tree.rotation.y = rng.randf_range(0,TAU)
		tree.scale = Vector3.ONE*rng.randf_range(0.9,1.1)
		add_child(tree)

func pose(t: float) -> void:
	var x: float = surface.x0 + lerpf(0.25,0.75,t)*(surface.cols-1)
	var z: float = surface.z0 + lerpf(0.75,0.56,t)*(surface.rows-1)
	var tx: float = surface.x0+0.55*(surface.cols-1)
	var tz: float = surface.z0+0.22*(surface.rows-1)
	var h: float = surface.elevation_at(x,z)
	var th: float = surface.elevation_at(tx,tz)
	if not is_finite(h) or not is_finite(th):
		fail("Camera exceeds surveyed coverage")
		return
	camera.position = Vector3(x,h+8.0,z)
	camera.look_at(Vector3(tx,th+1.0,tz))
	if elapsed == 0.0:
		print("SURVEY_CAMERA_GROUND_CLEARANCE ",camera.position.y-h)

func _process(delta: float) -> void:
	elapsed += delta
	pose(smoothstep(0.0,1.0,clampf(elapsed/seconds,0.0,1.0)))

func fail(message: String) -> void:
	push_error(message)
	set_process(false)
	get_tree().quit(1)
