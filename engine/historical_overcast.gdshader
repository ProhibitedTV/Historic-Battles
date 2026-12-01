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
    // Two static cloud layers with different scales and a soft horizon.
    vec3 p=vec3(d.x,d.y*.48,d.z)*4.6+vec3(4.0,1.5,2.0);
    float broad=noise3(p);
    vec3 warp=vec3(noise3(p+vec3(7.0,3.0,2.0)),noise3(p+vec3(1.0,8.0,4.0)),noise3(p+vec3(5.0,2.0,9.0)))-.5;
    vec3 q=p*2.1+warp*.9;
    float n=broad*.38+noise3(q)*.35+noise3(q*2.4)*.18+noise3(q*4.8)*.09;
    float cloud=smoothstep(0.78-cloud_cover*0.72,0.96-cloud_cover*0.65,n);
    vec3 base=mix(vec3(0.70,0.74,0.77),vec3(0.30,0.39,0.48),sqrt(h));
    float underside=smoothstep(.23,.73,n*.68+broad*.32);
    vec3 grey=mix(vec3(.20,.23,.26),vec3(.69,.71,.73),underside);
    grey*=mix(.78,1.13,smoothstep(.18,.75,noise3(q+vec3(2.0,1.0,3.0))));
    vec3 col=mix(base,grey,cloud);
    col=mix(col,vec3(0.62,0.65,0.65),pow(1.0-h,7.0)*0.36);
    if (EYEDIR.y<0.0) { col=mix(vec3(0.19,0.20,0.18),col,smoothstep(-0.22,0.0,EYEDIR.y)); }
    COLOR=col*sky_energy;
}
