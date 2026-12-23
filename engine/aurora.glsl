// 由 REM 的演出时钟驱动，天空与镜面使用同一个世界方向。
uniform float remSongSeconds;
vec3 DrawAurora(vec3 viewPos, float dither, int samples) {
    vec3 ray = normalize(mat3(gbufferModelViewInverse) * viewPos);
    float visibility = smoothstep(0.055, 0.23, ray.y) * (1.0 - smoothstep(0.6, 0.94, ray.y))
                     * (1.0 - rainStrength) * (1.0 - sunSkyVisibility);
    if (visibility <= 0.0) return vec3(0.0);
    float t = remSongSeconds * 0.083;
    vec2 az = normalize(ray.xz);
    vec3 skyLight = vec3(0.0);
    for (int i=0; i<2; ++i) {
        float layer = float(i);
        float x = dot(az, vec2(2.8,1.3)) + t*0.19 + layer*2.6;
        float fold = x + 0.32*sin(2.1*x+t) + 0.075*sin(5.3*x-1.2*t);
        float base = 0.32 + layer*0.118 + 0.082*sin(2.6*fold-t) + 0.035*cos(5.1*fold+t);
        float h = ray.y - base;
        float col = fold*0.21 + h*0.08 + 0.008*sin(x*9.0+t);
        float fine = texture2D(noisetex,vec2(col,0.27+layer*0.31)).b;
        float mist = texture2D(noisetex,vec2(col*0.14,0.51+t*0.004)).b;
        float bottom = smoothstep(-0.042,0.018,h);
        float glow = bottom * exp2(-max(h,0.0)*(11.0+5.0*mist));
        float haze = exp2(-h*h*74.0);
        vec3 tint = mix(vec3(0.022,0.64,0.48),vec3(0.29,0.17,0.7),
                        smoothstep(-0.02,0.17,h+layer*0.074));
        skyLight += tint * (glow*(0.37+0.52*fine)+0.17*haze) *
                    (0.32+0.68*mist) * (1.0-0.57*layer);
    }
    skyLight *= 0.32;
#ifdef REM_MOON
    skyLight = remMoon(ray, skyLight, remSongSeconds);
#endif
    return skyLight * visibility;
}
