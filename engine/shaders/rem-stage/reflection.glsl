// 沿反射方向与不透明场景深度求交，屏幕边缘和遮挡断层退回天空。
uniform sampler2D depthtex1, colortex4;
uniform mat4 gbufferProjection, gbufferProjectionInverse;
vec3 reflectScene(vec3 origin, vec3 dir, vec3 sky) {
    float stepSize=.25, travel=.25;
    for(int i=0;i<24;i++){
        vec3 samplePos=origin+travel*dir;
        vec4 clip=gbufferProjection*vec4(samplePos,1.);
        vec2 q=clip.xy/clip.w*.5+.5;
        if(clip.w<.1 || any(greaterThan(abs(q-.5),vec2(.499)))) break;
        float z=textureLod(depthtex1,q,0.).r;
        vec4 point=gbufferProjectionInverse*vec4(q*2.-1.,z*2.-1.,1.);
        float gap=point.z/point.w-samplePos.z;
        if(gap>0.){
            if(gap>stepSize*2.+.8) break;
            float edge=max(abs(q.x-.5),abs(q.y-.5));
            vec3 reflected=textureLod(colortex4,q,0.).rgb;
            return mix(reflected,sky,smoothstep(.40,.50,edge));
        }
        stepSize*=1.21;
        travel+=stepSize;
    }
    return sky;
}
