"""只在本机预览目录生成派生光影，保留原始 BSL。"""

import re
from pathlib import Path
from stage import scene_lights, sky_assets, select_shader, WATER_LIGHTS, water_glints, water_waves
from zipfile import ZipFile, ZIP_DEFLATED

BASE = "BSL_v10.1.10.zip"
PACK = "REM-Midnight.zip"

FEATURES = {
    "shadows": ("阴影", rb"#define SHADOW", b"//#define SHADOW"),
    "reflections": ("BSL 反射", rb"#define REFLECTION 2", b"#define REFLECTION 0"),
    "clouds": ("云层", rb"#define CLOUDS 2", b"#define CLOUDS 0"),
}


def preview_disabled(value):
    value = (value or "fast").strip().lower()
    if value == "full":
        return set()
    if value == "fast":
        return set(FEATURES)
    enabled = {item.strip() for item in value.split(",")}
    if not enabled <= FEATURES.keys():
        raise ValueError("预览光影请填 fast、full 或用逗号分隔的 shadows、reflections、clouds")
    return FEATURES.keys() - enabled


def preview_settings(data, disabled):
    for key in disabled:
        label, old, new = FEATURES[key]
        pattern = rb"(?m)^([ \t]*)" + re.escape(old) + rb"(?=[ \t\r]|$)"
        data, count = re.subn(pattern, rb"\1" + new, data)
        if count != 1:
            raise ValueError(f"无法唯一定位 BSL 的{label}设置，请检查光影版本")
    return data


# 导出用全局演出帧驱动 BSL 的时间、抖动和反射采样，包含 lib 下的共享代码。
_CLOCKS = {
    b"frameTimeCounter": b"remStageSeconds",
    b"frameTime": b"remFrameDuration",
    b"frameCounter": b"remFrameIndex",
    b"framemod2": b"remPhase2",
    b"framemod8": b"remPhase8",
}
_CLOCK_TOKEN = re.compile(rb"\b(" + b"|".join(_CLOCKS) + rb")\b")


def cloud_clock(data):
    # 只改云层平流与投影。极光、水面、草木仍按原来的演出速度运动。
    if b"time * CLOUD_SPEED" not in data:
        raise ValueError("无法定位 BSL 云层风场")
    header = b"#ifndef REM_CLOUD_CLOCK\n#define REM_CLOUD_CLOCK\nuniform float remCloudSeconds;\n#endif\n"
    clock = b"(remCloudSeconds < 0.0 ? time : remCloudSeconds)"
    return header + data.replace(b"time * CLOUD_SPEED", clock + b" * CLOUD_SPEED").replace(
        b"vec2 wind = vec2(time, 0.0);", b"vec2 wind = vec2(" + clock + b", 0.0);")


def scene_lighting(data):
    # 在 BSL 原有漫反射之后叠加线性光，保留材质颜色、雾和后续色调映射。
    header = b"uniform mat4 gbufferModelView"
    start = data.index(header)
    data = data[:start] + scene_lights().encode() + data[start:]
    anchor = b"GetLighting(albedo.rgb,"
    if data.count(anchor) != 1:
        raise ValueError("无法唯一定位 BSL 漫反射阶段")
    pos = data.index(anchor)
    end = data.index(b";", pos) + 1
    return (data[:pos] + b"vec3 remBase = albedo.rgb;\n" + data[pos:end] + b"""
        albedo.rgb += remBase * remStageLight(worldPos + cameraPosition, mat3(gbufferModelViewInverse) * newNormal);
        """ + data[end:])


