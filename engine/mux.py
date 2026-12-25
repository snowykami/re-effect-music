"""将 REM 逐帧画面与导演预览使用的作品 PCM 音轨封装为带 preview- 或 release- 前缀的 MP4。"""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from workspace import select, slug, project, out, has_export_prefix, tagged_out_path

parser = argparse.ArgumentParser()
parser.add_argument('picture', type=Path, help='逐帧导出的无声画面（如 picture.mp4）')
parser.add_argument('output', nargs='?', type=Path, help='输出 MP4 路径；省略时按模式自动写入 engine/out/preview-* 或 release-*')
parser.add_argument('--workspace', help='作品目录名（若源目录含 picture.meta.json 可自动识别）')
parser.add_argument('--track', help='只封装指定的作品音轨，例如 mix')
parser.add_argument('--at', type=float, default=None, help='分段预览起始秒数（默认从 picture.meta.json 读取，全曲为 0）')
parser.add_argument('--release', action='store_true', help='标记为正式全曲成片（强制校验全曲帧数并使用 release- 前缀；默认使用 preview- 前缀）')
parser.add_argument('--clean-source', action='store_true', help='封装成功后若源画面位于系统临时实例目录中，立即清理该临时目录')
args = parser.parse_args()

meta_info = {}
for candidate_meta in (args.picture.with_suffix('.meta.json'), args.picture.parent / 'picture.meta.json'):
    if candidate_meta.is_file():
        meta_info = json.loads(candidate_meta.read_text(encoding='utf-8'))
        break

workspace_arg = args.workspace or meta_info.get('workspace')
config = select(workspace_arg, interactive=True)
work_slug = slug(config)
info = project(config)

if info.get('trackVisuals'):
    # 粒子字幕已烘入画面，同一视频不能通过切换音轨改变字幕语言。
    marker = args.picture.with_suffix('.track')
    visual_track = marker.read_text(encoding='utf-8').strip() if marker.is_file() else meta_info.get('track')
    if visual_track:
        if args.track is not None and args.track != visual_track:
            parser.error(f'当前画面对应音轨 {visual_track}，请重新导出所需音轨的画面')
        args.track = visual_track
    if args.track not in info['tracks']:
        parser.error('请用 --track 指定与粒子字幕对应的音轨')

tracks = [args.track] if args.track else info.get('exportTracks', info['tracks'])
if not tracks or not set(tracks) <= set(info['tracks']):
    parser.error('请检查作品的 exportTracks')

start = args.at if args.at is not None else float(meta_info.get('start', 0.0))
if not math.isfinite(start) or start < 0:
    parser.error('起始秒数必须是非负有限数')

is_release = args.release or (args.output is not None and has_export_prefix(args.output, 'release-'))
if is_release and meta_info.get('draft'):
    raise ValueError('草稿模式（--draft）导出的画面仅用于快速预览，不能封装为 release- 正式成片')

folder = out / 'rem' / work_slug
score = json.loads((folder / 'show.json').read_text(encoding='utf-8'))
video = json.loads(subprocess.check_output([
    'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_streams', '-of', 'json', args.picture
]))['streams'][0]

allowed_fps = {
    (1920, 1080): (60,), (2000, 1080): (60,), (2160, 1080): (60,), (2540, 1080): (60,), (2560, 1080): (60,),
    (2560, 1440): (60, 120), (2664, 1440): (60, 120), (2880, 1440): (60, 120), (3384, 1440): (60, 120), (3440, 1440): (60, 120),
    (3840, 2160): (120,), (3840, 2076): (120,), (3840, 1920): (120,), (3840, 1632): (120,), (3840, 1620): (120,),
}.get((video['width'], video['height']), ())
rate_num, _, rate_den = video['avg_frame_rate'].partition('/')
fps = int(rate_num) if rate_den == '1' and rate_num.isdigit() else 0
nb_frames = int(video['nb_frames'])
full_frames = math.ceil(score['keys'][-1]['t'] * fps) if fps else 0
is_full = bool(fps in allowed_fps and nb_frames == full_frames and abs(start) < 1e-6)

if is_release and not is_full:
    raise ValueError('正式成片（release-）请提供从 0 秒开始的完整 1080p60、1440p60/120 或 2160p120 全曲画面；分段试片请使用默认 preview- 模式')
if not fps or nb_frames < 1 or (not is_release and fps not in allowed_fps):
    raise ValueError('请提供有效规格（1080p60、1440p60/120 或 2160p120）的导出画面')

duration = nb_frames / fps

