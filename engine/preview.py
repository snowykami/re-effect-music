"""在独立客户端运行预览或实机冒烟测试。"""

from pathlib import Path
import shaderpack
import stage
import encoding
import argparse, json, math, shutil, subprocess, tempfile
import os, sys
from workspace import (
    root,
    out,
    select,
    slug,
    project,
    list_projects,
    game_dir,
    tagged_out_path,
    prune_temp_dirs,
)
from runtime import discover
from build import compile_to, prepare

parser = argparse.ArgumentParser()
parser.add_argument("workspace", nargs="?", help="作品目录名")
parser.add_argument("--list", action="store_true", help="列出工作区")
parser.add_argument("--last", action="store_true", help="打开上次启动的工作区")
parser.add_argument("--doctor", action="store_true", help="检查本机路径和当前作品")
parser.add_argument("--rebuild", action="store_true", help="重新编译模组并准备作品数据")
parser.add_argument(
    "--stage-shader", action="store_true", help="预览分发版 REM-Stage 光影"
)
parser.add_argument(
    "--watch", action="store_true", help="监控作品与光影源码，隔离预览还同步地图差异"
)
parser.add_argument("--dream", action="store_true", help="在独立实例试用蓝紫柔光")
parser.add_argument(
    "--effects",
    metavar="效果",
    help="开发预览光影，默认 fast，可填 full 或要开启的 shadows,reflections,clouds",
)
parser.add_argument("--test", action="store_true", help="在临时存档实测")
parser.add_argument(
    "--isolated", action="store_true", help="在独立临时目录启动带音频的预览副本"
)
parser.add_argument(
    "--warmup",
    type=float,
    default=None,
    help="分段导出前预跑的秒数，正式默认 2 秒，--draft 默认 0.5 秒",
)
parser.add_argument(
    "--draft",
    action="store_true",
    help="快速审片导出：默认使用 fast 光影、12 区块视距与 0.5 秒预热（仅用于预览）",
)
parser.add_argument(
    "--backend",
    choices=("opengl", "vulkan"),
    help="为独立导出实例指定图形后端，macOS 导出默认优先 vulkan",
)
parser.add_argument("--at", type=float, default=0, help="打开时定位到指定秒数")
parser.add_argument("--track", help="逐帧导出或截图时用于绘制特效的音轨标识")
parser.add_argument(
    "--encoder",
    choices=["auto", "cpu", "videotoolbox", "nvenc"],
    default="auto",
    help="自动探测 macOS VideoToolbox 或其他平台 NVENC，失败时使用软件编码",
)
parser.add_argument(
    "--background", action="store_true", help="进入演出后隐藏导出窗口，终端显示进度"
)
parser.add_argument(
    "--render", type=int, metavar="FRAMES", help="在隔离实例逐帧导出，默认 1080p60"
)
parser.add_argument("--stage", type=Path, help="在独立预览中使用指定的候选存档")
quality = parser.add_mutually_exclusive_group()
quality.add_argument(
    "--uhd",
    action="store_true",
    help="4K 120 帧（宽度固定 3840，高度随 --aspect 自动匹配），HEVC Main 10",
)
quality.add_argument(
    "--qhd",
    action="store_true",
    help="2K 60 帧（高度固定 1440，宽度随 --aspect 自动匹配），H.264",
)
quality.add_argument("--master", action="store_true", help="2K 120 帧 RGB 无损母版")
parser.add_argument(
    "--aspect",
    choices=("16:9", "1.85:1", "2:1", "2.35:1", "21:9"),
    default="16:9",
    help="画面宽高比：默认 16:9，可选 1.85:1、2:1、2.35:1 或 21:9",
)
parser.add_argument(
    "--hdr",
    nargs="?",
    const="hlg",
    choices=("hlg", "pq"),
    help="导出 16-bit 源缓冲真 10-bit HDR 视频（默认推荐 hlg 激发 XDR 1000nits 且兼容多平台，可选 pq 即 HDR10）",
)
parser.add_argument(
    "--stills",
    type=float,
    nargs="+",
    metavar="SEC",
    help="按指定秒数依次截取游戏画面 PNG",
)
parser.add_argument(
    "-o",
    "--output",
    type=Path,
    help="直接将导出的预览画面或截图保存到目标路径（自动带 preview- 前缀）并立即回收临时实例",
)
parser.add_argument("--morph", type=Path, help="临时使用指定的粒子变形 JSON")
parser.add_argument("--props", action="store_true", help="启用作品提供的道具展示机位")
args = parser.parse_args()
if args.output is not None and args.render is None and not args.stills:
    parser.error("--output 仅用于 --render 或 --stills")
