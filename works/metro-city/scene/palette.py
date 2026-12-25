"""统一现代滨海都市材质表与 26.3 方块状态映射。"""

class Palette:
    """维护单网格内方块名称到 uint8 索引的映射（最多 255 种）。"""

    def __init__(self):
        self.names = ['air', 'bedrock', 'stone', 'water']
        self.index = {name: i for i, name in enumerate(self.names)}

    def id(self, name: str) -> int:
        idx = self.index.get(name)
        if idx is None:
            idx = len(self.names)
            if idx >= 255:
                raise ValueError('方块种类超过 255 上限')
            self.names.append(name)
            self.index[name] = idx
        return idx


def block_state(name: str):
    """将简写方块名转换为 (minecraft_id, properties_dict)。"""
    if name == 'oak_leaves_p':
        return 'oak_leaves', {'persistent': 'true', 'distance': '7', 'waterlogged': 'false'}
    if name == 'cherry_leaves_p':
        return 'cherry_leaves', {'persistent': 'true', 'distance': '7', 'waterlogged': 'false'}
    if name == 'azalea_leaves_p':
        return 'azalea_leaves', {'persistent': 'true', 'distance': '7', 'waterlogged': 'false'}
    if name == 'smooth_stone_slab_top':
        return 'smooth_stone_slab', {'type': 'top', 'waterlogged': 'false'}
    if name == 'smooth_stone_slab_bot':
        return 'smooth_stone_slab', {'type': 'bottom', 'waterlogged': 'false'}
    if name == 'quartz_slab_top':
        return 'quartz_slab', {'type': 'top', 'waterlogged': 'false'}
    if name == 'quartz_slab_bot':
        return 'quartz_slab', {'type': 'bottom', 'waterlogged': 'false'}
    if name == 'deepslate_tile_slab_bot':
        return 'deepslate_tile_slab', {'type': 'bottom', 'waterlogged': 'false'}
    if name == 'iron_bars_ns':
        return 'iron_bars', {'north': 'true', 'south': 'true', 'east': 'false', 'west': 'false', 'waterlogged': 'false'}
    if name == 'iron_bars_ew':
        return 'iron_bars', {'north': 'false', 'south': 'false', 'east': 'true', 'west': 'true', 'waterlogged': 'false'}
    if name == 'glass_pane_ns':
        return 'light_blue_stained_glass_pane', {'north': 'true', 'south': 'true', 'east': 'false', 'west': 'false', 'waterlogged': 'false'}
    if name == 'glass_pane_ew':
        return 'light_blue_stained_glass_pane', {'north': 'false', 'south': 'false', 'east': 'true', 'west': 'true', 'waterlogged': 'false'}
    if name == 'end_rod_up':
        return 'end_rod', {'facing': 'up'}
    return name, {}


# 统一建筑色板预设（现代滨海都市：克制、清爽、夜景通透）
CBD_THEMES = [
    {
        'frame': 'light_gray_concrete',
        'accent': 'gray_concrete',
        'glass': 'light_blue_stained_glass',
        'podium': 'smooth_quartz',
        'roof': 'polished_andesite',
    },
    {
        'frame': 'white_concrete',
        'accent': 'deepslate_tiles',
        'glass': 'cyan_stained_glass',
        'podium': 'polished_diorite',
        'roof': 'gray_concrete',
    },
    {
        'frame': 'gray_concrete',
        'accent': 'polished_deepslate',
        'glass': 'gray_stained_glass',
        'podium': 'smooth_stone',
        'roof': 'deepslate_tiles',
    },
]

RESIDENTIAL_THEMES = [
    {
        'wall': 'white_concrete',
        'trim': 'light_gray_concrete',
        'base': 'smooth_stone',
        'glass': 'glass',
        'balcony': 'smooth_quartz',
    },
    {
        'wall': 'smooth_quartz',
        'trim': 'gray_concrete',
        'base': 'polished_andesite',
        'glass': 'light_blue_stained_glass',
        'balcony': 'light_gray_concrete',
    },
]

MIXED_THEMES = [
    {
        'wall': 'light_gray_concrete',
        'trim': 'polished_andesite',
        'base': 'gray_concrete',
        'glass': 'cyan_stained_glass',
        'podium': 'white_concrete',
    },
    {
        'wall': 'white_concrete',
        'trim': 'deepslate_tiles',
        'base': 'polished_deepslate',
        'glass': 'light_blue_stained_glass',
        'podium': 'smooth_quartz',
    },
]
