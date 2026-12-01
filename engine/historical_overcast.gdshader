shader_type sky;
// Static, direction-continuous cloud field also used to build sky radiance.
// No time-dependent radiance rebuilds or fictitious historic cloud map.
uniform float cloud_cover : hint_range(0.0,1.0) = 0.85;
uniform float sky_energy : hint_range(0.0,2.0) = 0.85;
float hash3(vec3 p) { return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453); }
float noise3(vec3 p) {
    vec3 i=floor(p), f=fract(p);
    f=f*f*(3.0-2.0*f);
    return mix(mix(mix(hash3(i),hash3(i+vec3(1,0,0)),f.x),mix(hash3(i+vec3(0,1,0)),hash3(i+vec3(1,1,0)),f.x),f.y),
               mix(mix(hash3(i+vec3(0,0,1)),hash3(i+vec3(1,0,1)),f.x),mix(hash3(i+vec3(0,1,1)),hash3(i+vec3(1,1,1)),f.x),f.y),f.z);
}
void sky() {
    float h=max(EYEDIR.y,0.0);
    vec3 d=normalize(EYEDIR);
    vec3 p=d*5.0+vec3(4.0,1.5,2.0);
    float n=noise3(p)*0.56+noise3(p*2.2)*0.27+noise3(p*4.6)*0.12+noise3(p*9.1)*0.05;
    float cloud=smoothstep(0.78-cloud_cover*0.72,0.96-cloud_cover*0.65,n);
    vec3 base=mix(vec3(0.70,0.74,0.77),vec3(0.30,0.39,0.48),sqrt(h));
    vec3 grey=mix(vec3(0.30,0.33,0.35),vec3(0.63,0.66,0.68),n);
    vec3 col=mix(base,grey,cloud);
    col=mix(col,vec3(0.62,0.65,0.65),pow(1.0-h,5.0)*0.7);
    if (EYEDIR.y<0.0) { col=mix(vec3(0.19,0.20,0.18),col,smoothstep(-0.22,0.0,EYEDIR.y)); }
    COLOR=col*sky_energy;
}
