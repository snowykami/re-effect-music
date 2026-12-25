// ITU-R BT.2100 (Rec.2020 + HLG / PQ) 1000-nit HDR output stage for REM-Midnight.
// Keeps night shadows and diffuse midtones anchored to 203-nit SDR reference white,
// while unlocking up to 1000 nits (4.926x headroom) for luminous particles, water glints, and aurora.

vec3 remRec709To2020(vec3 c) {
    // Column-major ITU-R BT.2087 matrix (D65 white-point preserving).
    const mat3 m = mat3(
        0.6274040, 0.0690970, 0.0163916,
        0.3292820, 0.9195400, 0.0880132,
        0.0433136, 0.0113612, 0.8955950
    );
    return max(m * c, vec3(0.0));
}

vec3 remHdrTonemap2020(vec3 linear709) {
    vec3 c = max(linear709, vec3(0.0)) * exp2(2.0 + EXPOSURE);
    // Preserve BSL shadow/midtone contrast curve while lifting asymptotic ceiling to 1000 nits (4.926 * 203 nits).
    const float peak = 1000.0 / 203.0;
    vec3 mapped = (peak * c) * inversesqrt(c * c + peak * peak);
    // Gentle highlight cross-talk so intense 800-1000 nit cores feel luminous without clipping hue early.
    float luma = dot(mapped, vec3(0.2126, 0.7152, 0.0722));
    float hi = smoothstep(1.2, peak, luma);
    mapped = mix(mapped, vec3(luma), 0.16 * hi);
    return remRec709To2020(mapped) * (203.0 / 1000.0); // Normalized to 1.0 == 1000 nits
}

vec3 remEncodeHLG(vec3 norm1000) {
    // Inverse 1000-nit HLG display OOTF (gamma_sys = 1.2) so display output matches linear scene luminance.
    vec3 c = clamp(norm1000, vec3(0.0), vec3(1.0));
    float y = max(dot(c, vec3(0.2627, 0.6780, 0.0593)), 1e-6);
    vec3 scene = clamp(c * pow(y, -1.0 / 6.0), vec3(0.0), vec3(1.0));
    const float a = 0.17883277;
    const float b = 0.28466892; // 1 - 4a
    const float c0 = 0.55991073; // 0.5 - a * ln(4a)
    vec3 lo = sqrt(3.0 * scene);
    vec3 hi = a * log(max(12.0 * scene - b, vec3(1e-6))) + c0;
    return mix(lo, hi, step(vec3(1.0 / 12.0), scene));
}

vec3 remEncodePQ(vec3 norm1000) {
    // norm1000 = 1.0 corresponds to 1000 nits -> 0.10 of ST.2084 10,000-nit container.
    vec3 L = clamp(norm1000 * 0.1, vec3(0.0), vec3(1.0));
    const float m1 = 0.1593017578125;
    const float m2 = 78.84375;
    const float c1 = 0.8359375;
    const float c2 = 18.8515625;
    const float c3 = 18.6875;
    vec3 Lm = pow(L, vec3(m1));
    return pow((c1 + c2 * Lm) / (1.0 + c3 * Lm), vec3(m2));
}
