shader_type spatial;
render_mode diffuse_burley;
void fragment() {
    // Warp/weft periods are metres, not arbitrary screen-space lines.
    vec2 p = UV * vec2(.28, .5708407);
    vec2 q = p / vec2(.00105, .00122);
    vec2 footprint = fwidth(q);
    vec2 fade = 1.0 - smoothstep(vec2(.32),vec2(.80),footprint);
    float warp = sin(q.x*6.2831853)*fade.x;
    float weft = sin(q.y*6.2831853)*fade.y;
    float crossing = warp*weft;
    float slub = sin(p.x*73.0+p.y*11.0)*sin(p.y*97.0-p.x*4.0);
    float worn = .012*slub+.014*(warp+weft)+.015*crossing;
    float hem = 1.0-smoothstep(.005,.012,min(min(UV.x,1.0-UV.x),min(UV.y,1.0-UV.y)));
    ALBEDO = vec3(.22,.175,.112)*(1.0+worn-.08*hem);
    ROUGHNESS = clamp(.87+.035*crossing,.80,.94);
    METALLIC=0.0;
    SPECULAR=.18;
}
