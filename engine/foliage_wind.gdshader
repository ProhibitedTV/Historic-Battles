shader_type spatial;
render_mode cull_disabled, diffuse_burley;
#include "res://historical_gust.gdshaderinc"
uniform float wind_seconds = 0.0;
uniform bool historical_gust_enabled = false;
uniform float historical_wetness : hint_range(0.0,1.0) = 0.0;
uniform float seasonal_transition : hint_range(0.0,1.0) = 0.0;
uniform float wind_strength : hint_range(0.0,0.3) = 0.045;
uniform float midrib_width : hint_range(0.001,0.05) = 0.012;
uniform float lateral_veins = 7.0;
uniform float transmission_strength : hint_range(0.0,1.0) = 0.36;
varying float variation;
void vertex() {
    vec3 world = (MODEL_MATRIX * vec4(VERTEX,1.0)).xyz;
    float phase = wind_seconds * 1.9 + world.x * 0.29 + world.z * 0.21;
    float height_weight = clamp(VERTEX.y / 9.0,0.0,1.0);
    float gust=1.0+historical_wetness*(0.42*sin(wind_seconds*0.84+world.x*0.08+world.z*0.06)+0.19*sin(wind_seconds*2.7+world.z*0.13));
    VERTEX.x += wind_strength * gust * height_weight * sin(phase);
    VERTEX.z += wind_strength * gust * 0.45 * height_weight * cos(phase * 0.83);
    if (historical_gust_enabled) {
        // Trees have rotated instance bases; transform the shared world wind
        // into local space, adding directional bend to the local flutter.
        vec2 wind=historical_wind_velocity(wind_seconds);
        vec3 bend=vec3(wind.x,0.0,wind.y)*wind_strength*height_weight*.8;
        VERTEX+=inverse(mat3(MODEL_MATRIX))*bend;
    }
    variation = 0.91 + 0.09 * sin(world.x * 0.7 + world.z * 0.4);
}
void fragment() {
    // Leaf-local UVs describe the modeled midrib and blade, not a photographed species.
    float across = abs(UV.x-0.5);
    float aa = max(fwidth(UV.x),0.001);
    float midrib = 1.0-smoothstep(midrib_width,midrib_width+aa,across);
    float coord = UV.y*lateral_veins-across*3.2;
    float dist = abs(fract(coord+0.5)-0.5);
    float vein_aa = max(fwidth(coord),0.002);
    float veins = (1.0-smoothstep(0.018,0.018+vein_aa,dist))*smoothstep(0.015,0.09,across);
    // Fade high-frequency veins as they become subpixel instead of introducing shimmer.
    veins *= 1.0-smoothstep(0.08,0.4,vein_aa);
    midrib *= 1.0-smoothstep(0.06,0.25,aa);
    float edge = smoothstep(0.27,0.5,across);
    float pigment = mix(1.0,0.86,edge);
    vec3 base = COLOR.rgb * variation * pigment;
    vec3 vein_color = base * vec3(1.22,1.12,0.83);
    ALBEDO = mix(base,vein_color,clamp(midrib*0.67+veins*0.42,0.0,1.0));
    float transition=seasonal_transition*smoothstep(0.92,1.0,variation);
    ALBEDO=mix(ALBEDO,ALBEDO*vec3(1.35,0.83,0.53),transition);
    ALBEDO*=mix(1.0,0.78,historical_wetness);
    ROUGHNESS = mix(clamp(0.77+edge*0.10+midrib*0.08,0.0,1.0),0.42,historical_wetness*0.8);
    SPECULAR = 0.27;
    // Thicker veins transmit less light. This is an artistic thin-leaf approximation.
    BACKLIGHT = vec3(0.13,0.22,0.065)*transmission_strength*(1.0-0.62*midrib-0.22*veins);
}
