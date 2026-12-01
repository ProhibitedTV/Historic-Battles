extends Node3D
## A neutral studio test, never a historical identity or approved costume.
@export var actor_scene: PackedScene
@export var cloth_texture: Texture2D
var player: AnimationPlayer
var clip := ""
var elapsed := 0.0
func _ready() -> void:
	var actor := actor_scene.instantiate()
	add_child(actor)
	var bound := 0
	for item in actor.find_children("*","MeshInstance3D",true,false):
		var mesh := item as MeshInstance3D
		for i in range(mesh.mesh.get_surface_count()):
			var original := mesh.mesh.surface_get_material(i)
			if original != null and original.resource_name.contains("Woven cloth"):
				var material := StandardMaterial3D.new()
				material.albedo_texture = cloth_texture
				material.roughness = 0.88
				material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
				mesh.set_surface_override_material(i,material)
				bound += 1
	if bound != 1:
		fail("Expected one explicit cloth material, got "+str(bound))
		return
	var players := actor.find_children("*","AnimationPlayer",true,false)
	if players.size()!=1:
		fail("Missing character animation player")
		return
	player = players[0] as AnimationPlayer
	for name in player.get_animation_list():
		if String(name).contains("NeutralArmStudy"): clip=String(name)
	if clip.is_empty():
		fail("Missing character study clip")
		return
	player.play(clip)
	player.pause()
	player.seek(0.0,true)
	print("CHARACTER_CLOTH_BOUND ",bound)
func _process(delta: float) -> void:
	if player == null or clip.is_empty():return
	elapsed += delta
	player.seek(minf(elapsed,player.get_animation(clip).length),true)
func fail(message: String) -> void:
	push_error(message)
	get_tree().quit(1)
