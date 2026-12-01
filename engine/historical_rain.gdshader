shader_type spatial;
render_mode unshaded,cull_disabled,shadows_disabled,depth_draw_never,world_vertex_coords;
uniform float rain_seconds=0.0;
uniform vec3 rain_center=vec3(0.0);
varying float drop_distance;
varying float drop_opacity;
void vertex() {
    vec3 origin=MODEL_MATRIX[3].xyz;
    vec2 local=(VERTEX-origin).xy;
    float seed=fract(sin(dot(origin,vec3(12.9898,78.233,37.719)))*43758.5453);
    float speed=mix(6.0,9.0,seed);
    vec3 velocity=vec3(2.2,-speed,.8);
    vec3 extent=vec3(24.0,12.0,32.0);
    vec3 center=rain_center+vec3(0.0,3.0,0.0);
    vec3 pos=center+mod(origin+velocity*rain_seconds-center+extent*.5,extent)-extent*.5;
    vec3 along=normalize(-velocity);
    vec3 right=cross(along,normalize(rain_center-pos+vec3(.0001,0.0,0.0)));
    if(length(right)<.001){right=vec3(1.0,0.0,0.0);}
    right=normalize(right);
    // Approximate projected coverage: widen only subpixel streaks and reduce
    // opacity proportionally. Never inflate distant drops into white rods.
    float view_depth=max(.1,-(VIEW_MATRIX*vec4(pos,1.0)).z);
    float pixel_width=.009*abs(PROJECTION_MATRIX[1][1])*VIEWPORT_SIZE.y/(2.0*view_depth);
    float widen=clamp(1.3/max(.001,pixel_width),1.0,5.0);
    VERTEX=pos+right*local.x*widen+along*local.y*mix(.78,1.36,seed);
    drop_distance=length(pos-rain_center);
    drop_opacity=mix(.24,.44,seed)/sqrt(widen);
}
void fragment(){
    float ends=smoothstep(0.0,.13,UV.y)*(1.0-smoothstep(.82,1.0,UV.y));
    float cross_section=1.0-smoothstep(.22,.5,abs(UV.x-.5));
    ALBEDO=vec3(.57,.62,.66);
    ALPHA=ends*cross_section*drop_opacity*smoothstep(.7,2.0,drop_distance)*(1.0-smoothstep(13.0,19.0,drop_distance));
}
