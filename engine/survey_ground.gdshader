shader_type spatial;
render_mode diffuse_burley;
uniform sampler2D base_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_map : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D roughness_map : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D height_map : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float macro_scale = 0.17;
uniform float secondary_scale = 0.47;
uniform float moss_strength = 0.72;
uniform float microdetail_strength = 0.55;
uniform bool photographic_litter = false;
uniform float historical_wetness : hint_range(0.0,1.0) = 0.0;
uniform sampler2D litter_color : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D litter_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D litter_roughness : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D litter_height : filter_linear_mipmap_anisotropic, repeat_enable;
varying vec2 ground_world;

float cell_hash(vec2 p) {
    return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);
}
float value_noise(vec2 p) {
    vec2 cell=floor(p);
    vec2 f=fract(p);
    f=f*f*(3.0-2.0*f);
    return mix(mix(cell_hash(cell),cell_hash(cell+vec2(1,0)),f.x),
               mix(cell_hash(cell+vec2(0,1)),cell_hash(cell+vec2(1,1)),f.x),f.y);
}
void vertex() {
    ground_world=(MODEL_MATRIX*vec4(VERTEX,1.0)).xz;
}
void fragment() {
    // Native OBJ UVs repeat every 2 metres. Both layers retain the same tangent axes.
    vec2 primary=UV;
    vec2 secondary=UV*secondary_scale+vec2(0.37,0.73);
    float patch=value_noise(ground_world*macro_scale);
    float wetness=value_noise(ground_world*0.071+vec2(13.0,41.0));
    float blend=smoothstep(0.18,0.82,patch)*0.48;
    vec3 color=mix(texture(base_color,primary).rgb,texture(base_color,secondary).rgb,blend);
    float relief=mix(texture(height_map,primary).r,texture(height_map,secondary).r,blend);
    vec3 n1=texture(normal_map,primary).rgb*2.0-1.0;
    vec3 n2=texture(normal_map,secondary).rgb*2.0-1.0;
    NORMAL_MAP=normalize(mix(n1,n2,blend))*0.5+0.5;
    NORMAL_MAP_DEPTH=0.9;
    ALBEDO=color*mix(0.82,1.10,patch)*mix(1.0,0.79,wetness*wetness)*mix(0.92,1.08,relief);
    ROUGHNESS=clamp(mix(texture(roughness_map,primary).r,texture(roughness_map,secondary).r,blend)-0.13*wetness*wetness,0.52,1.0);
    // Dark damp soil and broken moss mats. Scale-separated organic noise
    // changes material only; measured survey triangles and contact remain intact.
    float clump=value_noise(ground_world*1.7)+0.35*value_noise(ground_world*5.8);
    float mottling=value_noise(ground_world*19.0);
    float moss=smoothstep(0.68,1.13,clump)*smoothstep(0.29,0.72,wetness)*moss_strength;
    vec3 moss_pigment=mix(vec3(0.065,0.085,0.028),vec3(0.19,0.23,0.08),mottling);
    ALBEDO=mix(ALBEDO,moss_pigment*mix(0.68,1.18,relief),moss);
    ROUGHNESS=mix(ROUGHNESS,0.94,moss);
    NORMAL_MAP_DEPTH=mix(0.9,1.15,moss);
    // A third, fine-scale photographic layer; retain actual PBR maps.
    vec2 fine_uv=UV*5.1+vec2(0.13,0.61);
    float fine_height=texture(height_map,fine_uv).r;
    vec3 fine_normal=texture(normal_map,fine_uv).rgb*2.0-1.0;
    float micro=microdetail_strength*(1.0-moss*0.45);
    NORMAL_MAP=normalize(mix(NORMAL_MAP*2.0-1.0,fine_normal,micro*0.45))*0.5+0.5;
    ALBEDO*=mix(0.84,1.16,mix(0.5,fine_height,micro));
    ROUGHNESS=clamp(ROUGHNESS+micro*(texture(roughness_map,fine_uv).r-0.5)*0.18,0.52,1.0);
    if (photographic_litter) {
        // Broad patches rather than uniformly replacing the existing scan.
        vec2 litter_uv=UV*0.67+vec2(0.31,0.19);
        float litter_relief=texture(litter_height,litter_uv).r;
        float coverage=smoothstep(0.25,0.78,value_noise(ground_world*0.31)+0.18*(litter_relief-0.5));
        ALBEDO=mix(ALBEDO,texture(litter_color,litter_uv).rgb,coverage);
        NORMAL_MAP=normalize(mix(NORMAL_MAP*2.0-1.0,texture(litter_normal,litter_uv).rgb*2.0-1.0,coverage))*0.5+0.5;
        ROUGHNESS=mix(ROUGHNESS,texture(litter_roughness,litter_uv).r,coverage);
    }
    // Exposed mineral soil darkens non-uniformly; retain actual scan relief.
    float mud=historical_wetness*smoothstep(.35,.80,wetness)*(1.0-moss);
    ALBEDO=mix(ALBEDO,ALBEDO*vec3(.72,.65,.55),mud*.62);
    ROUGHNESS=mix(ROUGHNESS,.44,mud*.55);
    float rain_film=historical_wetness*mix(0.45,0.95,wetness);
    ALBEDO*=mix(1.0,0.63,rain_film);
    ROUGHNESS=mix(ROUGHNESS,0.30,rain_film*0.8);
    NORMAL_MAP_DEPTH*=mix(1.0,0.83,rain_film);
    METALLIC=0.0;
}
