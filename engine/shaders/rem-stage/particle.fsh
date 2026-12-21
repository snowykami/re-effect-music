#version 330 compatibility
uniform sampler2D gtexture;
in vec2 uv,lm;
in vec4 tint;
flat in int mirror;
/* DRAWBUFFERS:013 */
void main(){
    vec4 tex=texture(gtexture,uv)*tint;
    if(tex.a<.01) discard;
    bool rem=lm.x>.97 && abs(lm.y-.93333)<.02;
    vec3 rgb=pow(max(tex.rgb,vec3(0.)),vec3(2.2));
    rgb*=rem ? 2.2+5.4*smoothstep(.06,.84,tex.a) : .2+lm.x;
    gl_FragData[0]=mirror==0 ? vec4(rgb,tex.a) : vec4(0.);
    gl_FragData[2]=mirror==0 && rem ? vec4(rgb,tex.a) : vec4(0.);
    gl_FragData[1]=mirror==1 ? vec4(rgb,tex.a) : vec4(0.);
}
