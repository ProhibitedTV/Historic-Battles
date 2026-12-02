shader_type spatial;
render_mode cull_disabled, diffuse_burley;
uniform sampler2D position_data : filter_nearest, repeat_disable;
uniform sampler2D normal_data : filter_nearest, repeat_disable;
uniform int sample_count = 1;
uniform int vertex_count = 1;
uniform float sample_fps = 30.0;
uniform float film_seconds = 0.0;
uniform vec4 surface_color : source_color = vec4(0.56,0.38,0.23,1.0);
uniform bool use_vertex_color = false;
uniform bool use_atlas = false;
uniform bool woodland_palette = false;
varying float material_class;
uniform sampler2D atlas_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D atlas_roughness : filter_linear_mipmap_anisotropic, repeat_disable;
varying float shade;
varying vec3 authored_color;
void vertex() {
    int index = clamp(int(floor(UV2.x * float(vertex_count))),0,vertex_count-1);
    float sample_pos = mod(film_seconds * sample_fps * INSTANCE_CUSTOM.g + INSTANCE_CUSTOM.r * float(sample_count),float(sample_count));
    int a = int(floor(sample_pos));
    int b = (a+1)%sample_count;
    float t = fract(sample_pos);
    vec3 pa = texelFetch(position_data,ivec2(index,a),0).xyz;
    vec3 pb = texelFetch(position_data,ivec2(index,b),0).xyz;
    vec3 na = texelFetch(normal_data,ivec2(index,a),0).xyz;
    vec3 nb = texelFetch(normal_data,ivec2(index,b),0).xyz;
    VERTEX += mix(pa,pb,t);
    NORMAL = normalize(mix(na,nb,t));
    authored_color = COLOR.rgb;
    material_class = UV2.y;
    shade = mix(0.72,1.14,INSTANCE_CUSTOM.b);
}
void fragment() {
    ALBEDO = (use_vertex_color ? authored_color : surface_color.rgb)*shade;
    ROUGHNESS = 0.83;
    if (woodland_palette) {
        // Explicit source material class, independent of MultiMesh COLOR modulation.
        vec3 cloth = mix(vec3(.075,.052,.031),vec3(.19,.15,.095),clamp((shade-.85)*3.0,0.0,1.0));
        vec3 skin = vec3(.28,.15,.09)*shade;
        ALBEDO = mix(cloth,skin,smoothstep(.35,.65,material_class));
        ROUGHNESS = mix(.89,.65,smoothstep(.35,.65,material_class));
    } else if (use_atlas) {
        ALBEDO = texture(atlas_albedo,UV).rgb*shade;
        ROUGHNESS = clamp(texture(atlas_roughness,UV).r,0.05,1.0);
    }
}
