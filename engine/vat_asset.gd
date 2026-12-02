extends RefCounted
## Load a verified model-local fixed-topology asset without image-import color conversion.
static func load_asset(root: String, woodland_palette: bool = false) -> Dictionary:
	var metadata = JSON.parse_string(FileAccess.get_file_as_string(root+"/vat.json"))
	var source = JSON.parse_string(FileAccess.get_file_as_string(root+"/mesh.json"))
	if not metadata is Dictionary or not source is Dictionary:return {}
	var width: int = metadata["width"]
	var height: int = metadata["height"]
	if width<3 or height<1 or metadata["format"]!="rgba32f-le":return {}
	for filename: String in metadata["files"]:
		if FileAccess.get_sha256(root+"/"+filename)!=metadata["files"][filename]:return {}
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var addresses := PackedVector2Array()
	var uvs := PackedVector2Array()
	var colors := PackedColorArray()
	if source.has("uvs") and source["uvs"].size()!=width:return {}
	if source.has("colors") and source["colors"].size()!=width:return {}
	var indices := PackedInt32Array()
	for i in range(width):
		var p: Array = source["vertices"][i]
		var n: Array = source["normals"][i]
		vertices.append(Vector3(p[0],p[1],p[2]))
		normals.append(Vector3(n[0],n[1],n[2]))
		var material_class := 0.5
		if woodland_palette:
			if not source.has("colors"):return {}
			var c: Array = source["colors"][i]
			# Exact recovered source uses .8 gray for body and .38/.35/.30 for cloth.
			if absf(float(c[0])-.8)<.001 and absf(float(c[1])-.8)<.001 and absf(float(c[2])-.8)<.001:material_class=.75
			elif absf(float(c[0])-.38)<.001 and absf(float(c[1])-.35)<.001 and absf(float(c[2])-.30)<.001:material_class=.25
			else:return {}
		addresses.append(Vector2((float(i)+0.5)/float(width),material_class))
		if source.has("uvs"):
			var uv: Array = source["uvs"][i]
			uvs.append(Vector2(uv[0],uv[1]))
		if source.has("colors"):
			var color: Array = source["colors"][i]
			colors.append(Color(color[0],color[1],color[2],color[3]))
	for i in source["indices"]:indices.append(int(i))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV2] = addresses
	if not uvs.is_empty():arrays[Mesh.ARRAY_TEX_UV] = uvs
	if not colors.is_empty():arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	var material := ShaderMaterial.new()
	material.shader = preload("res://ambient_vat.gdshader")
	for entry in [["positions.rgba32f","position_data"],["normals.rgba32f","normal_data"]]:
		var data := FileAccess.get_file_as_bytes(root+"/"+entry[0])
		if data.size()!=width*height*16:return {}
		var image := Image.create_from_data(width,height,false,Image.FORMAT_RGBAF,data)
		var texture := ImageTexture.create_from_image(image)
		material.set_shader_parameter(entry[1],texture)
	if metadata.has("surface_maps"):
		if uvs.size()!=width:return {}
		var maps: Dictionary = metadata["surface_maps"]
		var dimensions: Array = maps["dimensions"]
		for entry in [["atlas-albedo.png","atlas_albedo"],["atlas-roughness.png","atlas_roughness"]]:
			var image := Image.new()
			if image.load(root+"/"+entry[0])!=OK:return {}
			if image.get_width()!=int(dimensions[0]) or image.get_height()!=int(dimensions[1]):return {}
			image.generate_mipmaps()
			if not image.has_mipmaps():return {}
			material.set_shader_parameter(entry[1],ImageTexture.create_from_image(image))
		material.set_shader_parameter("use_atlas",true)
		print("NATIVE_VAT_ATLAS ",JSON.stringify({"dimensions":dimensions,"maps":2,"mipmaps":true,"uv_vertices":uvs.size()}))
	material.set_shader_parameter("use_vertex_color",not colors.is_empty())
	material.set_shader_parameter("woodland_palette",woodland_palette)
	material.set_shader_parameter("sample_count",height)
	material.set_shader_parameter("vertex_count",width)
	material.set_shader_parameter("sample_fps",float(metadata["fps"]))
	return {"mesh":mesh,"material":material,"margin":float(metadata["max_displacement_m"]),"metadata":metadata}
