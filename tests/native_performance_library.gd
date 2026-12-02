extends SceneTree
## Independent native playback verification of the exported performance library.
func _initialize() -> void:
	call_deferred("test")

func fail(message: String) -> void:
	push_error(message)
	quit(1)

func test() -> void:
	var clips := {"QuietBreathing": 4.8, "AttentiveGlance": 5.6, "QuietListening": 6.4}
	for clip in clips:
		var packed := load("res://" + clip + ".glb") as PackedScene
		if packed == null:
			fail("Missing performance " + clip)
			return
		var actor := packed.instantiate()
		root.add_child(actor)
		var skeletons := actor.find_children("*", "Skeleton3D", true, false)
		var players := actor.find_children("*", "AnimationPlayer", true, false)
		if skeletons.size() != 1 or players.size() != 1:
			fail("Unexpected imported performance rig")
			return
		var skeleton := skeletons[0] as Skeleton3D
		var player := players[0] as AnimationPlayer
		var chosen := ""
		for name in player.get_animation_list():
			if String(name).contains(clip):
				chosen = String(name)
		if chosen.is_empty() or skeleton.get_bone_count() < 163:
			fail("Missing authored action or changed skeleton: " + clip)
			return
		var animation := player.get_animation(chosen)
		if absf(animation.length - float(clips[clip])) > 0.08:
			fail("Wrong native duration: " + clip)
			return
		player.play(chosen)
		player.seek(0.0, true)
		skeleton.force_update_all_bone_transforms()
		var start: Array[Transform3D] = []
		for i in range(skeleton.get_bone_count()):
			start.append(skeleton.get_bone_pose(i))
		var moved := 0
		for fraction in [0.25, 0.5, 0.75]:
			player.seek(animation.length * fraction, true)
			skeleton.force_update_all_bone_transforms()
			var count := 0
			for i in range(skeleton.get_bone_count()):
				if not start[i].is_equal_approx(skeleton.get_bone_pose(i)):
					count += 1
			moved = maxi(moved, count)
		if moved < 2:
			fail("Native performance lacks multi-bone motion: " + clip)
			return
		player.seek(animation.length, true)
		skeleton.force_update_all_bone_transforms()
		for i in range(skeleton.get_bone_count()):
			if not start[i].is_equal_approx(skeleton.get_bone_pose(i)):
				fail("Native loop closure failed: " + clip)
				return
		print("NATIVE_PERFORMANCE_PASS ", clip, " duration=", animation.length, " moved=", moved)
		actor.queue_free()
		await process_frame
	quit(0)
