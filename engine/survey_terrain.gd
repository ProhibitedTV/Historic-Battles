extends Node3D
## Imported surveyed tiles are already in one local metre-coordinate frame.
@export var terrain_tiles: Array[Mesh] = []
@export var ground_material: Material
@export var require_layered_surface := false

func _ready() -> void:
	if terrain_tiles.is_empty() or ground_material == null:
		push_error("Survey terrain requires catalogued meshes and reviewed ground material")
		get_tree().quit(1)
		return
	if require_layered_surface:
		var layered := ground_material as ShaderMaterial
		if layered == null or layered.shader == null or layered.shader.resource_path != "res://survey_ground.gdshader":
			push_error("Missing mandatory layered survey shader")
			get_tree().quit(1)
			return
		var maps: Array[String] = []
		for uniform_name in ["base_color","normal_map","roughness_map","height_map"]:
			var texture = layered.get_shader_parameter(uniform_name)
			if not texture is Texture2D:
				push_error("Missing ground shader texture: "+uniform_name)
				get_tree().quit(1)
				return
			maps.append(uniform_name)
		# Godot returns null for unassigned shader parameters even when the
		# shader declares a default. Require explicit values in the scene.
		for parameter in ["macro_scale","secondary_scale","moss_strength","microdetail_strength"]:
			var value = layered.get_shader_parameter(parameter)
			if not value is float and not value is int:
				push_error("Missing explicit ground parameter: "+parameter)
				get_tree().quit(1)
				return
		if layered.get_shader_parameter("photographic_litter")==true:
			var extra: Array[String]=[]
			for name in ["litter_color","litter_normal","litter_roughness","litter_height"]:
				var tex = layered.get_shader_parameter(name)
				if not tex is Texture2D or tex.get_width()<256 or tex.get_height()<256:
					push_error("Incomplete alternate photographic ground")
					get_tree().quit(1)
					return
				extra.append(name)
			print("NATIVE_PHOTOGRAPHIC_GROUND ",JSON.stringify({"maps":extra,"tiles":terrain_tiles.size()}))
		print("NATIVE_LAYERED_GROUND ",JSON.stringify({"shader":"survey_ground.gdshader","maps":maps,"macro_scale":layered.get_shader_parameter("macro_scale"),"secondary_scale":layered.get_shader_parameter("secondary_scale"),"moss_strength":layered.get_shader_parameter("moss_strength"),"microdetail_strength":layered.get_shader_parameter("microdetail_strength"),"tiles":terrain_tiles.size(),"geometry_displaced":false}))
	for tile in terrain_tiles:
		if tile == null:
			push_error("Missing terrain tile")
			get_tree().quit(1)
			return
		var instance := MeshInstance3D.new()
		instance.mesh = tile
		instance.material_override = ground_material
		add_child(instance)
