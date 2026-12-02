shader_type spatial;
render_mode diffuse_burley;
varying vec3 local_p;
varying vec3 local_n;
float hash3(vec3 p) {
    p=fract(p*.3183099+vec3(.17,.43,.71))*17.0;
    return fract(p.x*p.y*p.z*(p.x+p.y+p.z));
}
float n3(vec3 p) {
    vec3 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
    return mix(mix(mix(hash3(i),hash3(i+vec3(1,0,0)),f.x),mix(hash3(i+vec3(0,1,0)),hash3(i+vec3(1,1,0)),f.x),f.y),mix(mix(hash3(i+vec3(0,0,1)),hash3(i+vec3(1,0,1)),f.x),mix(hash3(i+vec3(0,1,1)),hash3(i+vec3(1,1,1)),f.x),f.y),f.z);
}
void vertex(){local_p=VERTEX;local_n=NORMAL;}
void fragment(){
    // The local X axis follows the longitudinal fibers of each oriented plank.
    vec3 p=local_p;
    float warp=n3(p*vec3(6.0,40.0,40.0));
    float grain=.5+.5*sin((p.y+p.z)*830.0+warp*5.0);
    float fine=n3(p*vec3(18.0,780.0,780.0));
    float endgrain=.5+.5*sin(length(p.yz+vec2(.009,.015))*940.0+warp*2.0);
    float pattern=mix(grain,endgrain,smoothstep(.6,.93,abs(normalize(local_n).x)));
    float weather=n3(p*vec3(25.0,95.0,95.0));
    ALBEDO=mix(vec3(.055,.030,.015),vec3(.25,.15,.075),clamp(.47*pattern+.20*fine+.33*weather,0.0,1.0));
    ROUGHNESS=clamp(.68+.24*fine,.66,.94);
    METALLIC=0.0;
    SPECULAR=.24;
}