if args.stills:
    if (
        args.render is not None
        or args.at
        or any(not math.isfinite(t) or t < 0 for t in args.stills)
    ):
        parser.error("截图需指定有效秒数，不与 --render 或 --at 并用")
    args.at = args.stills[0]
    args.render = len(args.stills)
    args.warmup = 0.0
if args.draft and not args.render:
    parser.error("--draft 仅用于 --render 或 --stills")
if args.draft and args.master:
    parser.error("--draft 不可与 --master 无损母版并用")
if args.hdr and (args.stills or args.master or args.stage_shader or args.test):
    parser.error(
        "--hdr 仅用于本地 BSL 光影的实时预览或视频逐帧导出，不与 --stills、--master、--stage-shader 或 --test 并用"
    )
if args.effects is not None and (
    args.test or (args.render is not None and not args.draft)
):
    parser.error(
        "--effects 仅用于开发预览或 --draft 快速导出，测试和正式导出始终使用完整光影"
    )
disabled = set()
if (args.render is None and not args.test) or args.draft:
    default = (
        "fast"
        if args.draft
        else ("full" if args.dream else os.getenv("REM_PREVIEW_EFFECTS"))
    )
    try:
        disabled = shaderpack.preview_disabled(
            args.effects if args.effects is not None else default
        )
    except ValueError as error:
        parser.error(str(error))
if args.backend and not args.render:
    parser.error("--backend 仅用于逐帧导出")
if args.background and not args.render:
    parser.error("--background 仅用于逐帧导出")
if args.list:
    list_projects()
    raise SystemExit()
config = select(args.workspace, args.last, interactive=True)
info = project(config)
if args.track is not None:
    if not args.render:
        parser.error("--track 仅用于 --render 或 --stills")
    if args.track not in info["tracks"]:
        parser.error("可选音轨为 " + ", ".join(info["tracks"]))
name = slug(config)
save = info.get("save", name)
data = out / "rem" / name
template = out / "maps" / info.get("map", name)
env = discover()
base, version, meta, jdk, cp = env.base, env.version, env.meta, env.jdk, env.cp
if args.doctor:
    print(
        f"作品 {name}\nJDK {jdk.parent}\nMC {base}\n版本 {env.profile}\n实例 {version}\n地图 {template}\n存档 {game_dir(config) / 'saves' / save}"
    )
    for pattern in ("iris-fabric-*.jar", "sodium-*.jar", "fabric-api-*.jar"):
        print(pattern, next((version / "mods").glob(pattern), "未找到"))
    print(
        "本地光影",
        shaderpack.PACK,
        "原包",
        version / "shaderpacks" / shaderpack.BASE,
        (version / "shaderpacks" / shaderpack.BASE).is_file(),
    )
    raise SystemExit()
try:
    scale = float(
        os.getenv("REM_WINDOW_SCALE") or (2 if sys.platform == "darwin" else 1)
    )
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError
except ValueError:
    parser.error("REM_WINDOW_SCALE 必须是正数")
if args.dream:
    args.isolated = True
resolutions = {
    "16:9": {
        "fhd": (1920, 1080, 60),
        "qhd": (2560, 1440, 60),
        "master": (2560, 1440, 120),
        "uhd": (3840, 2160, 120),
    },
    "1.85:1": {
        "fhd": (2000, 1080, 60),
        "qhd": (2664, 1440, 60),
        "master": (2664, 1440, 120),
        "uhd": (3840, 2076, 120),
    },
    "2:1": {
        "fhd": (2160, 1080, 60),
        "qhd": (2880, 1440, 60),
        "master": (2880, 1440, 120),
        "uhd": (3840, 1920, 120),
    },
    "2.35:1": {
        "fhd": (2540, 1080, 60),
        "qhd": (3384, 1440, 60),
        "master": (3384, 1440, 120),
        "uhd": (3840, 1632, 120),
    },
    "21:9": {
        "fhd": (2560, 1080, 60),
        "qhd": (3440, 1440, 60),
        "master": (3440, 1440, 120),
        "uhd": (3840, 1620, 120),
    },
}
tier = (
    "uhd" if args.uhd else ("master" if args.master else ("qhd" if args.qhd else "fhd"))
)
width, height, fps = resolutions[args.aspect][tier]
if (args.master or args.qhd or args.uhd) and not args.render:
    parser.error("所选画质需要指定 --render 帧数")
