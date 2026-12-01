shader_type spatial;
render_mode cull_disabled,diffuse_burley;
varying vec2 world_xz;
void vertex(){world_xz=(MODEL_MATRIX*vec4(VERTEX,1.0)).xz;}
void fragment(){
    float a=sin(world_xz.x*48.0+world_xz.y*17.0);
    float b=sin(world_xz.y*39.0-world_xz.x*13.0);
    NORMAL=normalize((VIEW_MATRIX*vec4(normalize(vec3(.025*a,1.0,.025*b)),0.0)).xyz);
    ALBEDO=vec3(.033,.027,.019);
    ROUGHNESS=.13;
    SPECULAR=.5;
    METALLIC=0.0;
    CLEARCOAT=.35;
    CLEARCOAT_ROUGHNESS=.11;
}
