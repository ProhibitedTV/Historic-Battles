shader_type spatial;
render_mode cull_disabled, diffuse_burley;
uniform float wind_seconds = 0.0;
uniform float wind_strength : hint_range(0.0,0.3) = 0.095;
varying float variation;
void vertex() {
    vec3 world = (MODEL_MATRIX * vec4(VERTEX,1.0)).xyz;
    float phase = wind_seconds * 1.9 + world.x * 0.29 + world.z * 0.21;
    float height_weight = clamp(VERTEX.y / 9.0,0.0,1.0);
    // Small displacement, continuous in world coordinates to keep each leaf intact.
    VERTEX.x += wind_strength * height_weight * sin(phase);
    VERTEX.z += wind_strength * 0.45 * height_weight * cos(phase * 0.83);
    variation = 0.91 + 0.09 * sin(world.x * 0.7 + world.z * 0.4);
}
void fragment() {
    ALBEDO = COLOR.rgb * variation;
    ROUGHNESS = 0.85;
    BACKLIGHT = vec3(0.13,0.22,0.065);
}
