"""作品发现与设备本地配置，列举作品时不依赖 Java 或 MC。"""
import json
import os
from pathlib import Path
import re
import sys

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
