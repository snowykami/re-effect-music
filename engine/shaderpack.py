"""只在本机预览目录生成派生光影，保留原始 BSL。"""

from pathlib import Path
from stage import select_shader
from zipfile import ZipFile, ZIP_DEFLATED

BASE = "BSL_v10.1.10.zip"
PACK = "REM-Midnight.zip"


def prepare(game, dream=False, *, source=None):
    folder = game / "shaderpacks"
    base = source or folder / BASE
    if not base.is_file():
        raise SystemExit(f"本地预览需要 BSL 原包，请放到 {base}")
    effect = Path(__file__).with_name("aurora.glsl").read_bytes()
    with (
        ZipFile(base) as src,
        ZipFile(folder / PACK, "w", ZIP_DEFLATED) as dst,
    ):
        for name in src.namelist():
            data = src.read(name)
            # 逐帧导出时按成片秒数驱动风、叶影与水波，交互预览沿用 BSL 时钟。
            if name.startswith("shaders/program/") and name.endswith(".glsl"):
                for source in (b"frameTimeCounter", b"float(worldTime) * 0.05"):
                    old = b"float time = " + source + b" * ANIMATION_SPEED;"
                    data = data.replace(
                        old,
                        b"uniform float remStageSeconds;\nfloat time = "
                        b"(remStageSeconds >= 0.0 ? remStageSeconds : "
                        + source
                        + b") * ANIMATION_SPEED;",
                    )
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
                lights=b"".join(f"uniform vec4 remLight{i};\n".encode() for i in range(16))
                data=data[:pos]+lights+Path(__file__).with_name("water.glsl").read_bytes()+data[pos:]
            if name == "shaders/lib/settings.glsl":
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
                    grade+=b"".join(f"remGlints += remGlint(remSurface,remRay,remLight{i});\n".encode() for i in range(16))
                    grade+=b"""
                        albedo.rgb += min(remGlints,vec3(1.5));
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
            if name == "shaders/shaders.properties":
                data += b"\nalphaTest.gbuffers_particles=GREATER 0.01\n"
            dst.writestr(name, data)
    select_shader(game, PACK)
