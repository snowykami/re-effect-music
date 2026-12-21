"""发现本机 JDK 与已安装的 Fabric 26.3 客户端。"""
from functools import lru_cache
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
from types import SimpleNamespace
from workspace import configured

def find_java():
    explicit = configured('REM_JAVA_HOME')
    homes = [explicit] if explicit else [configured('JAVA_HOME')]
    if not explicit:
        exe=shutil.which('javac')
        if exe:
            homes.append(Path(exe).resolve().parents[1])
        for parent in [Path('/Library/Java/JavaVirtualMachines'),Path.home()/'Library/Java/JavaVirtualMachines',
                       Path('/usr/lib/jvm'),Path.home()/'.sdkman/candidates/java',Path.home()/'.jdks',
                       *(Path(os.getenv('ProgramFiles','C:/Program Files'))/d for d in
                         ('Java','Eclipse Adoptium','Zulu','Microsoft','Amazon Corretto'))]:
            homes.extend(sorted(parent.glob('*')))
    suffix='.exe' if os.name=='nt' else ''
    for home in filter(None,homes):
        for folder in (home/'bin', home/'Contents/Home/bin', home):
            if not all((folder/(tool+suffix)).is_file() for tool in ('javac','java','jar')):
                continue
            result=subprocess.run([folder/('javac'+suffix),'-version'],capture_output=True)
            match=re.search(rb'javac (\d+)',result.stdout+result.stderr)
            if match and int(match[1])>=25:
                return folder
    raise SystemExit('未找到 JDK 25 或更高版本，请在 .env 设置 REM_JAVA_HOME')

def mc_roots():
    home=Path.home()
    if configured('REM_MC_HOME'):
        return [configured('REM_MC_HOME')]
    return [home/'.minecraft',home/'Library/Application Support/minecraft',
            Path(os.getenv('APPDATA',home/'AppData/Roaming'))/'.minecraft',
            Path('/Applications/HMCL/.minecraft'),home/'HMCL/.minecraft']

def libraries(base,meta):
    system={'darwin':'osx','win32':'windows'}.get(sys.platform,'linux')
    for item in meta['libraries']:
        allowed='rules' not in item
        for rule in item.get('rules',[]):
            cond=rule.get('os',{})
            if cond.get('name',system)!=system or not re.search(cond.get('arch',''),platform.machine()):
                continue
            if re.search(cond.get('version',''),platform.release()):
                allowed=rule['action']=='allow'
        if not allowed:
            continue
        group,name,release,*extra=item['name'].split(':')
        rel=item.get('downloads',{}).get('artifact',{}).get('path')
        path=base/'libraries'/(rel or Path(group.replace('.','/'))/name/release/('-'.join([name,release,*extra])+'.jar'))
        if path.is_file():
            yield path

@lru_cache(maxsize=1)
def discover():
    requested=os.getenv('REM_MC_VERSION')
    for base in mc_roots():
        versions=base/'versions'
        candidates=[versions/requested] if requested else sorted(versions.glob('*'),key=lambda p:(p.name!='REM-26.3',p.name))
        for folder in candidates:
            file=folder/(folder.name+'.json')
            if not file.is_file():
                continue
            meta=json.loads(file.read_text(encoding='utf-8'))
            parent=meta.get('inheritsFrom')
            if parent:
                inherited=versions/parent/(parent+'.json')
                if not inherited.is_file():
                    continue
                vanilla=json.loads(inherited.read_text(encoding='utf-8'))
                meta={**vanilla,**meta,'libraries':meta.get('libraries',[])+vanilla['libraries']}
            if 'fabric' not in meta.get('mainClass','').lower():
                continue
            if not requested and '26.3' not in (folder.name+' '+str(parent)+' '+str(meta.get('jar',''))) and not any(
                    p.get('version')=='26.3' for p in meta.get('patches',[])):
                continue
            jar=meta.get('jar') or parent or folder.name
            client=versions/jar/(jar+'.jar')
            if not client.is_file():
                client=folder/(folder.name+'.jar')
            instance=configured('REM_MC_INSTANCE') or (folder if (folder/'mods').is_dir() else base)
            if not client.is_file() or not (instance/'mods').is_dir():
                continue
            libs=list(dict.fromkeys([client,*libraries(base,meta)]))
            return SimpleNamespace(base=base,version=instance,profile=folder.name,meta=meta,jdk=find_java(),
                                   libs=libs,cp=os.pathsep.join(map(str,libs)))
    raise SystemExit('未找到可用的 Fabric 26.3 客户端，请设置 REM_MC_HOME、REM_MC_VERSION 和 REM_MC_INSTANCE')
