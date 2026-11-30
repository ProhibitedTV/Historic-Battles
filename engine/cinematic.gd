extends Node3D
# Authored scene must own its camera, lighting and animations.
func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 3:
		fail("Expected scene path, duration and seed")
		return
	var scene_path := args[0]
	if not scene_path.begins_with("res://scenes/") or not scene_path.ends_with(".tscn"):
		fail("Invalid authored scene path")
		return
	seed(int(args[2]))
	var packed := load(scene_path) as PackedScene
	if packed == null:
		fail("Missing authored scene: " + scene_path)
		return
	var shot := packed.instantiate()
	shot.set_meta("shot_seconds", float(args[1]))
	shot.set_meta("shot_seed", int(args[2]))
	add_child(shot)
	if get_viewport().get_camera_3d() == null:
		fail("Authored shot lacks an active Camera3D")
		return
	if RenderingServer.get_current_rendering_method() != "forward_plus":
		fail("Cinematic profile requires Forward+; no renderer fallback")
func fail(message: String) -> void:
	push_error(message)
	get_tree().quit(1)
