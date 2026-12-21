"""在独立客户端运行预览或实机冒烟测试。"""

from pathlib import Path
import shaderpack
import argparse, json, math, shutil, subprocess, tempfile
import os, sys
from workspace import root, out, select, slug, project, list_projects, game_dir
from runtime import discover
from build import compile_to, prepare

parser = argparse.ArgumentParser()
parser.add_argument('workspace',nargs='?',help='作品目录名')
parser.add_argument('--list',action='store_true',help='列出工作区')
parser.add_argument('--last',action='store_true',help='打开上次启动的工作区')
parser.add_argument('--doctor',action='store_true',help='检查本机路径和当前作品')
parser.add_argument('--rebuild',action='store_true',help='重新编译模组并准备作品数据')
parser.add_argument("--dream", action="store_true", help="在独立实例试用蓝紫柔光")
parser.add_argument("--test", action="store_true", help="在临时存档实测")
parser.add_argument(
    "--isolated", action="store_true", help="在独立临时目录启动带音频的预览副本"
)
parser.add_argument("--at", type=float, default=0, help="打开时定位到指定秒数")
parser.add_argument("--background", action="store_true", help="进入演出后隐藏导出窗口，终端显示进度")
parser.add_argument(
    "--render", type=int, metavar="FRAMES", help="在隔离实例逐帧导出，默认 1080p60"
)
parser.add_argument("--stage", type=Path, help="在独立预览中使用指定的候选存档")
quality = parser.add_mutually_exclusive_group()
quality.add_argument("--uhd", action="store_true", help="3840×2160 120 帧，HEVC 50 Mbps")
quality.add_argument("--qhd", action="store_true", help="2560×1440 60 帧，H.264 目标 50 Mbps")
quality.add_argument(
    "--master", action="store_true", help="2560×1440 120 帧，RGB 无损母版"
)
args = parser.parse_args()
if args.background and not args.render:
    parser.error("--background 仅用于逐帧导出")
if args.list:
    list_projects()
    raise SystemExit()
config=select(args.workspace,args.last,interactive=True)
info=project(config)
name=slug(config)
save=info.get('save',name)
data=out/'rem'/name
template=out/'maps'/info.get('map',name)
env=discover()
base,version,meta,jdk,cp=env.base,env.version,env.meta,env.jdk,env.cp
if args.doctor:
    print(f'作品 {name}\nJDK {jdk.parent}\nMC {base}\n版本 {env.profile}\n实例 {version}\n地图 {template}\n存档 {game_dir(config)/"saves"/save}')
    for pattern in ('iris-fabric-*.jar','sodium-*.jar','fabric-api-*.jar','replaymod-*.jar'):
        print(pattern, next((version/'mods').glob(pattern),'未找到'))
    print('本地光影',shaderpack.PACK,'原包',version/'shaderpacks'/shaderpack.BASE,(version/'shaderpacks'/shaderpack.BASE).is_file())
    raise SystemExit()
try:
    scale=float(os.getenv('REM_WINDOW_SCALE') or (2 if sys.platform=='darwin' else 1))
    if not math.isfinite(scale) or scale<=0:
        raise ValueError
except ValueError:
    parser.error('REM_WINDOW_SCALE 必须是正数')
if args.dream:
    args.isolated = True
width, height, fps = (
    (3840, 2160, 120) if args.uhd
    else (2560, 1440, 120)
    if args.master
    else (2560, 1440, 60)
    if args.qhd
    else (1920, 1080, 60)
)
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
test = args.test
if test and info.get('testProbe')!='Probe':
    parser.error('当前作品未配置实机测试')
print('当前作品',name,flush=True)
prepare(config, force=args.rebuild)
game = (
    Path(tempfile.mkdtemp(prefix="rem-director-"))
    if test or args.isolated
    else game_dir(config)
)
print(game, flush=True)
for child in ["mods", "shaderpacks", "config", "rem"]:
    (game / child).mkdir(exist_ok=True, parents=True)
for pattern in ("iris-fabric-*.jar","sodium-*.jar","fabric-api-*.jar"):
    if not any((version/"mods").glob(pattern)):
        parser.error(f"实例缺少 {pattern}，请检查 REM_MC_INSTANCE")
for path in (version/"mods").glob("*.jar"):
    if path.name.startswith(("iris-", "sodium-", "fabric-api-")):
        dest=game/"mods"/path.name
        if dest.is_symlink() and dest.resolve()!=path.resolve():
            parser.error(f'实例依赖链接已失效，请检查 {dest}')
        if not dest.is_symlink() and (not dest.exists() or dest.stat().st_mtime_ns!=path.stat().st_mtime_ns):
            shutil.copy2(path,dest)
for jar in ("rem-engine.jar",info["id"].replace("_","-")+".jar"):
    shutil.copyfile(out/jar,game/"mods"/jar)
