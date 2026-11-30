shader_type spatial;
render_mode diffuse_burley;
uniform sampler2D base_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_map : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D roughness_map : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float tile_scale = 1.0;
void fragment() {
	vec2 uv = UV * tile_scale;
	ALBEDO = texture(base_color, uv).rgb;
	NORMAL_MAP = texture(normal_map, uv).rgb;
	ROUGHNESS = texture(roughness_map, uv).r;
	METALLIC = 0.0;
}
