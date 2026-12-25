"""作品发现与设备本地配置，列举作品时不依赖 Java 或 MC。"""
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time

root = Path(__file__).resolve().parents[1]
out = root / 'engine/out'

def load_env(path):
    if not path.is_file():
        return
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        key, sep, value = line.partition('=')
        key, value = key.strip(), value.strip()
        if not sep or not re.fullmatch(r'[A-Za-z_]\w*', key):
            raise SystemExit(f'{path} 中的配置项无效：{key}')
        if value[:1] in ('"', "'") and value.endswith(value[0]):
            value = value[1:-1]
        # 平台凭据仅由素材工具按需读取，不传给游戏和构建子进程。
        if value and key not in {"BILIBILI_COOKIE", "NCM_COOKIE"}:
            os.environ.setdefault(key, value)

load_env(root / '.env')

def configured(key):
    value = os.getenv(key)
    return (root / Path(os.path.expandvars(value)).expanduser()).resolve() if value else None

def resource(key, candidates):
    override = configured(key)
    for path in ([override] if override else candidates):
        if path.is_file():
            return path
    raise SystemExit(f'找不到素材，请在 .env 设置 {key} 文件路径')

def music_file(key):
    prefix = Path(os.getenv('ProgramFiles', 'C:/Program Files'))
    bases = [Path('/Applications/MuseScore 4.app/Contents/Resources'),
             prefix/'MuseScore 4/share/mscore', Path('/usr/share/mscore4'),
             Path('/usr/share/mscore'),Path('/usr/local/share/mscore4')]
    rel = 'fonts/BravuraText.otf' if key=='REM_BRAVURA' else 'sound/MS Basic.sf3'
    return resource(key, [base/rel for base in bases])

def projects():
    return sorted((root/'works').glob('*/mod/project.json'))

def slug(config):
    return config.parent.parent.name

def project(config):
    data=json.loads(config.read_text(encoding='utf-8'))
    if not re.fullmatch('[a-z][a-z0-9_-]+',data['id']) or data['id'] in ('rem_engine','rem_launcher'):
        raise SystemExit(f'模组 ID 无效：{config}')
    for name in ('map','save'):
        value=data.get(name,slug(config))
        if not value or value in ('.','..') or re.search(r'[\\/:*?"<>|]',value):
            raise SystemExit(f'{config} 中的 {name} 必须是单个目录名')
    return data

def select(name=None,last=False,interactive=False):
    available={slug(c):c for c in projects()}
    if last:
        if name:
            raise SystemExit('不能同时指定作品和 --last')
        file=out/'last-workspace'
        if not file.is_file():
            raise SystemExit('尚未启动过作品，请先指定作品')
        name=file.read_text(encoding='utf-8').strip()
    name=name or os.getenv('REM_WORKSPACE')
    if not name and len(available)==1:
        return next(iter(available.values()))
    if not name and interactive and sys.stdin.isatty() and available:
        for i,item in enumerate(available,1):
            print(f'{i}. {item}')
        name=input('请选择作品编号或目录名：').strip()
        if name.isdigit() and 1<=int(name)<=len(available):
            name=list(available)[int(name)-1]
    if name not in available:
        raise SystemExit(f'请指定可用作品（{", ".join(available) or "未找到 mod/project.json"}）')
    return available[name]

def list_projects():
    for folder in sorted((root/'works').iterdir()):
        if folder.is_dir():
            config=folder/'mod/project.json'
            print(folder.name, '·', project(config)['name'] if config.is_file() else '尚未配置作品模组')

def game_dir(config):
    info=project(config)
    legacy=out/'director'
    if info.get('legacyDirector') and (legacy/'saves'/info.get('save',slug(config))/'level.dat').is_file():
        return legacy
    return out/'workspaces'/slug(config)

def has_export_prefix(path: Path, prefix: str) -> bool:
    resolved = path.resolve()
    out_resolved = out.resolve()
    if resolved != out_resolved and resolved.is_relative_to(out_resolved):
        top = resolved.relative_to(out_resolved).parts[0]
        if top.startswith(prefix):
            return True
    return path.name.startswith(prefix)

def tagged_out_path(target: Path, release: bool = False) -> Path:
    """确保落盘到 engine/out 的视频/截图产物或其顶层子目录带有 preview- 或 release- 前缀。"""
    prefix = 'release-' if release else 'preview-'
    other = 'preview-' if release else 'release-'
    if has_export_prefix(target, other):
        raise SystemExit(f'输出路径 {target} 的前缀与当前模式（{prefix[:-1]}）冲突')
    if has_export_prefix(target, prefix):
        return target
    resolved = target.resolve()
    out_resolved = out.resolve()
    if resolved != out_resolved and resolved.is_relative_to(out_resolved):
        rel_parts = list(resolved.relative_to(out_resolved).parts)
        rel_parts[0] = prefix + rel_parts[0]
        fixed = out.joinpath(*rel_parts)
    else:
        fixed = target.with_name(prefix + target.name)
    print(f'已自动补齐导出标记前缀：{fixed}', flush=True)
    return fixed

def prune_temp_dirs(max_age_hours: float = 6.0):
    """自动清理系统临时目录中超过指定时长未修改的 REM 孤儿临时实例。"""
    cutoff = time.time() - max_age_hours * 3600
    prefixes = ('rem-preview-', 'rem-director-', 'rem-test-', 'rem-isolated-', 'rem-pack-', 'rem-stage-', 'rem-lyrics-')
    try:
        entries = list(Path(tempfile.gettempdir()).iterdir())
    except OSError:
        return
    for item in entries:
        if not item.name.startswith(prefixes):
            continue
        try:
            if item.is_symlink() or item.stat().st_mtime > cutoff:
                continue
            if item.is_dir():
                shutil.rmtree(item, ignore_errors=True)
            else:
                item.unlink(missing_ok=True)
        except OSError:
            pass