hdr_mode = meta_info.get('hdr')
if not hdr_mode and video.get('color_transfer') in ('arib-std-b67', 'smpte2084'):
    hdr_mode = 'hlg' if video['color_transfer'] == 'arib-std-b67' else 'pq'

if args.output is not None:
    output = tagged_out_path(args.output, release=is_release)
else:
    prefix = 'release-' if is_release else 'preview-'
    track_tag = f'-{tracks[0]}' if len(tracks) == 1 else ''
    hdr_tag = f'-hdr-{hdr_mode}' if hdr_mode else ''
    seg_tag = '' if is_full else f'-{start:g}s-{nb_frames}f'
    res_tag = f"{video['height']}p{fps}" if video['width'] * 9 == video['height'] * 16 else f"{video['width']}x{video['height']}p{fps}"
    stem = f"{prefix}{work_slug}-{res_tag}{hdr_tag}{track_tag}{seg_tag}"
    output = out / f'{stem}.mp4'
    if not is_release and output.exists():
        idx = 2
        while (out / f'{stem}-{idx}.mp4').exists():
            idx += 1
        output = out / f'{stem}-{idx}.mp4'

output.parent.mkdir(parents=True, exist_ok=True)

with tempfile.TemporaryDirectory() as tmp:
    meta = Path(tmp) / 'chapters.ffmeta'
    with meta.open('w', encoding='utf-8') as f:
        f.write(f";FFMETADATA1\ntitle={info.get('title', info['name'])}\n")
        if 'chapters' in score:
            starts, names = score['chapters'], score['chapterNames']
        else:
            starts = [t for t, _ in score['sections']]
            names = [name for _, name in score['sections']]
        total_end = score['keys'][-1]['t'] if not is_full else duration
        for a, b, ch_name in zip(starts, starts[1:] + [max(total_end, starts[-1])], names, strict=True):
            seg_a = max(a, start) - start
            seg_b = min(b, start + duration) - start
            if seg_b > seg_a + 1e-3:
                f.write(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(seg_a * 1000)}\nEND={round(seg_b * 1000)}\ntitle={ch_name}\n')
    cmd = ['ffmpeg', '-v', 'error', '-n', '-i', args.picture]
    for track in tracks:
        if start > 0:
            cmd += ['-ss', f'{start:.6f}']
        cmd += ['-f', 's16le', '-ar', '48000', '-ac', '2', '-i', folder / (track + '.pcm')]
    cmd += ['-i', meta, '-map', '0:v:0']
    for i, track in enumerate(tracks):
        label = info.get('trackNames', {}).get(track, track)
        cmd += ['-map', f'{i + 1}:a', f'-metadata:s:a:{i}', f'handler_name={label}',
                f'-disposition:a:{i}', 'default' if i == 0 else '0']
    index = str(len(tracks) + 1)
    v_tags = ['-tag:v', 'hvc1'] if video.get('codec_name') == 'hevc' else []
    if hdr_mode:
        trc = 'arib-std-b67' if hdr_mode == 'hlg' else 'smpte2084'
        v_tags += ['-colorspace', 'bt2020nc', '-color_primaries', 'bt2020', '-color_trc', trc]
    cmd += ['-map_metadata', index, '-map_chapters', index, '-c:v', 'copy', *v_tags, '-c:a', 'aac',
            '-b:a', '320k' if fps == 120 else '256k', '-af', 'apad', '-t', str(duration),
            '-movflags', '+faststart', '-progress', 'pipe:1', '-nostats', output]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True) as proc:
        for line in proc.stdout:
            key, _, value = line.strip().partition('=')
            if key == 'out_time_us' and value.isdigit():
                fraction = min(.999, int(value) / 1_000_000 / duration)
                filled = int(20 * fraction)
                print(f"音轨与章节封装 [{'█' * filled}{'░' * (20 - filled)}] {fraction:6.1%}",
                      end='\r' if sys.stdout.isatty() else '\n', flush=True)
        if proc.wait():
            raise SystemExit('封装失败，请检查输入音轨、输出路径和磁盘空间')
    print(f"音轨与章节封装 [{'█' * 20}] 100.0%  {output}")

if args.clean_source:
    temp_root = Path(tempfile.gettempdir()).resolve()
    src_dir = args.picture.resolve().parent
    if src_dir.parent == temp_root and src_dir.name.startswith(('rem-preview-', 'rem-director-')):
        shutil.rmtree(src_dir, ignore_errors=True)
        print(f'已清理临时导出目录：{src_dir}')
