#version 330 compatibility
in vec2 uv;
uniform sampler2D colortex0;
void main(){
    vec3 x=max(texture(colortex0,uv).rgb,vec3(0.));
    vec2 px=1./vec2(textureSize(colortex0,0));
    vec3 a=texture(colortex0,uv+px*vec2(.7,.3)).rgb;
    vec3 b=texture(colortex0,uv-px*vec2(.7,.3)).rgb;
    vec3 c=texture(colortex0,uv+px*vec2(-.3,.7)).rgb;
    vec3 d=texture(colortex0,uv-px*vec2(-.3,.7)).rgb;
    float edge=length(a-b)+length(c-d);
    x=mix(x,.25*(a+b+c+d),smoothstep(.035,.24,edge)*.44);
    x*=vec3(.98,.99,1.);
    vec2 screen=uv*2.-1.;
    x*=1.-.18*smoothstep(.4,1.9,dot(screen,screen));
    vec3 film=x*(2.25*x+.13)/(x*(2.17*x+.75)+.19);
    gl_FragColor=vec4(.026+.96*pow(clamp(film,0.,1.),vec3(.465)),1.);
}
