shader_type spatial;
render_mode cull_disabled,diffuse_burley;
varying vec2 world_xz;
uniform float rain_seconds=0.0;
void vertex(){world_xz=(MODEL_MATRIX*vec4(VERTEX,1.0)).xz;}
void fragment(){
    // Deterministic expanding rings overlaid on restrained wind ripples.
    vec2 grid=world_xz*5.0;
    vec2 cell=floor(grid);
    float seed=fract(sin(dot(cell,vec2(12.9898,78.233)))*43758.5453);
    vec2 center=vec2(.25+.5*seed,.25+.5*fract(seed*17.7));
    vec2 offset=fract(grid)-center;
    float age=fract(rain_seconds*1.8+seed);
    float radial=length(offset);
    float ring=exp(-pow((radial-age*.48)*22.0,2.0))*(1.0-age)*smoothstep(.0,.1,age);
    vec2 gradient=offset/max(.001,radial)*ring;
    float a=sin(world_xz.x*48.0+world_xz.y*17.0+rain_seconds*2.1)*.35+gradient.x;
    float b=sin(world_xz.y*39.0-world_xz.x*13.0-rain_seconds*1.7)*.35+gradient.y;
    NORMAL=normalize((VIEW_MATRIX*vec4(normalize(vec3(.025*a,1.0,.025*b)),0.0)).xyz);
    ALBEDO=vec3(.033,.027,.019);
    ROUGHNESS=.13;
    SPECULAR=.5;
    METALLIC=0.0;
    CLEARCOAT=.35;
    CLEARCOAT_ROUGHNESS=.11;
}