if args.stage:
    if args.test or not (args.stage / "level.dat").is_file():
        parser.error("请提供有效的候选存档目录，不能与测试并用")
    args.isolated = True
if args.render is not None:
    if args.render < 1 or args.test:
        parser.error("导出需要正帧数且不可与测试同时使用")
    args.isolated = True
if not math.isfinite(args.at) or args.at < 0:
    parser.error("起始秒数必须是非负有限数")
if args.stage_shader and (args.render or args.dream or args.effects is not None):
    parser.error("REM-Stage 仅用于交互预览和测试，不支持本地 BSL 选项")
if args.watch and (args.render or args.test or args.stage):
    parser.error("--watch 仅用于交互预览，不与候选存档、测试或导出并用")
test = args.test
if test and info.get("testProbe") not in ("Probe", "CutProbe"):
    parser.error("当前作品未配置实机测试")
print("当前作品", name, flush=True)
prune_temp_dirs()
prepare(config, force=args.rebuild)
temp_prefix = (
    "rem-test-" if test else ("rem-preview-" if args.render else "rem-isolated-")
)
game = (
    Path(tempfile.mkdtemp(prefix=temp_prefix))
    if test or args.isolated
    else game_dir(config)
)
print(game, flush=True)
for child in ["mods", "shaderpacks", "config", "rem"]:
    (game / child).mkdir(exist_ok=True, parents=True)
for pattern in ("iris-fabric-*.jar", "sodium-*.jar", "fabric-api-*.jar"):
    if not any((version / "mods").glob(pattern)):
        parser.error(f"实例缺少 {pattern}，请检查 REM_MC_INSTANCE")
for path in (version / "mods").glob("*.jar"):
    if path.name.startswith(("iris-", "sodium-", "fabric-api-")):
        dest = game / "mods" / path.name
        if dest.is_symlink() and dest.resolve() != path.resolve():
            parser.error(f"实例依赖链接已失效，请检查 {dest}")
        if not dest.is_symlink() and (
            not dest.exists() or dest.stat().st_mtime_ns != path.stat().st_mtime_ns
        ):
            shutil.copy2(path, dest)
for jar in ("rem-engine.jar", info["id"].replace("_", "-") + ".jar"):
    shutil.copyfile(out / jar, game / "mods" / jar)
extra = ["-Drem.props=true"] if args.props else []
if (args.watch and args.isolated) or (test and info["testProbe"] == "CutProbe"):
    extra.append("-Drem.liveBlocks=true")
if args.morph:
    if not args.morph.is_file():
        parser.error("找不到粒子变形文件")
    extra.append(f"-Drem.morph={args.morph.resolve()}")
