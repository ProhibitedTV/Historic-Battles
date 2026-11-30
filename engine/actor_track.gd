extends Node3D
## Approved rigged actor with reusable authored animation; use for close shots.
@export var player: AnimationPlayer
@export var clip: StringName
@export var rate := 1.0
@export var offset_seconds := 0.0
func _ready() -> void:
	if player == null or not player.has_animation(clip):
		push_error("Missing approved animation clip")
		get_tree().quit(1)
		return
	player.play(clip, -1.0, rate)
	var length := player.get_animation(clip).length
	if length > 0.0:
		player.seek(fmod(maxf(offset_seconds, 0.0), length), true)
