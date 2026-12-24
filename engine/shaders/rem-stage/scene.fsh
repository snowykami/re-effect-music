#version 330 compatibility
// PASS
uniform sampler2D gtexture;
in vec2 uv, lm;
in vec4 tint;
in vec3 viewPos, normal;
#ifdef TERRAIN
flat in float lamp;
uniform float sunAngle;
#endif
#ifdef WATER
flat in float liquid;
uniform float remStageSeconds;
#include "/sky.glsl"
#include "/water.glsl"
#include "/reflection.glsl"
// LIGHTS
#endif
#if defined(TERRAIN) || defined(ENTITY) || defined(WATER)
uniform vec3 cameraPosition;
#ifndef WATER
uniform mat4 gbufferModelViewInverse;
#endif
#include "/lighting.glsl"
#endif
/* DRAWBUFFERS:0 */
void main(){
    vec4 tex=texture(gtexture,uv)*tint;
    if(tex.a<.01) discard;
    vec3 base=pow(max(tex.rgb,vec3(0.)),vec3(2.2));
    float warm=pow(lm.x,3.);
    vec3 lit=base*(vec3(.046,.066,.083)*(.3+.7*lm.y)+vec3(.76,.51,.285)*warm);
#ifdef TERRAIN
    vec3 n=normalize(mat3(gbufferModelViewInverse)*normal);
    float day=smoothstep(-.24,.12,sin(6.2831853*sunAngle));
    float direct=max(0.,dot(n,normalize(vec3(-.42,.31,.87))));
    lit+=base*day*lm.y*(vec3(.19,.145,.132)+vec3(.76,.43,.23)*direct);
    lit+=lamp*mix(base,vec3(1.,.86,.56),.43)*vec3(3.4,2.68,1.55);
    lit*=.83+.17*max(n.y,0.);
#endif
#ifdef ENTITY
    if(lm.x>.9) lit+=base*(1.+3.2*lm.y);
#endif
#ifdef WATER
    gl_FragData[1]=vec4(0.);
    if(liquid>.5){
        vec3 pos=mat3(gbufferModelViewInverse)*viewPos+cameraPosition;
        float t=remStageSeconds>=0.?remStageSeconds:remSongSeconds;
        vec2 drift=vec2(.34,-.15)*t;
        vec2 swell=texture2D(noisetex,(pos.xz+drift)*.0028).rg-.5;
        vec2 ripples=texture2D(noisetex,(pos.zx-drift)*.017).gb-.5;
        vec2 slope=(swell*.045+ripples*.027)*vec2(.57,1.)*(1.-smoothstep(50.,170.,length(viewPos)));
        // WAVES
        slope+=remSlope;
        vec3 n=normalize(mat3(gbufferModelViewInverse)*normal+vec3(slope.x,0.,slope.y));
        vec3 v=normalize(mat3(gbufferModelViewInverse)*viewPos);
        vec3 ray=reflect(v,n);
        vec3 sky=stageSky(transpose(mat3(gbufferModelViewInverse))*ray);
        vec3 reflected=reflectScene(viewPos,transpose(mat3(gbufferModelViewInverse))*ray,sky);
        vec3 glow=vec3(0.);
        // GLINTS
        float grazing=pow(clamp(1.-abs(dot(v,n)),0.,1.),3.);
        vec3 deep=mix(vec3(.003,.010,.017),vec3(.245,.155,.14),sunSkyVisibility);
        lit=mix(deep,reflected,.24+.65*grazing)+remLimitGlints(glow*.16);
        float farFade=smoothstep(65.,200.,length(viewPos));
        vec3 horizon=stageSky(viewPos);
        lit=mix(lit,horizon*vec3(.63,.73,.83),farFade);
        lit=mix(lit,horizon,smoothstep(180.,335.,length(viewPos)));
        tex.a=mix(.87+.12*grazing,1.,farFade);
        gl_FragData[1]=vec4(1.-farFade,slope*5.+.5,1.);
    }
#endif
#if defined(TERRAIN) || defined(ENTITY) || defined(WATER)
    vec3 surface=mat3(gbufferModelViewInverse)*viewPos+cameraPosition;
    lit+=base*remStageLight(surface,mat3(gbufferModelViewInverse)*normal);
#endif
    gl_FragData[0]=vec4(lit,tex.a);
}