sources = []
if args.render:
    warmup_sec = (0.5 if args.draft else 2.0) if args.warmup is None else args.warmup
    if not math.isfinite(warmup_sec) or warmup_sec < 0:
        parser.error("预热秒数必须是非负有限数")
    warmup = math.floor(min(warmup_sec, args.at) * fps + 1e-8)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        parser.error("导出需要 FFmpeg")
    encoder = args.encoder
    if args.master and encoder not in ("auto", "cpu"):
        parser.error("RGB 无损母版需要软件编码")
    if encoder == "auto":
        encoder = (
            "cpu"
            if args.master
            else ("videotoolbox" if sys.platform == "darwin" else "nvenc")
        )
    if args.stills:
        extra.append("-Drem.stills=" + ",".join(map(str, args.stills)))
        encoder = "cpu"
    codec = (
        "png -pix_fmt rgb24"
        if args.stills
        else encoding.options(
            encoder, width, fps, args.master, height=height, hdr=args.hdr
        )
    )
    if encoder != "cpu":
        in_fmt = "rgba64le" if args.hdr else "rgba"
        test_cmd = [
            ffmpeg,
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"color=s={width}x{height}:r={fps},format={in_fmt}",
            "-frames:v",
            "3",
            "-c:v",
            *codec.split(),
            "-f",
            "null",
            "-",
        ]
        if subprocess.run(test_cmd, capture_output=True).returncode:
            if args.encoder != "auto":
                parser.error(f"当前设备或 FFmpeg 不支持 {encoder} 的所选画质")
            print("硬件编码不可用，使用软件编码")
            codec = encoding.options("cpu", width, fps, height=height, hdr=args.hdr)
    print(
        "视频编码",
        codec.split()[0],
        *(["HDR-" + args.hdr.upper()] if args.hdr else []),
        flush=True,
    )
    sources = list((root / "engine/render").rglob("*.java"))
    visual_track = args.track or info["tracks"][0]
    (game / "picture.meta.json").write_text(
        json.dumps(
            dict(
                kind="preview",
                workspace=name,
                mode="stills" if args.stills else "render",
                draft=bool(args.draft),
                aspect=args.aspect,
                hdr=args.hdr,
                start=args.at,
                frames=args.render,
                fps=fps,
                width=width,
                height=height,
                track=visual_track,
            ),
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    if args.hdr:
        extra += ["-Drem.hdr=true", f"-Drem.hdrMode={args.hdr}"]
    extra += [
        f"-Drem.exportTrack={visual_track}",
        f"-Drem.frames={args.render}",
        f"-Drem.warmup={warmup}",
        f"-Drem.outputStart={args.at}",
        f"-Drem.background={str(args.background).lower()}",
        f"-Drem.ffmpeg={ffmpeg}",
        f"-Drem.width={width}",
        f"-Drem.height={height}",
        f"-Drem.fps={fps}",
        f"-Drem.codec={codec}",
    ]
world = game / "saves" / save
if not world.exists():
    source = args.stage or template
    if not (source / "level.dat").is_file():
        parser.error(f"请先生成地图 {source} 或通过 --stage 指定存档")
    shutil.copytree(source, world)
pack_name = stage.PACK if args.stage_shader else shaderpack.PACK
if args.stage_shader:
    stage.shader(game / "shaderpacks" / pack_name, stage.moon_config(config, info))
    stage.select_shader(game, pack_name)
    extra.append("-Drem.stageShader=true")
else:
    print(
        "本地光影",
        (
            "已关闭 "
            + "、".join(v[0] for k, v in shaderpack.FEATURES.items() if k in disabled)
            if disabled
            else "完整效果"
        )
        + (f" · HDR ({args.hdr.upper()} 1000nits)" if args.hdr else ""),
        flush=True,
    )
    shaderpack.prepare(
        game,
        dream=args.dream,
        exporting=bool(args.render),
        moon=stage.moon_config(config, info),
        source=version / "shaderpacks" / shaderpack.BASE,
        disabled=disabled,
        hdr=args.hdr,
    )
if not args.render and not test:
    hot = data / "hot"
    hot.mkdir(exist_ok=True)
    (hot / "options.json").write_text(
        json.dumps(
            dict(disabled=sorted(disabled), dream=args.dream, stage=args.stage_shader, hdr=args.hdr)
        )
    )
    if args.hdr:
        extra += ["-Drem.hdr=true", "-Drem.liveHdr=true", f"-Drem.hdrMode={args.hdr}"]
opts = game / "options.txt"
if not opts.exists():
    initial_view = (
        12
        if args.draft
        else (int(info.get("exportViewDistance", 32)) if args.render else 32)
    )
    extra.append(f"-Drem.initialView={initial_view}")
    opts.write_text(
        "version:5023\nlang:zh_cn\nonboardAccessibility:false\ntutorialStep:none\npauseOnLostFocus:false\nsoundCategory_master:0.0\n"
    )
if args.render:
    selected_backend = args.backend or ("vulkan" if sys.platform == "darwin" else None)
    with opts.open("a") as f:
        if selected_backend:
            f.write(f'preferredGraphicsBackend:"{selected_backend}"\n')
        f.write("chatVisibility:2\nenableVsync:false\nmaxFps:260\n")
elif args.hdr:
    # 实时窗口 HDR 依赖 Vulkan Swapchain 色彩空间扩展，自动切至 vulkan 后端。
    lines = [
        line for line in opts.read_text(encoding="utf-8").splitlines()
        if not line.startswith("preferredGraphicsBackend:")
    ]
    lines.append('preferredGraphicsBackend:"vulkan"')
    opts.write_text("\n".join(lines) + "\n", encoding="utf-8")
if test and info["testProbe"] == "Probe":
    folder = game / "rem" / name
    folder.mkdir()
    for file in ("show.json", "original.pcm", "mix.pcm"):
        shutil.copyfile(data / file, folder / file)
    with (folder / "piano.pcm").open("wb") as f:
        f.truncate((data / "piano.pcm").stat().st_size)
else:
    # 直接指定数据目录，Windows 无需创建符号链接也能热加载。
    extra.append(f"-Drem.dataRoot={data.parent}")
    reload_dir = out
    if test:
        reload_dir = game / "reload"
        reload_dir.mkdir()
        jar = info["id"].replace("_", "-") + ".jar"
        shutil.copyfile(game / "mods" / jar, reload_dir / jar)
        shutil.copyfile(game / "mods/rem-engine.jar", reload_dir / "rem-engine.jar")
        extra.append(f"-Drem.hot={reload_dir}")
    extra.append(f"-Drem.outDir={reload_dir}")
    if args.render:
        score = json.loads((data / "show.json").read_text(encoding="utf-8"))
        if (
            max(args.stills) if args.stills else args.at + (args.render - 1) / fps
        ) > score["keys"][-1]["t"]:
            parser.error("导出范围超过演出时长")
helper = info["testProbe"] if test else "Boot"
with tempfile.TemporaryDirectory() as temp:
    classes = Path(temp)
    compile_to(
        classes,
        [root / "engine/test/rem/client" / (helper + ".java"), *sources],
        os.pathsep + str(out / "rem-engine.jar"),
    )
    if args.render:
        (classes / "export.mixins.json").write_text(
            json.dumps(
                dict(
                    required=True,
                    package="rem.export",
                    client=[
                        "RenderHook",
                        "HiddenSurface",
                        "ExportMouse",
                        "StageAtlas",
                        "StageSprite",
                        "StageAmbience",
                    ],
                    injectors=dict(defaultRequire=1),
                )
            )
        )
    (classes / "fabric.mod.json").write_text(
        json.dumps(
            dict(
                schemaVersion=1,
                id="rem_launcher",
                version="1.0",
                environment="client",
                mixins=["export.mixins.json"] if args.render else [],
                entrypoints={"client": ["rem.client." + helper]},
            )
        )
    )
    subprocess.run(
        [jdk / "jar", "cf", game / "mods/launcher.jar", "-C", classes, "."], check=True
    )
log = game / "preview.log"
if not test and not args.render:
    (out / "last-workspace").write_text(name, encoding="utf-8")
with log.open("w") as stream:
    command = [
        jdk / "java",
        *(["-XstartOnFirstThread"] if sys.platform == "darwin" else []),
        *(["-XX:MaxRAMPercentage=35"] if args.render else ["-Xmx3G"]),
        *extra,
        f"-Drem.start={max(0, args.at - warmup / fps) if args.render else args.at}",
        f"-Drem.save={save}",
        "-cp",
        cp,
        meta["mainClass"],
        "--username",
        "REMPreview",
        "--version",
        "26.3",
        "--gameDir",
        game,
        "--assetsDir",
        base / "assets",
        "--assetIndex",
        meta["assets"],
        "--accessToken",
        "0",
        "--width",
        str(round(width / scale)),
        "--height",
        str(round(height / scale)),
    ]
    if args.render:
        print(f"正在准备 {width}×{height} · {fps} fps，共 {args.render} 帧", flush=True)
        with subprocess.Popen(
            command,
            cwd=game,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        ) as proc:
            for line in proc.stdout:
                stream.write(line)
                if "REM progress " in line:
                    stream.flush()
                    status = line.split("REM progress ", 1)[1].strip()
                    print(
                        status.ljust(86),
                        end="\r" if sys.stdout.isatty() else "\n",
                        flush=True,
                    )
            print()
            if proc.wait():
                raise RuntimeError(f"画面导出中断，请查看 {log}")
    else:
        watcher = None
        if args.watch:
            watch_args = ["--world-dir", game] if args.isolated else []
            watcher = subprocess.Popen(
                [sys.executable, root / "engine/watch.py", name, *watch_args], cwd=root
            )
        try:
            subprocess.run(
                command,
                cwd=game,
                stdout=stream,
                stderr=subprocess.STDOUT,
                timeout=180 if test else None,
                check=True,
            )
        finally:
            if watcher:
                watcher.terminate()
                watcher.wait()
                (data / "hot/watch.status").unlink(missing_ok=True)
report = log.read_text(encoding="utf-8", errors="replace")
if (
    args.render
    and args.backend
    and f"using graphics backend {args.backend}," not in report.lower()
):
    raise RuntimeError(f"未确认启用指定的图形后端 {args.backend}，请检查 {log}")
if f"Using shaderpack: {pack_name}" not in report or "disabling shaders" in report:
    raise RuntimeError(f"{pack_name} 未正常加载，请查看 {log}")
if args.render and f"REM exported {args.render}" not in report:
    raise RuntimeError(log)
if args.stills:
    shots = []
    for i, t in enumerate(args.stills, 1):
        shot = game / f"shot-{i:03}.png"
        if not shot.is_file():
            raise RuntimeError(f"缺少截图 {shot}")
        shots.append((t, shot))
    if args.output is not None:
        dest_dir = tagged_out_path(args.output, release=False)
        dest_dir.mkdir(parents=True, exist_ok=True)
        for t, shot in shots:
            dest = dest_dir / shot.name
            shutil.move(shot, dest)
            print(f"{t:.3f} 秒  {dest}")
        shutil.rmtree(game, ignore_errors=True)
    else:
        for t, shot in shots:
            print(f"{t:.3f} 秒  {shot}")
    raise SystemExit()
if args.render:
    picture = game / "picture.mp4"
    if shutil.which("ffprobe"):
        video = json.loads(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-select_streams",
                    "v:0",
                    "-show_streams",
                    "-of",
                    "json",
                    picture,
                ]
            )
        )["streams"][0]
        if (
            video["width"],
            video["height"],
            video["avg_frame_rate"],
            int(video["nb_frames"]),
        ) != (width, height, f"{fps}/1", args.render):
            raise RuntimeError(
                f"输出尺寸、帧率或帧数不符，请检查 {game / 'export.log'}"
            )
    if info.get("trackVisuals"):
        picture.with_suffix(".track").write_text(visual_track, encoding="utf-8")
    if args.output is not None:
        if args.output.suffix.lower() in (".mp4", ".mov"):
            dest = tagged_out_path(args.output, release=False)
        else:
            dest_dir = tagged_out_path(args.output, release=False)
            dest = dest_dir / f"preview-{name}-{height}p{fps}.mp4"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(picture, dest)
        if picture.with_suffix(".track").is_file():
            shutil.move(picture.with_suffix(".track"), dest.with_suffix(".track"))
        if (game / "picture.meta.json").is_file():
            shutil.move(game / "picture.meta.json", dest.with_suffix(".meta.json"))
        shutil.rmtree(game, ignore_errors=True)
        print("画面导出完成", dest, flush=True)
    else:
        print("画面导出完成", picture, flush=True)
