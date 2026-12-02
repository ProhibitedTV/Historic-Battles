shader_type spatial;
render_mode diffuse_burley;
varying vec3 clay_position;
float hash3(vec3 p) {
    p = fract(p * 0.3183099 + vec3(0.17, 0.37, 0.71));
    p *= 17.0;
    return fract(p.x*p.y*p.z*(p.x+p.y+p.z));
}
float clay_noise(vec3 p) {
    vec3 i = floor(p);
    vec3 f = fract(p);
    f = f*f*(3.0-2.0*f);
    return mix(mix(mix(hash3(i),hash3(i+vec3(1,0,0)),f.x),mix(hash3(i+vec3(0,1,0)),hash3(i+vec3(1,1,0)),f.x),f.y),mix(mix(hash3(i+vec3(0,0,1)),hash3(i+vec3(1,0,1)),f.x),mix(hash3(i+vec3(0,1,1)),hash3(i+vec3(1,1,1)),f.x),f.y),f.z);
}
void vertex() { clay_position = VERTEX; }
void fragment() {
    float fire = clay_noise(clay_position*32.0);
    float mineral = clay_noise(clay_position*440.0);
    float pores = smoothstep(0.78,0.92,clay_noise(clay_position*1150.0));
    float bands = 0.5+0.5*sin(clay_position.y*540.0+2.0*clay_noise(clay_position*55.0));
    float mottling = clamp(0.70*fire+0.21*mineral+0.09*bands,0.0,1.0);
    ALBEDO = mix(vec3(.045,.036,.029),vec3(.21,.16,.115),mottling)*(1.0-0.24*pores);
    ROUGHNESS = clamp(.77+.15*mineral+.05*pores,.70,.97);
    METALLIC = 0.0;
    SPECULAR = .27;
}
