"""将 REM 逐帧画面与导演预览使用的作品 PCM 音轨封装为带章节的全曲 MP4。"""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

parser=argparse.ArgumentParser()
parser.add_argument('picture',type=Path)
parser.add_argument('output',type=Path)
from workspace import select, slug, project, out
parser.add_argument('--workspace',help='作品目录名')
parser.add_argument('--track',help='只封装指定的作品音轨，例如 mix')
args=parser.parse_args()
config=select(args.workspace,interactive=True)
info=project(config)
if info.get('trackVisuals'):
    # 粒子字幕已烘入画面，同一视频不能通过切换音轨改变字幕语言。
    marker=args.picture.with_suffix('.track')
    if marker.is_file():
        visual_track=marker.read_text(encoding='utf-8').strip()
        if args.track is not None and args.track!=visual_track:
            parser.error(f'当前画面对应音轨 {visual_track}，请重新导出所需音轨的画面')
        args.track=visual_track
    if args.track not in info['tracks']:
        parser.error('请用 --track 指定与粒子字幕对应的音轨')
tracks=[args.track] if args.track else info.get('exportTracks',info['tracks'])
if not tracks or not set(tracks)<=set(info['tracks']):
    parser.error('请检查作品的 exportTracks')
folder=out/'rem'/slug(config)
score=json.loads((folder/'show.json').read_text(encoding='utf-8'))
video=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
    '-show_streams','-of','json',args.picture]))['streams'][0]
fps={(1920,1080):60,(2560,1440):60,(3840,2160):120}.get((video['width'],video['height']))
if not fps or video['avg_frame_rate']!=f'{fps}/1' or int(video['nb_frames'])!=math.ceil(score['keys'][-1]['t']*fps):
    raise ValueError('请提供完整的 1080p60、1440p60 或 2160p120 全曲画面')
duration=int(video['nb_frames'])/fps
with tempfile.TemporaryDirectory() as tmp:
    meta=Path(tmp)/'chapters.ffmeta'
    with meta.open('w',encoding='utf-8') as f:
        f.write(f";FFMETADATA1\ntitle={info.get('title',info['name'])}\n")
        if 'chapters' in score:
            starts,names=score['chapters'],score['chapterNames']
        else:
            starts=[t for t,_ in score['sections']]
            names=[name for _,name in score['sections']]
        for a,b,name in zip(starts,starts[1:]+[duration],names,strict=True):
            f.write(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(a*1000)}\nEND={round(b*1000)}\ntitle={name}\n')
    cmd=['ffmpeg','-v','error','-n','-i',args.picture]
    for track in tracks:
        cmd+=['-f','s16le','-ar','48000','-ac','2','-i',folder/(track+'.pcm')]
    cmd+=['-i',meta,'-map','0:v:0']
    for i,track in enumerate(tracks):
        label=info.get('trackNames',{}).get(track,track)
        cmd+=['-map',f'{i+1}:a',f'-metadata:s:a:{i}',f'handler_name={label}',
              f'-disposition:a:{i}','default' if i==0 else '0']
    index=str(len(tracks)+1)
    cmd+=['-map_metadata',index,'-map_chapters',index,'-c:v','copy','-c:a','aac',
          '-b:a','320k' if fps==120 else '256k','-af','apad','-t',str(duration),
          '-movflags','+faststart','-progress','pipe:1','-nostats',args.output]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True) as proc:
        for line in proc.stdout:
            key,_,value=line.strip().partition('=')
            if key=='out_time_us' and value.isdigit():
                fraction=min(.999,int(value)/1_000_000/duration)
                filled=int(20*fraction)
                print(f"音轨与章节封装 [{'█'*filled}{'░'*(20-filled)}] {fraction:6.1%}",
                      end='\r' if sys.stdout.isatty() else '\n',flush=True)
        if proc.wait():
            raise SystemExit('封装失败，请检查输入音轨、输出路径和磁盘空间')
    print(f"音轨与章节封装 [{'█'*20}] 100.0%  {args.output}")
