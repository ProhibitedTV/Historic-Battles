extends RefCounted
## Exact sampled deformation playback. Never interpolate an unaudited pose.
var vertex_count: int
var index_count: int
var frame_count: int
var fps: int
var indices := PackedInt32Array()
var uv := PackedVector2Array()
var data := PackedByteArray()
var frame_offset: int
var ready_ok := false

func load_cache(folder: String) -> bool:
	ready_ok=false
	var meta=JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("cloth.json")))
	var path:=folder.path_join("cloth.bin")
	if not meta is Dictionary or meta.get("schema")!=1 or meta.get("technical_pass")!=true or meta.get("settling_pass")!=true or meta.get("publication_approved")!=false:return false
	if not FileAccess.file_exists(path) or FileAccess.get_sha256(path)!=meta.get("binary_sha256"):return false
	data=FileAccess.get_file_as_bytes(path)
	if data.size()<20 or data.slice(0,4).get_string_from_ascii()!="HBC1":return false
	vertex_count=data.decode_u32(4)
	index_count=data.decode_u32(8)
	frame_count=data.decode_u32(12)
	fps=data.decode_u32(16)
	if vertex_count<=0 or vertex_count>100000 or index_count<=0 or index_count%3!=0 or index_count>600000 or frame_count<=0 or frame_count>600 or fps!=30:return false
	if frame_count!=int(meta.get("frames",-1)) or fps!=int(meta.get("fps",-1)):return false
	frame_offset=20+index_count*4+vertex_count*8
	if data.size()!=frame_offset+frame_count*vertex_count*24:return false
	indices.resize(index_count)
	for i in range(index_count):
		indices[i]=data.decode_u32(20+i*4)
		if indices[i]<0 or indices[i]>=vertex_count:return false
	uv.resize(vertex_count)
	for i in range(vertex_count):
		var offset:=20+index_count*4+i*8
		uv[i]=Vector2(data.decode_float(offset),data.decode_float(offset+4))
		if not uv[i].is_finite():return false
	ready_ok=true
	return true

func arrays_at(index: int) -> Array:
	if not ready_ok or index<0 or index>=frame_count:return []
	var vertices:=PackedVector3Array()
	var normals:=PackedVector3Array()
	vertices.resize(vertex_count)
	normals.resize(vertex_count)
	var offset:=frame_offset+index*vertex_count*24
	for i in range(vertex_count):
		var p:=offset+i*12
		var n:=p+vertex_count*12
		vertices[i]=Vector3(data.decode_float(p),data.decode_float(p+4),data.decode_float(p+8))
		normals[i]=Vector3(data.decode_float(n),data.decode_float(n+4),data.decode_float(n+8))
		if not vertices[i].is_finite() or not normals[i].is_finite() or absf(normals[i].length()-1.0)>.002:return []
	var arrays:= []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX]=vertices
	arrays[Mesh.ARRAY_NORMAL]=normals
	arrays[Mesh.ARRAY_TEX_UV]=uv
	arrays[Mesh.ARRAY_INDEX]=indices
	return arrays

func mesh_at(index: int, material: Material) -> ArrayMesh:
	var arrays:=arrays_at(index)
	if arrays.is_empty():return null
	var mesh:=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	# Preserve tangent-space textile response on the deformed frame.
	mesh.regen_normal_maps()
	if material!=null:mesh.surface_set_material(0,material)
	return mesh