def hdr_transform(name, data, hdr):
    if not hdr:
        return data
    if hdr not in ("hlg", "pq"):
        raise ValueError("HDR 模式仅支持 hlg 或 pq")
    if name == "shaders/program/final.glsl":
        old = b"const int colortex1Format = RGB8;"
        if data.count(old) != 1:
            raise ValueError("无法定位 BSL 后处理缓冲格式 colortex1Format")
        return data.replace(old, b"const int colortex1Format = RGBA16;")
    if name == "shaders/program/composite5.glsl":
        tonemap = b"void BSLTonemap(inout vec3 color) {"
        gamma = b"color = pow(color, vec3(1.0 / 2.2));"
        if data.count(tonemap) != 1 or data.count(gamma) != 1:
            raise ValueError("无法定位 BSL 色调映射或伽马阶段")
        helper = Path(__file__).with_name("hdr.glsl").read_bytes() + b"\n"
        encoder = b"remEncodeHLG" if hdr == "hlg" else b"remEncodePQ"
        data = data.replace(
            tonemap,
            helper + tonemap + b"\n\tcolor = remHdrTonemap2020(color);\n\treturn;",
        )
        data = data.replace(gamma, b"color = " + encoder + b"(color);")
        data = data.replace(b"(filmGrain - 0.5) / 256.0", b"(filmGrain - 0.5) / 2048.0")
    return data


