// The packet travels outwards, softening and widening as it dissipates.
vec2 remWave(vec3 surface, vec4 light, float tag) {
    float age = tag - 1.0;
    if (age <= 0.0 || age >= 1.35) return vec2(0.0);
    vec3 d = surface - light.xyz;
    float radius2 = dot(d.xz, d.xz);
    if (radius2 > 9.0 || abs(d.y) >= 0.8) return vec2(0.0);
    float r = sqrt(radius2 + 0.0004);
    float phase = (r - 0.055 - 1.15 * age) / (0.105 + age * 0.125);
    float packet = sin(3.0 * phase) * exp2(-phase * phase);
    float fade = smoothstep(0.0, 0.055, age) * (1.0 - smoothstep(0.1, 1.35, age));
    fade *= 1.0 - smoothstep(0.3, 0.8, abs(d.y));
    return (d.xz / r) * (0.085 * min(abs(light.w), 1.0) * fade * packet);
}

// World-space distance from the reflected water ray to a finite luminous source.
vec3 remGlint(vec3 surface, vec3 ray, vec4 light, vec4 sourceColor) {
    vec3 delta = light.xyz - surface;
    float along = dot(delta, ray);
    if (light.w == 0.0) return vec3(0.0);
    // Surface impacts catch light on moving crests, even across the ray origin.
    if (sourceColor.w > 1.0) {
        if (dot(delta.xz, delta.xz) > 9.0 || abs(delta.y) >= 0.8) return vec3(0.0);
        vec2 slope = remWave(surface, light, sourceColor.w);
        float crest = abs(dot(slope, normalize(ray.xz + vec2(0.00001))));
        float flash = exp2(-dot(delta,delta)*32.0) * (1.0-smoothstep(1.0,1.26,sourceColor.w));
        return sourceColor.rgb * (1.5*crest + 0.18*flash*abs(light.w));
    }
    if (along <= 0.0) return vec3(0.0);
    vec3 offset = delta - along * ray;
    float r2 = dot(offset, offset);
    float spread = 0.22 + 0.018 * along;
    float energy = exp2(-r2 / (spread * spread)) + 0.13 * exp2(-r2 / 1.55);
    vec3 tint = sourceColor.w > 0.0 ? sourceColor.rgb :
        (light.w < 0.0 ? vec3(1.0,0.52,0.14) : vec3(0.10,0.86,1.0));
    float fade = smoothstep(0.0, 0.35, along);
    return tint * energy * abs(light.w) * 1.15 * fade;
}

// Compress the combined highlight uniformly to preserve hue across overlapping notes.
vec3 remLimitGlints(vec3 glow) {
    float peak = max(glow.r, max(glow.g, glow.b));
    return glow / (1.0 + 1.65 * peak);
}
