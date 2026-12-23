// 天球上的月纹与水面反射共用同一组方向，纸白、墨黑。
#define REM_MOON
uniform sampler2D remMoonInk;
vec3 remMoon(vec3 ray, vec3 sky, float seconds) {
    float opacity = 1. - smoothstep(REM_MOON_FADE, seconds);
    if (opacity <= 0.) return sky;
    vec3 background = sky;
    vec3 axis = normalize(vec3(.53,.305,1.));
    float facing = dot(axis,ray);
    if (facing < .94) return sky;
    vec3 right = normalize(cross(axis,vec3(0.,1.,0.)));
    vec3 up = cross(right,axis);
    vec2 p = vec2(dot(ray,right),dot(ray,up)) / (.085*facing);
    float r = length(p);
    float edge = max(0.,r-1.);
    sky += vec3(.23,.64,1.) * (.053*exp(-edge*4.) + .052*exp(-edge*22.));
    if (r > 1.012) return mix(background,sky,opacity);

    vec2 uv = .5 + p*vec2(.54,-.54);
    float ink = 0.;
    if (max(abs(p.x),abs(p.y)) < .91) {
        // 缩小后的细线按月面面积采样，避免镜头移动时细节跳闪。
        for (int j=-2;j<=2;++j)
            for (int i=-2;i<=2;++i)
                ink += 1.-texture2D(remMoonInk,uv+vec2(i,j)*.0018).r;
    }
    float grain = texture2D(noisetex,p*.018).b*.55
                + texture2D(noisetex,p*.06).b*.3
                + texture2D(noisetex,p*.22).b*.15;
    vec3 disc = mix(vec3(.32,.65,.91),vec3(.78,1.,1.13),grain);
    disc *= 1.-.21*r*r;
    disc = mix(disc,vec3(.067,.18,.31)*(.72+.55*grain),smoothstep(.025,.48,ink/25.));
    disc += vec3(.19,.35,.46)*smoothstep(.94,1.,r);
    return mix(background,mix(disc*.48,sky,smoothstep(.981,1.012,r)),opacity);
}