if test and "REM passed" not in report:
    raise RuntimeError(log)

if test and helper == "CutProbe":
    for result in (
        "机位已更新",
        "音轨偏好已更新",
        "光影已更新",
        "粒子图集已更新",
        "地图增量验证通过",
        "实机作品 JAR 热重载验证通过",
    ):
        if result not in report:
            raise RuntimeError(f"缺少{result}，请检查 {log}")
    for line in report.splitlines():
        if "REM cut " in line or "已更新" in line or "验证通过" in line:
            print(line)
    shutil.rmtree(game, ignore_errors=True)
elif test:
    images = sorted((game / "screenshots").glob("*.png"))
    shots_dir = out / "preview-shots"
    shots_dir.mkdir(exist_ok=True)
    names = [
        "intro-chord",
        "bridge",
        "shortcuts",
        "transition",
        "islands",
        "river",
        "rain",
        "drop",
        "rise",
        "opening",
        "turn",
        "hit-a",
        "flight",
        "afterglow",
        "approach",
        "hit-b",
        "twins",
        "crossing",
        "returning",
        "white-key",
        "piano",
    ]
    assert len(images) == len(names)
    for shot_name, shot in zip(names, images):
        shutil.copyfile(shot, shots_dir / f"{shot_name}.png")
    shutil.rmtree(game, ignore_errors=True)
elif args.isolated and not args.render:
    shutil.rmtree(game, ignore_errors=True)
