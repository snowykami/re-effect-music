"""解析 plan.json，生成 2D 俯视总规图（plan-preview.png）与 mtr_network.json。"""
import json
from pathlib import Path
import numpy as np

try:
    from PIL import Image, ImageDraw
except ImportError:
    Image = None
    ImageDraw = None


def load_plan(path: Path) -> dict:
    return json.loads(path.read_text(encoding='utf-8'))


def export_mtr_network(plan: dict, out_path: Path):
    """生成可供未来 MTR 26.3 AI 桥接层一键导入的结构化线网 JSON。"""
    l1 = plan['transit']['line1_subway']
    l2 = plan['transit']['line2_elevated']

    def make_line(cfg, mode):
        stations = []
        for s in cfg['stations']:
            half = s['platform_len'] // 2
            if cfg['axis'] == 'z':
                nodes = [
                    {'x': cfg['center_x'] - cfg['track_offset'], 'y': cfg['track_y'], 'z': s['z'] - half},
                    {'x': cfg['center_x'] - cfg['track_offset'], 'y': cfg['track_y'], 'z': s['z'] + half},
                ]
                rev_nodes = [
                    {'x': cfg['center_x'] + cfg['track_offset'], 'y': cfg['track_y'], 'z': s['z'] + half},
                    {'x': cfg['center_x'] + cfg['track_offset'], 'y': cfg['track_y'], 'z': s['z'] - half},
                ]
            else:
                y = cfg['deck_y'] + 1
                nodes = [
                    {'x': s['x'] - half, 'y': y, 'z': cfg['center_z'] - cfg['track_offset']},
                    {'x': s['x'] + half, 'y': y, 'z': cfg['center_z'] - cfg['track_offset']},
                ]
                rev_nodes = [
                    {'x': s['x'] + half, 'y': y, 'z': cfg['center_z'] + cfg['track_offset']},
                    {'x': s['x'] - half, 'y': y, 'z': cfg['center_z'] + cfg['track_offset']},
                ]
            stations.append({
                'id': s['id'],
                'name': s['name'],
                'center': {'x': s['x'], 'y': cfg.get('track_y', cfg.get('deck_y', 0) + 1), 'z': s['z']},
                'platform_length': s['platform_len'],
                'interchange': bool(s.get('interchange', False)),
                'forward_platform': nodes,
                'reverse_platform': rev_nodes,
            })
        return {
            'id': cfg['id'],
            'name': cfg['name'],
            'mode': mode,
            'color': cfg['color'],
            'speed_limit_kmh': 80 if mode == 'subway' else 60,
            'headway_seconds': 60,
            'stations': stations,
        }

    network = {
        'schema': 'rem-mtr-network/v1',
        'city': plan['name'],
        'bounds': {'x0': 0, 'z0': 0, 'x1': plan['size'] - 1, 'z1': plan['size'] - 1},
        'lines': [
            make_line(l1, 'subway'),
            make_line(l2, 'elevated'),
        ],
    }
    out_path.write_text(json.dumps(network, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return network


def render_plan_preview(plan: dict, out_png: Path):
    """生成 4x 放大（1024x1024）的 2D 俯视总规图，便于先审格局再进游戏。"""
    if Image is None:
        return None
    size = plan['size']
    scale = 4
    img = Image.new('RGB', (size * scale, size * scale), (22, 48, 76))  # 海水底色
    draw = ImageDraw.Draw(img)

    east = plan['coast']['east_shore_x']
    south = plan['coast']['south_shore_z']
    # 陆地底色
    draw.rectangle([0, 0, east * scale, south * scale], fill=(225, 228, 232))
    # 滨海步道
    pw = plan['coast']['promenade_width']
    draw.rectangle([(east - pw) * scale, 0, east * scale, south * scale], fill=(196, 206, 212))
    draw.rectangle([0, (south - pw) * scale, east * scale, south * scale], fill=(196, 206, 212))

    # 功能分区
    zone_colors = {
        'cbd': (94, 134, 178),
        'residential': (206, 198, 178),
        'mixed': (152, 168, 184),
        'park': (108, 168, 114),
        'plaza': (212, 216, 220),
    }
    for z in plan['zones']:
        col = zone_colors.get(z['type'], (180, 180, 180))
        draw.rectangle([z['x0'] * scale, z['z0'] * scale, z['x1'] * scale, z['z1'] * scale], fill=col, outline=(120, 128, 138))

    # 道路
    roads = plan['roads']
    for rx in roads['secondary_x']:
        hw = roads['secondary_half_width']
        draw.rectangle([(rx - hw) * scale, 0, (rx + hw) * scale, south * scale], fill=(82, 86, 94))
    for rz in roads['secondary_z']:
        hw = roads['secondary_half_width']
        draw.rectangle([0, (rz - hw) * scale, east * scale, (rz + hw) * scale], fill=(82, 86, 94))
    for rx in roads['arterial_x']:
        hw = roads['arterial_half_width']
        draw.rectangle([(rx - hw) * scale, 0, (rx + hw) * scale, south * scale], fill=(56, 60, 68))
    for rz in roads['arterial_z']:
        hw = roads['arterial_half_width']
        draw.rectangle([0, (rz - hw) * scale, east * scale, (rz + hw) * scale], fill=(56, 60, 68))

    # 1 号线地下快线（蓝虚线）
    l1 = plan['transit']['line1_subway']
    cx = l1['center_x'] * scale
    for z0 in range(l1['z_range'][0] * scale, l1['z_range'][1] * scale, 16):
        draw.line([cx, z0, cx, min(z0 + 10, l1['z_range'][1] * scale)], fill=(45, 168, 240), width=5)
    for st in l1['stations']:
        sx, sz = st['x'] * scale, st['z'] * scale
        draw.ellipse([sx - 10, sz - 10, sx + 10, sz + 10], fill=(255, 255, 255), outline=(29, 111, 165), width=4)

    # 2 号线高架轻轨（红实线）
    l2 = plan['transit']['line2_elevated']
    cz = l2['center_z'] * scale
    draw.line([l2['x_range'][0] * scale, cz, l2['x_range'][1] * scale, cz], fill=(235, 92, 72), width=6)
    for st in l2['stations']:
        sx, sz = st['x'] * scale, st['z'] * scale
        r = 13 if st.get('interchange') else 10
        draw.ellipse([sx - r, sz - r, sx + r, sz + r], fill=(255, 255, 255), outline=(224, 90, 71), width=4)

    # 16x16 区块网格线（极淡）
    for i in range(0, size + 1, 16):
        p = i * scale
        draw.line([p, 0, p, size * scale], fill=(255, 255, 255), width=1) if i % 64 == 0 else None
        draw.line([0, p, size * scale, p], fill=(255, 255, 255), width=1) if i % 64 == 0 else None

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png)
    return out_png