def prepare(game, dream=False, *, source=None, exporting=False, disabled=(), moon=None, hdr=None):
    folder = game / "shaderpacks"
    base = source or folder / BASE
    if not base.is_file():
        raise SystemExit(f"本地预览需要 BSL 原包，请放到 {base}")
    with (
        ZipFile(base) as src,
        ZipFile(folder / PACK, "w", ZIP_DEFLATED) as dst,
    ):
        effect, props = sky_assets(dst, moon)
        for name in src.namelist():
            data = src.read(name)
            if exporting and name.endswith(".glsl"):
                data = data.replace(b"float(worldTime) * 0.05 * ANIMATION_SPEED",
                                    b"frameTimeCounter * ANIMATION_SPEED")
                data = _CLOCK_TOKEN.sub(lambda match: _CLOCKS[match[0]], data)
            if name in ("shaders/program/gbuffers_terrain.glsl", "shaders/program/gbuffers_entities.glsl",
                        "shaders/program/gbuffers_water.glsl"):
                data = scene_lighting(data)
            if dream and name == "shaders/program/composite5.glsl":
                anchor = b"#if BLOOM_CONTRAST == 0"
                if data.count(anchor) != 1:
                    raise ValueError("无法定位 BSL 泛光合成阶段")
                data = data.replace(
                    anchor, Path(__file__).with_name("dream.glsl").read_bytes() + anchor
                )
            if dream and name == "shaders/program/final.glsl":
                anchor = b"gl_FragColor = vec4(color, 1.0);"
                if data.count(anchor) != 1:
                    raise ValueError("无法定位 BSL 最终调色阶段")
                # 暗部偏蓝紫，晨光和高亮保持原色。
                data = data.replace(
                    anchor,
                    b"""
                float remLuma = dot(color, vec3(0.2126, 0.7152, 0.0722));
                float remNight = 1.0 - smoothstep(0.16, 0.65, remLuma);
                color += remNight * vec3(0.23 * color.b, -0.08 * color.g, 0.28 * color.b);
                """
                    + anchor,
                )
            if name == "shaders/program/gbuffers_water.glsl":
                # 在水面着色阶段添加解析反光，保持 BSL 水波、深度测试与后续调色。
                header=b"uniform mat4 gbufferModelView"
                pos=data.index(header)
                lights=WATER_LIGHTS.encode()
                data=data[:pos]+lights+Path(__file__).with_name("water.glsl").read_bytes()+data[pos:]
                # 在生成折射坐标及反射光线之前叠加世界空间波面斜率。
                anchor=rb"#if REFRACTION == 1\s+refraction = vec3\(\(newNormal\.xy"
                matches=list(re.finditer(anchor,data))
                if len(matches)!=1:
                    raise ValueError("无法定位 BSL 水面法线阶段")
                ripple=b"if (water > 0.5 && isEyeInWater == 0 && remLight0.w != 0.0) {\n"
                ripple+=water_waves('worldPos + cameraPosition').encode()
                ripple+=b"newNormal = normalize(newNormal + mat3(gbufferModelView) * vec3(remSlope.x,0.0,remSlope.y));\n}\n"
                pos=matches[0].start()
                data=data[:pos]+ripple+data[pos:]
            if name == "shaders/lib/settings.glsl":
                data = preview_settings(data, disabled)
                data = data.replace(b"#define AURORA 0", b"#define AURORA 2")
            if name == "shaders/lib/atmospherics/clouds.glsl":
                start = data.index(b"float AuroraSample(")
                end = data.index(
                    b"}", data.index(b"return aurora * visibility;", start)
                )
                data = data[:start] + effect + data[end + 1 :]
            if name in (
                "shaders/program/gbuffers_terrain.glsl",
                "shaders/program/gbuffers_water.glsl",
            ):
                # 在泛光之前压缩建筑灯与水面高光，保留低亮纹理和演出粒子的对比度。
                target = b"albedo.rgb = sqrt(max(albedo.rgb, vec3(0.0)));"
                if data.count(target) != 1:
                    raise ValueError("无法定位 BSL 亮度处理阶段")
                pos = data.rindex(b"#if ALPHA_BLEND == 0", 0, data.index(target))
                exposure = b"vec3(1.45,1.85,2.45)" if "water" in name else b"1.34"
                knee = b"3.5" if "water" in name else b"0.85"
                grade = (
                    b"albedo.rgb *= "
                    + exposure
                    + b" / (1.0 + "
                    + knee
                    + b" * max(max(albedo.r, albedo.g), albedo.b));\n"
                )
                if "water" in name:
                    grade+=b"""
                    if (water > 0.5 && isEyeInWater == 0 && remLight0.w != 0.0) {
                        vec3 remRay = normalize(mat3(gbufferModelViewInverse) * reflect(normalize(viewPos), normalize(newNormal)));
                        vec3 remSurface = worldPos + cameraPosition;
                        vec3 remGlints = vec3(0.0);
                    """
                    grade+=water_glints('remGlints','remSurface','remRay').encode()
                    grade+=b"""
                        albedo.rgb += remLimitGlints(remGlints);
                    }
                    """
                data = data[:pos] + grade + data[pos:]
            if name in (
                "shaders/program/gbuffers_textured.glsl",
                "shaders/program/gbuffers_entities.glsl",
            ):
                # 在线性光照阶段加自发光，留给 BSL 后续的泛光与色调映射处理。
                anchor = b"#if ALPHA_BLEND == 0"
                target = b"albedo.rgb = sqrt(max(albedo.rgb, vec3(0.0)));"
                pos = data.rindex(anchor, 0, data.index(target))
                if "textured" in name:
                    light = b"""
                    if (lmCoord.x > 0.90 && abs(lmCoord.y - 0.93333) < 0.012) {
                        vec3 hue = pow(max(color.rgb, vec3(0.0)), vec3(2.4));
                        albedo.rgb += hue * (2.0 + 6.5 * smoothstep(0.16, 0.82, albedo.a));
                    }
                    """
                else:
                    light = b"""
                    if (lmCoord.x > 0.90) {
                        vec3 keyTex = texture2D(texture, texCoord).rgb;
                        vec3 hue = keyTex.b > keyTex.r ? vec3(0.035,0.78,1.0) : vec3(1.0,0.42,0.048);
                        albedo.rgb += hue * 3.6 * lmCoord.y;
                    }
                    """
                data = data[:pos] + light + data[pos:]
            if name in ("shaders/lib/atmospherics/clouds.glsl", "shaders/lib/lighting/shadows.glsl"):
                data = cloud_clock(data)
            if hdr and name in ("shaders/program/composite5.glsl", "shaders/program/final.glsl"):
                data = hdr_transform(name, data, hdr)
            if name == "shaders/shaders.properties":
                data += props + b"\nalphaTest.gbuffers_particles=GREATER 0.01\n"
            dst.writestr(name, data)
    select_shader(game, PACK)
