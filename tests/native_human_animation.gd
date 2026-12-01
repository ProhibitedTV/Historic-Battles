extends SceneTree
## Verify that Godot imports and actually plays the Blender neutral technical rig clip.
func _initialize() -> void:
	call_deferred("test")

func test() -> void:
	var packed := load("res://candidate.glb") as PackedScene
	if packed == null:
		fail("Missing imported GLB")
		return
	var actor := packed.instantiate()
	root.add_child(actor)
	var skeletons := actor.find_children("*","Skeleton3D",true,false)
	var players := actor.find_children("*","AnimationPlayer",true,false)
	if skeletons.size()!=1 or players.is_empty():
		fail("Missing native skeleton or animation player")
		return
	var skeleton := skeletons[0] as Skeleton3D
	var player := players[0] as AnimationPlayer
	var chosen := ""
	for name in player.get_animation_list():
		if String(name).contains("NeutralArmStudy"): chosen=String(name)
	if chosen.is_empty():
		fail("Missing neutral study animation: "+str(player.get_animation_list()))
		return
	var animation := player.get_animation(chosen)
	if absf(animation.length-2.0)>0.08 or animation.get_track_count()<1:
		fail("Unexpected native animation duration or tracks")
		return
	player.play(chosen)
	player.seek(0.0,true)
	var before: Array[Transform3D] = []
	for i in range(skeleton.get_bone_count()):
		before.append(skeleton.get_bone_pose(i))
	player.seek(1.0,true)
	var moved := 0
	for i in range(skeleton.get_bone_count()):
		if not before[i].is_equal_approx(skeleton.get_bone_pose(i)): moved+=1
	if moved<1:
		fail("Native clip did not change any bone pose")
		return
	player.seek(animation.length,true)
	for i in range(skeleton.get_bone_count()):
		if not before[i].is_equal_approx(skeleton.get_bone_pose(i)):
			fail("Native animation did not return to rest")
			return
	print("NATIVE_GODOT_ANIMATION_PASS bones=",skeleton.get_bone_count()," moved=",moved," length=",animation.length)
	actor.queue_free()
	await process_frame
	quit(0)
func fail(message: String) -> void:
	push_error(message)
	quit(1)
