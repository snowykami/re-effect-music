# 打包 REM 演出整合包

在已完成[首次构建](director.md)的工作区运行以下命令。默认读取作品地图模板，不读取游玩存档。地图缺失时会尝试运行该作品的 `scene/world.py`。修改谱面或地图后请先[重新生成素材和地图](scene.md)。

```sh
uv run engine/pack.py --work endless-dreams --offline
```

文件生成在 `engine/out/packs/`。默认仅带单音采样和演奏事件。想保留合成钢琴音色，加 `--tracks piano`。去掉 `--offline` 可生成[在线 mrpack](https://support.modrinth.com/en/articles/8802351-modrinth-modpack-format-mrpack)。首次打包需要联网缓存并校验字幕字体。离线版内置运行模组，启动器仍需准备 Minecraft 26.3、Fabric Loader 0.20.1 和 Java 25。

导入新实例后，进入单人存档，按 **I** 打开面板，**空格** 播放，**M** 切换音轨，**H** 查快捷键。音符盒需要打开游戏声音。自备与演出对齐的 `original.ogg`（Vorbis）或 `original.wav` 放在实例的 `rem/endless-dreams/`，按 **X** 退出导演模式，再按 **I** 刷新。音频从演出第 0 秒开始，导入时不会自动校时。

整合包默认静音游戏音乐、天气和环境音，保留游戏主音量、音符盒及界面声音。存档副本关闭自然刷怪、特殊生物生成、刷怪笼、袭击、天气推进和随机刻。现有展示实体、演出时钟和制作存档不受影响。

## 设计与实现

## 1. 三项前置改造

### 1.1 音频：默认不带原曲 + OGG 压缩 + 整曲/单音双模式

- **默认不包含商业原曲**：打包器默认剔除 `original` 与含原唱的 `mix` 轨；若某音轨（如纯合成钢琴、公版/原创曲）无版权限制，打包时自动编码为 **OGG Vorbis**（48 kHz 立体声，约 160–192 kbps，单曲由 44 MB 裸 `.pcm` 压至 3–4 MB）。同时保留 `--tracks` 选项允许创作者按需指定要打进包的音轨。
- **客户端 OGG 解码与外部可选原曲**：
  - `rem-engine` 的音轨加载器除 `.pcm` 外，原生支持读取 `.ogg`（复用 Minecraft / LWJGL 自带 `STBVorbis` 解码为 48 kHz 16-bit 立体声 PCM，零新增依赖）；
  - 播放时动态扫描 `rem/<work>/` 下实际存在的音轨文件，缺失音轨自动隐藏不报错；玩家自行将正版原曲（如 `original.ogg` / `original.wav`）放入该目录后，面板自动解锁「原唱」音轨。
- **单音演奏模式（零整曲音频也能播放）**：
  - 在 `Director` 抽象统一的音轨接口 `AudioSource`（整曲预解码 `Pcm` 与事件驱动 `NoteAudio` 并列，均可通过 `M` 键切换）；
  - `NoteAudio` 按每帧演出时间窗口 `[prevT, nowT)` 触发 `show.json` 音符事件，走 `Transport` 单调时钟（天然支持倍速不变调、随时拖动/暂停止音），提供两种后端：
    1. **MC 音符盒多八度采样**：通过 `SoundManager` 播放客户端内置的 3–4 个跨八度单音 OGG 采样（< 300 KB，突破原版 `pitch ∈ [0.5, 2.0]` 的 2 八度限制，覆盖 MIDI `24–95` 完整 6 八度，保留红石音乐手感）；
    2. **Java 25 内置 MIDI 合成器**：调用 `javax.sound.midi.MidiSystem.getSynthesizer()`（Gervill，零外部依赖），支持完整 128 键、力度、`note_off` 止音与延音踏板 `CC64`，可选加载用户或包内附带的开源轻量 `.sf2` 音色库。

### 1.2 光影：完全重写原创舞台光影 `REM-Stage`

- **完全独立、零第三方依赖**：不派生、不引用、不依赖 BSL 或任何第三方光影源码，从零编写专用于 REM 舞台演出的开源光影包 `engine/shaders/rem-stage/`，构建时打包为 `REM-Stage.zip`。
- **目标范围（只做舞台所需，不做全功能生存光影）**：
  - 目标环境：Minecraft Java 26.3 + Iris 1.12.3，验证 macOS Apple Silicon 与 Windows GPU 两端 GLSL 兼容；
  - 原生接入现有 `IrisMixin` 暴露的 uniform：`remSongSeconds`、`remStageSeconds`、`remLight0..15`；
  - 最小 4 阶段管线：
    1. `gbuffers`（地形 / 水面 / 粒子 / 发光实体）：区分普通场景与 REM 自发光通道（琴键按压高亮、粒子核心），建筑灯高光适度压缩；
    2. `deferred`：夜景到破晓天空渐变 + 原生集成 [aurora.glsl](../engine/aurora.glsl) 极光 + 柔化夜间环境光；
    3. `composite`：水面按演出时间扰动，建筑使用屏幕空间反射，粒子使用独立镜像缓冲。灯光与粒子分开做五级泛光；
    4. `final`：Filmic 色调映射与暗部对比保护。
  - 可选降级：`IrisMixin` 已带 `@Pseudo`，不装 Iris/Sodium 时自动回退原生渲染；玩家安装后仍可在游戏内自由切换任意其他光影。

### 1.3 字体：切换为免费可商用开源字体

- 英文使用 EB Garamond Italic，中文和日语分别使用 Noto Sans CJK SC 和 JP。三款字体采用 [SIL OFL 1.1](https://openfontlicense.org/ofl-faq/)。公开包只带烘焙的字幕贴图。
- 构建与打包产物附带 `THIRD_PARTY_LICENSES.txt`，列出 `Bravura`（SIL OFL 1.1）与所用字幕字体的开源许可声明。

---

## 2. 整合包格式与结构

### 2.1 首选统一格式：Modrinth `.mrpack`（在线 / 离线双模式）

`.mrpack` 已被 **HMCL、PCL2、Prism Launcher、Modrinth App** 主流启动器全部原生支持，一套清单结构即可覆盖两种分发场景：

- **在线精简包（`--offline` 关闭）**：`modrinth.index.json` 的 `files[]` 写入 Fabric API、Sodium、Iris 的官方下载地址与 SHA-1/SHA-512，启动器导入时自动下载；`overrides/` 仅放 REM 自研文件与地图。
- **离线直发包（`--offline` 开启，适合国内云盘）**：`files[]` 为空，将所需的运行模组 JAR 一并打入 `overrides/mods/`，用户拖进 HMCL / PCL2 / Prism 后**可直接使用包内模组**。

> 可选扩展：如需兼容仅认 MCBBS 格式的老启动器，可通过 `--format mcbbs` 复用同一份 `overrides/` 补写 `mcbbs.packmeta`。

### 2.2 最小依赖分层（按 `--mods` 选项控制）

| 档位 | 包含模组 | 说明 |
| --- | --- | --- |
| `minimal` | 仅 `rem-engine.jar` + `rem-<work>.jar` | 纯演奏最小包，只依赖 Fabric Loader，无光影 |
| `visual`（默认） | `rem-engine.jar` + `rem-<work>.jar` + `fabric-api` + `sodium` + `iris` | 带 `REM-Stage` 原创光影的完整视觉体验 |

> 观众整合包**不包含 Replay Mod**（仅创作者录片导出使用）与开发测试模组 `launcher.jar`。

### 2.3 `.mrpack` 目录结构

```text
<work>-<version>.mrpack (ZIP)
├── modrinth.index.json
└── overrides/
    ├── THIRD_PARTY_LICENSES.txt
    ├── options.txt                         # 中文界面、关闭失焦暂停、合适默认视距（默认 16–20）
    ├── config/
    │   └── iris.properties                 # shaderPack=REM-Stage.zip, enableShaders=true（visual 档位）
    ├── mods/
    │   ├── rem-engine.jar
    │   ├── rem-<work>.jar
    │   └── (offline + visual 模式下的 fabric-api / sodium / iris JAR)
    ├── shaderpacks/
    │   └── REM-Stage.zip                   # 原创舞台光影（visual 档位）
    ├── saves/
    │   └── <save>/                         # 作品完整单人存档（含 entities 与 datapacks）
    └── rem/
        └── <work>/
            ├── show.json                   # 演出分镜、序列与字幕
            ├── performance.json            # 按秒排序的演奏事件，可由 performanceMidi 补充力度与踏板
            ├── piano.ogg                   # 可选：无版权限制的压缩合成轨（按 --tracks 决定）
            └── README.txt                  # 简短说明：进图按 I 打开面板，按空格播放、可选放入自备 original.ogg 的路径
```

`modrinth.index.json` 核心字段：

```json
{
  "formatVersion": 1,
  "game": "minecraft",
  "versionId": "0.1.0",
  "name": "REM · Endless Dreams",
  "summary": "Minecraft 音乐演出整合包（进存档按 I 打开面板，按空格播放）",
  "files": [],
  "dependencies": {
    "minecraft": "26.3",
    "fabric-loader": "0.20.1"
  }
}
```

---

## 3. 一键打包工具 `engine/pack.py`

新增 `engine/pack.py`，在仓库根目录通过 `uv run engine/pack.py` 调用，从现有 `works/<work>/mod/project.json` 与构建产物自动组装整合包。

### 3.1 CLI 接口

```sh
# 为作品打包离线可视化整合包（不含原曲，含单音模式与可选无版权 OGG，含原创 REM-Stage 光影）
uv run engine/pack.py --work endless-dreams --offline

# 仅打包纯演奏最小包（不含 Sodium/Iris/光影，仅单音模式，体积极小）
uv run engine/pack.py --work endless-dreams --offline --mods minimal --tracks none --shader none

# 自定义包含指定合成 OGG 轨（或创作者自用全量包）
uv run engine/pack.py --work endless-dreams --offline --tracks piano
uv run engine/pack.py --work endless-dreams --offline --tracks piano,original,mix

# 生成标准在线 .mrpack（第三方 Mod 走官方源下载）
uv run engine/pack.py --work endless-dreams
```

### 3.2 参数清单

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--work` | 读取 `.env` `REM_WORKSPACE` 或默认作品 | 作品目录名（如 `endless-dreams`） |
| `--offline` | `false` | 开启后将所选 Mod JAR 打入 `overrides/mods/`，不依赖外网拉取 |
| `--format` | `mrpack` | `mrpack`（推荐）或 `mcbbs` |
| `--mods` | `visual` | `visual`（带 Sodium+Iris）或 `minimal`（仅 REM 模组） |
| `--shader` | `rem-stage` | `rem-stage`（自研原创光影）、`none` 或自定义 `.zip` 路径 |
| `--tracks` | `none`（或作品配置中标记为可分发的合成轨） | 逗号分隔音轨名（自动转 OGG），`none` 表示仅用单音模式 |
| `--view-distance` | `18` | 写入整合包 `options.txt` 的默认视距 |
| `--out` | `engine/out/packs/` | 输出目录 |

### 3.3 `project.json` 可选扩展字段

在 `works/<work>/mod/project.json` 增加可选打包元数据（缺省时使用安全默认值，不影响现有预览）：

```json
{
  "packTracks": [],
  "defaultAudioMode": "note"
}
```

- `packTracks`：该作品允许默认打进公开包的无版权音轨列表（如 `["piano"]` 或 `[]`）；未列出的商业原曲默认不打包，仅在显式传 `--tracks` 时包含。
- `defaultAudioMode`：无整曲音频时的默认发声模式（`note` 音符盒 / `midi` 内置合成器）。

---

## 4. 验证

在制作机上运行以下命令，将本地离线包解到独立临时目录，用本机已安装的 Fabric 客户端验证。测试模组只写入测试实例，日志与截图留在打印的目录中。

```sh
uv run engine/test_pack.py engine/out/packs/endless-dreams-0.1.0-visual-offline.mrpack
```

作品可在 `project.json` 中通过 `performanceMidi` 指定补充力度与踏板的对齐 MIDI（例如 [Endless Dreams 音乐文档](../works/endless-dreams/docs/music.md)）。精简版通过原版资源包 `REM.zip` 加载粒子贴图和单音，无需 Fabric API。整曲切换时会预解码到内存，四分钟立体声约占 44 MiB，解码期间峰值更高。

本机已测试 macOS 的独立实例、七章和片尾、切轨、拖动、暂停、倍速与补入 OGG。发布前仍需在目标启动器实际导入并检查 Windows 显卡表现。自选光影、整曲、谱面、歌词及离线模组的分发权限需分别确认。
