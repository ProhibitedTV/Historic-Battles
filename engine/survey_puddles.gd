extends Node3D
var water_material: ShaderMaterial
## Small, shallow water candidates only in sampled closed depressions.
func populate(surface: Node) -> Dictionary:
	var count := 0
	var minimum := INF
	water_material=ShaderMaterial.new()
	water_material.shader=preload("res://historical_puddle.gdshader")
	for iz in range(2,surface.rows-2,2):
		for ix in range(2,surface.cols-2,2):
			if count>=48:break
			var x: float=surface.x0+ix
			var z: float=surface.z0+iz
			var center: float=surface.elevation_at(x,z)
			if not is_finite(center):continue
			var radius := .72
			var rim := INF
			var valid := true
			for j in range(16):
				var angle := TAU*float(j)/16.0
				var h: float=surface.elevation_at(x+cos(angle)*radius,z+sin(angle)*radius)
				if not is_finite(h):valid=false
				rim=minf(rim,h)
			if not valid or rim-center<.025:continue
			var level := minf(center+.045,rim-.005)
			var st := SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			for j in range(16):
				var a := TAU*float(j)/16.0
				var b := TAU*float(j+1)/16.0
				for point in [Vector3(0,0,0),Vector3(cos(a)*radius,0,sin(a)*radius),Vector3(cos(b)*radius,0,sin(b)*radius)]:
					st.set_normal(Vector3.UP)
					st.add_vertex(point)
			var mesh := MeshInstance3D.new()
			mesh.mesh=st.commit()
			mesh.material_override=water_material
			mesh.position=Vector3(x,level,z)
			mesh.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(mesh)
			count+=1
			minimum=minf(minimum,rim-level)
		if count>=48:break
	return {"count":count,"rim_samples":count*16,"minimum_rim_clearance_m":minimum if count>0 else 0.0}

func advance(seconds: float) -> void:
	if water_material!=null:water_material.set_shader_parameter("rain_seconds",seconds)
