// World-space distance from the reflected water ray to a finite luminous source.
vec3 remGlint(vec3 surface, vec3 ray, vec4 light) {
    vec3 delta = light.xyz - surface;
    float along = dot(delta, ray);
    if (along <= 0.0 || light.w == 0.0) return vec3(0.0);
    vec3 offset = delta - along * ray;
    float r2 = dot(offset, offset);
    float spread = 0.22 + 0.018 * along;
    float energy = exp2(-r2 / (spread * spread)) + 0.13 * exp2(-r2 / 1.55);
    vec3 tint = light.w < 0.0 ? vec3(1.0,0.52,0.14) : vec3(0.10,0.86,1.0);
    return tint * energy * abs(light.w) * 1.15;
}
