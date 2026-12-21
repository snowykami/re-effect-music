#version 330 compatibility
in vec2 uv;
uniform sampler2D colortex0,depthtex0;
uniform mat4 gbufferProjectionInverse;
#define RGBA16F 1
const int colortex0Format = RGBA16F;
const int colortex4Format = RGBA16F;
const int colortex5Format = RGBA16F;
const int noiseTextureResolution = 256;
#include "/sky.glsl"
/* DRAWBUFFERS:045 */
void main(){
    float z=texture(depthtex0,uv).r;
    vec4 v=gbufferProjectionInverse*vec4(uv*2.-1.,z*2.-1.,1.);
    vec3 sky=stageSky(v.xyz);
    vec3 color=texture(colortex0,uv).rgb;
    float dist=length(v.xyz/max(v.w,.00001));
    float haze=1.-exp(-max(dist-15.,0.)*(.003+.002*sunSkyVisibility));
    // 只在近景几何边缘压暗接触面，避免天际线出现黑边。
    if(z<.999999 && dist<80.){
        vec2 px=1./vec2(textureSize(depthtex0,0));
        float occlusion=0.;
        for(int i=0;i<8;i++){
            float angle=float(i)*2.4;
            vec2 q=uv+px*vec2(cos(angle),sin(angle))*(2.+float(i));
            float d=textureLod(depthtex0,q,0.).r;
            vec4 r=gbufferProjectionInverse*vec4(q*2.-1.,d*2.-1.,1.);
            float diff=r.z/r.w-v.z/v.w;
            occlusion+=smoothstep(.03,.25,diff)*(1.-smoothstep(.3,1.7,diff));
        }
        color*=1.-occlusion*.048;
    }
    vec3 air=mix(vec3(.012,.024,.033),vec3(.59,.35,.24),sunSkyVisibility);
    vec3 scene=mix(color,air,haze*.83);
    gl_FragData[0]=vec4(z>=.999999?sky:scene,1.);
    gl_FragData[1]=gl_FragData[0];
    float power=max(max(color.r,color.g),color.b);
    float light=z<.999999?smoothstep(.65,1.1,power):0.;
    gl_FragData[2]=vec4(min(color,vec3(3.5))*light*(1.-haze),1.);
}
