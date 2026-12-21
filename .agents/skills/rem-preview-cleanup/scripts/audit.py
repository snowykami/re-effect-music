"""只读列出已知的双段预览和有完成记录的临时无声片。"""
from pathlib import Path
import json, re, subprocess, tempfile

out=Path(__file__).resolve().parents[4]/'engine/out'
prefix='Endless-Dreams-'
temps=Path(tempfile.gettempdir())
groups={'双段':[], '86秒':[], '173秒':[]}
for p in out.glob(prefix+'*.mp4'):
    if not re.fullmatch(prefix+r'(?:orbit-1080p60|fixed-trail|triple-orbit(?:-2x)?|butterfly(?:-[a-z0-9-]+)?)\.mp4',p.name):
        continue
    if p.is_symlink() or not p.is_file(): continue
    r=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','json',p],capture_output=True)
    if r.returncode==0 and json.loads(r.stdout).get('format',{}).get('duration')=='16.000000':
        groups['双段'].append(p)
for p in temps.glob('rem-director-*/picture.mp4'):
    d=p.parent
    if d.is_symlink() or p.is_symlink() or not p.is_file(): continue
    if (d/'rem/endless-dreams').resolve()!=(out/'rem/endless-dreams').resolve(): continue
    log=d/'preview.log'
    if not log.is_file() or log.is_symlink(): continue
    text=log.read_text(errors='replace')
    m=re.search(r'REM preview ready at (86|173)\.0\s',text)
    if m and 'REM exported 480\n' in text and 'Stopping singleplayer server' in text:
        groups[m[1]+'秒'].append(p)

total=0
for group,items in groups.items():
    for i,p in enumerate(sorted(items,key=lambda f:f.stat().st_mtime_ns,reverse=True)):
        s=p.stat()
        protected=i<2 or Path(str(p)+'.keep').exists() or s.st_nlink!=1
        if not protected:
            r=subprocess.run(['lsof','-t',p],capture_output=True)
            protected=r.returncode!=1 or bool(r.stderr or r.stdout)
        if not protected: total+=s.st_size
        print('保留' if protected else '待复核',group,s.st_size,s.st_mtime_ns,p)
print(f'待复核总量 {total/1e6:.2f} MB，未修改文件')
