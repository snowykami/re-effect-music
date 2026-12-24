uniform mat4 gbufferModelViewInverse;
uniform float remCloudSeconds;
uniform float rainStrength, sunAngle;
uniform sampler2D noisetex;
float sunSkyVisibility;
#include "/aurora.glsl"

vec3 stageSky(vec3 view) {
    sunSkyVisibility=smoothstep(-.24,.12,sin(6.2831853*sunAngle));
    vec3 ray=normalize(mat3(gbufferModelViewInverse)*view);
    float h=max(ray.y,0.);
    vec3 night=mix(vec3(.012,.023,.030),vec3(.002,.008,.018),smoothstep(.0,.46,h));
    float flare=pow(max(0.,dot(ray,normalize(vec3(-.35,.035,1.)))),15.);
    vec2 cloud=ray.xz/(h+.08)*.054+vec2(.0006*(remCloudSeconds<0.?remSongSeconds:remCloudSeconds),0.);
    float mist=texture2D(noisetex,cloud*.11).r*.58+texture2D(noisetex,cloud*.33).g*.27+texture2D(noisetex,cloud).b*.15;
    vec3 dawn=mix(vec3(.78,.46,.30),vec3(.115,.135,.206),smoothstep(-.02,.45,h));
    dawn+=vec3(1.,.62,.29)*flare*.92;
    dawn*=1.+(mist-.5)*smoothstep(.02,.2,h)*.36;
    vec2 cell=ray.xz/max(.1,h)*230.;
    float star=step(.996,fract(sin(dot(floor(cell),vec2(34.7,133.1)))*13231.));
    night+=star*h*(1.-smoothstep(.02,.22,length(fract(cell)-.5)))*.65;
    return mix(night,dawn,sunSkyVisibility)+DrawAurora(view,0.,2)*1.12;
}
