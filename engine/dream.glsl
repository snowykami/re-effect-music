// 复用中、远两级泛光。保留蝶翼和谱点的亮芯，青色外围偏蓝，暖光外围偏粉。
vec3 remMist = max(0.56 * blur4 + 0.44 * blur5, vec3(0.0));
float remWarm = smoothstep(-0.32, 0.32, (remMist.r - remMist.b) / (remMist.r + remMist.b + 0.01));
vec3 remTint = mix(vec3(0.60, 0.76, 1.55), vec3(1.25, 0.66, 0.95), remWarm);
color += remMist * remTint * 0.38 / (1.0 + dot(remMist, vec3(0.22, 0.65, 0.13)));
