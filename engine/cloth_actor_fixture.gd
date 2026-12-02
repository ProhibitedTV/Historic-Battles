extends SceneTree
const Actor=preload("res://cloth_actor.gd")
func _initialize() -> void:
	call_deferred("run")
func run() -> void:
	var args:=OS.get_cmdline_user_args()
	if args.size()!=2:
		quit(1)
		return
	var meta=JSON.parse_string(FileAccess.get_file_as_string(args[0].path_join("cloth.json")))
	var witness_path:=args[0].path_join("actor-samples.json")
	if FileAccess.get_sha256(witness_path)!=meta.get("actor_samples_sha256"):
		push_error("Actor witness digest mismatch")
		quit(1)
		return
	var witness=JSON.parse_string(FileAccess.get_file_as_string(witness_path))
	var actor:=Actor.new()
	root.add_child(actor)
	if not actor.configure(args[0],args[1]):
		push_error("Actor and cloth could not bind")
		quit(1)
		return
	var rigs:=actor.actor.find_children("*","Skeleton3D",true,false)
	if rigs.size()!=1 or witness["joints_godot_m"].size()!=actor.cache.frame_count:
		quit(1)
		return
	var rig:Skeleton3D=rigs[0]
	var peak:=0.0
	for i in range(actor.cache.frame_count):
		if not actor.set_frame(i):
			quit(1)
			return
		var arrays:=actor.cloth.mesh.surface_get_arrays(0)
		if arrays[Mesh.ARRAY_TANGENT].size()!=actor.cache.vertex_count*4:
			push_error("Missing deformed tangent basis")
			quit(1)
			return
		var tangents:PackedFloat32Array=arrays[Mesh.ARRAY_TANGENT]
		var normals:PackedVector3Array=arrays[Mesh.ARRAY_NORMAL]
		for j in range(actor.cache.vertex_count):
			var tangent:=Vector3(tangents[j*4],tangents[j*4+1],tangents[j*4+2])
			if not tangent.is_finite() or absf(tangent.length()-1)>.01 or absf(tangent.dot(normals[j]))>.01 or absf(absf(tangents[j*4+3])-1)>.001:
				push_error("Invalid deformed tangent basis")
				quit(1)
				return
		for j in range(witness["bone_names"].size()):
			var id:=rig.find_bone(witness["bone_names"][j])
			if id<0:
				quit(1)
				return
			var values:Array=witness["joints_godot_m"][i][j]
			var expected:=Vector3(values[0],values[1],values[2])
			var actual:=actor.global_transform.affine_inverse()*rig.global_transform*rig.get_bone_global_pose(id).origin
			peak=maxf(peak,actual.distance_to(expected))
	if peak>.00005 or actor.set_frame(-1) or actor.set_frame(actor.cache.frame_count):
		push_error("Exact actor/cache clock mismatch: "+str(peak))
		quit(1)
		return
	print("NATIVE_CLOTH_ACTOR ",JSON.stringify({"frames":actor.cache.frame_count,"joints":163,"maximum_joint_error_m":peak,"tangents":true,"publication_approved":false}))
	actor.queue_free()
	await process_frame
	quit(0)
