shader_type spatial;
render_mode diffuse_burley;
uniform vec3 base_color : source_color = vec3(.35,.25,.15);
uniform vec3 grain_scale = vec3(25.,25.,25.);
uniform float variation = .25;
uniform float roughness = .89;
varying vec3 local_p;
float hash3(vec3 p) { p=fract(p*.3183099+vec3(.17,.43,.71))*17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(hash3(i),hash3(i+vec3(1,0,0)),f.x),mix(hash3(i+vec3(0,1,0)),hash3(i+vec3(1,1,0)),f.x),f.y),mix(mix(hash3(i+vec3(0,0,1)),hash3(i+vec3(1,0,1)),f.x),mix(hash3(i+vec3(0,1,1)),hash3(i+vec3(1,1,1)),f.x),f.y),f.z);}
void vertex(){local_p=VERTEX;}
void fragment(){vec3 p=local_p;float coarse=n3(p*3.);float fine=n3(p*grain_scale);float micro=n3(p*180.);float fade=1.-smoothstep(.12,.55,length(fwidth(p))*180.);ALBEDO=base_color*(1.+variation*(coarse-.5)*2.+.11*(fine-.5)+.045*(micro-.5)*fade);ROUGHNESS=clamp(roughness+.06*(fine-.5),.65,.98);METALLIC=0.;SPECULAR=.19;}
