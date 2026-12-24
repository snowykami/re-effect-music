// 坐标和半径以方块为单位。柔化近场，边缘亮度与斜率同时归零。
vec3 remDiffuse(vec3 surface, vec3 n, vec4 lamp, vec4 tint, vec4 cone) {
    vec3 delta = lamp.xyz - surface;
    float d2 = dot(delta, delta);
    float radius2 = lamp.w * lamp.w;
    if (d2 >= radius2) return vec3(0.0);
    float u = d2 / radius2;
    vec3 towardLamp = delta * inversesqrt(max(d2, 0.0001));
    float wrap = max(0.0, 0.24 + 0.76 * dot(n, towardLamp));
    if (cone.w > 0.0)
        wrap *= smoothstep(cone.w, mix(cone.w, 1.0, 0.45), dot(-towardLamp, cone.xyz));
    return tint.rgb * (tint.w * wrap * (1.0-u) * (1.0-u) / (1.0+4.0*u));
}

vec3 remStageLight(vec3 remPos, vec3 remN) {
    if (remLamp0.w <= 0.0) return vec3(0.0);
    vec3 remSum = vec3(0.0);
    // LAMPS
    return remSum / (1.0 + 0.55 * max(remSum.r, max(remSum.g, remSum.b)));
}
