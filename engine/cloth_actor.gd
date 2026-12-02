extends Node3D
## An exact sampled foreground actor. The cinematic clock supplies integer frames.
## No interpolation of cloth, looping, source edits or asset approval.
const Cache=preload("res://cloth_cache.gd")
var cache=Cache.new()
var actor:Node3D
var player:AnimationPlayer
var cloth:MeshInstance3D
var animation:StringName
var material:Material
var actor_start_seconds:float

func configure(folder:String, source:String, textile:Material=null) -> bool:
	if actor!=null or not cache.load_cache(folder):
		push_error("Cloth actor: cache unavailable")
		return false
	var meta=JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("cloth.json")))
	if FileAccess.get_sha256(source)!=meta.get("actor_sha256"):
		push_error("Cloth actor: wrong source")
		return false
	var document:=GLTFDocument.new()
	var state:=GLTFState.new()
	if document.append_from_file(source,state)!=OK:
		push_error("Cloth actor: native import failed")
		return false
	actor=document.generate_scene(state)
	if actor==null:return false
	add_child(actor)
	var players:=actor.find_children("*","AnimationPlayer",true,false)
	if players.size()!=1:
		push_error("Cloth actor: player inventory "+str(players.size()))
		return false
	player=players[0]
	var clips:Array[StringName]=[]
	for name in player.get_animation_list():
		if name!="RESET":clips.append(name)
	if clips.size()!=1:
		push_error("Cloth actor: clip inventory "+str(clips))
		return false
	animation=clips[0]
	actor_start_seconds=float(meta.get("actor_start_seconds",-1))
	var end_seconds:float=float(meta.get("actor_end_seconds",-1))
	if not is_finite(actor_start_seconds) or not is_finite(end_seconds) or actor_start_seconds<0 or absf(end_seconds-actor_start_seconds-float(cache.frame_count-1)/cache.fps)>.0001 or absf(player.get_animation(animation).length-end_seconds)>.0001:
		push_error("Cloth actor: duration "+str(player.get_animation(animation).length)+" expected "+str(float(cache.frame_count-1)/cache.fps))
		return false
	player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	player.get_animation(animation).loop_mode=Animation.LOOP_NONE
	player.play(animation)
	cloth=MeshInstance3D.new()
	add_child(cloth)
	material=textile
	return set_frame(0)

func set_frame(index:int) -> bool:
	if player==null or cloth==null or index<0 or index>=cache.frame_count:return false
	var mesh=cache.mesh_at(index,material)
	if mesh==null:return false
	player.seek(actor_start_seconds+float(index)/cache.fps,true)
	player.advance(0)
	cloth.mesh=mesh
	return true