extra = []
sources = []
if args.render:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        parser.error("导出需要 FFmpeg")
    replay = next((version / "mods").glob("replaymod-*.jar"),None)
    if not replay:
        parser.error("导出需要在所选实例的 mods 目录安装 Replay Mod")
    shutil.copy2(replay,game/"mods"/replay.name)
    (game / "config/replaymod.json").write_text(
        json.dumps(dict(recording=dict(recordSingleplayer=False, indicator=False)))
    )
    sources = list((root / "engine/render").rglob("*.java"))
    extra = [
        f"-Drem.frames={args.render}",
        f"-Drem.background={str(args.background).lower()}",
        f"-Drem.ffmpeg={ffmpeg}",
        f"-Drem.width={width}",
        f"-Drem.height={height}",
        f"-Drem.fps={fps}",
        f"-Drem.lossless={str(args.master).lower()}",
        f"-Drem.videotoolbox={str(sys.platform=='darwin').lower()}",
    ]
world=game/"saves"/save
if not world.exists():
    source=args.stage or template
    if not (source/'level.dat').is_file():
        parser.error(f'请先生成地图 {source} 或通过 --stage 指定存档')
    shutil.copytree(source,world)
shaderpack.prepare(game, dream=args.dream, source=version/'shaderpacks'/shaderpack.BASE)
opts = game / "options.txt"
if not opts.exists():
    extra.append("-Drem.initialView=32")
    opts.write_text(
        "version:5023\nlang:zh_cn\nonboardAccessibility:false\ntutorialStep:none\npauseOnLostFocus:false\nsoundCategory_master:0.0\n"
    )
if args.render:
    with opts.open("a") as f:
        f.write("chatVisibility:2\nenableVsync:false\nmaxFps:260\n")
if test:
    folder=game/'rem'/name
    folder.mkdir()
    for file in ('show.json','original.pcm','mix.pcm'):
        shutil.copyfile(data/file,folder/file)
    with (folder/'piano.pcm').open('wb') as f:
        f.truncate((data/'piano.pcm').stat().st_size)
else:
    # 直接指定数据目录，Windows 无需创建符号链接也能热加载。
    extra.append(f"-Drem.dataRoot={data.parent}")
    if args.render:
        score=json.loads((data/'show.json').read_text(encoding='utf-8'))
        if args.at+(args.render-1)/fps>score['keys'][-1]['t']:
            parser.error('导出范围超过演出时长')
helper = "Probe" if test else "Boot"
with tempfile.TemporaryDirectory() as temp:
    classes = Path(temp)
    compile_to(
        classes,
        [root / "engine/test/rem/client" / (helper + ".java"), *sources],
        os.pathsep + str(out / "rem-engine.jar") + (os.pathsep + str(replay) if args.render else ""),
    )
    if args.render:
        (classes / "export.mixins.json").write_text(
            json.dumps(
                dict(
                    required=True,
                    package="rem.export",
                    client=["RenderHook", "WriterAccess", "ExportMouse"],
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
    (out/'last-workspace').write_text(name,encoding='utf-8')
with log.open("w") as stream:
    command = [
            jdk / "java",
            *(["-XstartOnFirstThread"] if sys.platform=="darwin" else []),
            "-Xmx3G",
            *extra,
            f"-Drem.start={args.at}",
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
            str(round(width/scale)),
            "--height",
            str(round(height/scale)),
        ]
    if args.render:
        print(f"正在准备 {width}×{height} · {fps} fps，共 {args.render} 帧", flush=True)
        with subprocess.Popen(command, cwd=game, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, encoding="utf-8", errors="replace") as proc:
            for line in proc.stdout:
                stream.write(line)
                if "REM progress " in line:
                    stream.flush()
                    status=line.split("REM progress ",1)[1].strip()
                    print(status.ljust(86), end="\r" if sys.stdout.isatty() else "\n", flush=True)
            print()
            if proc.wait():
                raise RuntimeError(f"画面导出中断，请查看 {log}")
    else:
        subprocess.run(command, cwd=game, stdout=stream, stderr=subprocess.STDOUT,
                       timeout=180 if test else None, check=True)
report=log.read_text(encoding='utf-8',errors='replace')
if f'Using shaderpack: {shaderpack.PACK}' not in report or 'disabling shaders' in report:
    raise RuntimeError(f'REM-Midnight 未正常加载，请查看 {log}')
if args.render and f"REM exported {args.render}" not in report:
    raise RuntimeError(log)
if args.render:
    print("画面导出完成",game/"picture.mp4",flush=True)
if test and "REM passed" not in report:
    raise RuntimeError(log)

if test:
    images = sorted((game / "screenshots").glob("*.png"))
    (out / "shots").mkdir(exist_ok=True)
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
    for name, shot in zip(names, images):
        shutil.copyfile(shot, out / "shots" / f"{name}.png")
