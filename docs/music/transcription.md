# 从录音或图形谱提取音乐事件

[知识库](README.md) · [网上找谱](sources.md) · [选谱与对齐案例](../../works/forest-mixtape/README.md)

先找一段同时包含清晰起音和容易听混的乐句，截取约 15–30 秒，记下截取起点。只为画面会用到的声部花时间。鼓点驱动灯光可以直接用事件时间，连续滑音驱动轨迹可以直接用音高曲线。

## 按输入选择算法

| 目标 | 首选与备选 | 得到什么、要修什么 |
| --- | --- | --- |
| 混音分离 | [Ultimate Vocal Remover](https://github.com/Anjok07/ultimatevocalremovergui) 图形界面或 [Demucs](https://github.com/facebookresearch/demucs) 模型 | 得到人声、鼓、贝斯、其他等音频。其他轨可能混有多件乐器。原 Demucs 仓库已归档，复现时记录模型名。分离前后都试听，残音会造成假音符 |
| 单件有音高的乐器，可含和弦 | [Spotify Basic Pitch](https://github.com/spotify/basic-pitch) | 多音高与起音检测，输出 MIDI、可选弯音与音符事件。先试干净分轨，检查泛音、重复触发和过短碎音 |
| 钢琴独奏 | [ByteDance Piano Transcription](https://github.com/bytedance/piano_transcription) 与 [Transkun](https://github.com/Yujia-Yan/Transkun) | 前者回归音符及踏板边界，后者以音符区间建模。对照低音、快速重复音、延音踏板，区分按键结束和余音消失 |
| 人声旋律 | 首选 [GAME](#用-game-提取人声旋律)，可用 [ROSVOT](https://github.com/RickyL-2000/ROSVOT) 对照 | 提取歌唱音符的起止与音高。主唱和和声重合时人工选线 |
| 连续音高 | [pYIN](https://librosa.org/doc/dev/auto_tutorials/01-intro/03-f0.html) 用于单音源，[RMVPE 实现](https://github.com/openmirlab/rmvpe-infer) 用于人声 | 每帧基频与音符事件不同。保留无声区，检查八度跳变，需音符时结合起音切分，避免把颤音拆成多个音 |
| 节拍和小节重拍 | [Beat This!](https://github.com/CPJKU/beat_this) 或 [librosa beat_track](https://github.com/librosa/librosa/blob/main/librosa/beat.py) | 前者给拍点与重拍，后者可给速度与拍点。听节拍器确认半速、倍速和弱起，单独检查自由速度段 |
| 鼓组 | [ADTOF](https://github.com/MZehren/ADTOF/blob/master/README.md) 或 [Omnizart](https://github.com/Music-and-Culture-Technology-Lab/omnizart) | 检测鼓件击发时刻。核对底鼓、军鼓、镲的类别映射，检查同时击打和连击漏检 |
| 和弦变化 | [Chordino](https://github.com/c4dm/nnls-chroma/blob/master/Chordino.cpp) | 用色度特征推断和弦标签，适合转场或换色。具体转位、八度和分解和弦要另扒 |
| 整曲多乐器 | [MT3](https://github.com/magenta/mt3/blob/main/README.md) | 序列模型直接预测多乐器事件，可作为研究对照。重点听乐器归属、漏掉的内声部和段落边界。环境准备成本高于单乐器工具 |
| 只有扫描五线谱或 PDF | [Audiveris](https://audiveris.github.io/audiveris/_pages/handbook/) | 光学乐谱识别（OMR）导出 MusicXML。逐小节校对声部时值、升降号、连音线与反复，再导出演奏序列 |

## 用 GAME 提取人声旋律

OpenVPI 将 [GAME（Generative Adaptive MIDI Extractor）](https://github.com/openvpi/GAME) 定位为 [SOME](https://github.com/openvpi/SOME) 的升级后继。新的人声转 MIDI 任务优先试 GAME，复现旧结果时保留原模型。GAME 支持按语言辅助切分、调整音符边界和存在阈值，也能利用已标注的词边界。算法见[技术报告](https://github.com/openvpi/GAME/blob/main/ALGORITHMS.md)。

1. 截取包含连音、换气或和声的 15–30 秒片段，记下原曲起始秒。优先用主唱分轨。若分离损伤了弱起或尾音，再用同一时段的原混音对照。
2. 按[官方安装与推理说明](https://github.com/openvpi/GAME#installation)准备独立环境，从[发布页](https://github.com/openvpi/GAME/releases)选择适配推理脚本的模型。在 GAME 仓库根目录运行，替换音频和模型路径。默认在音频旁生成 MIDI，另存 CSV 便于逐音核对。

   ```sh
   python infer.py extract "vocals.wav" -m "model.pt" --output-formats mid,csv
   ```

3. 回到 REM 根目录运行 `uv run "tools/music/midi.py" "vocals.mid"`，传入生成的 MIDI 路径。对照录音听起音、同音连唱、八度跳变和伴唱串入。逐字歌词可辅助定位，一字可能对应多个音符。回填全曲时间时加回截取起点。
4. 碎音或粘连先检查模型支持的 `--language`，再试边界阈值 `--seg-threshold`。弱音漏检或静音段出现假音时试存在阈值 `--est-threshold`。每次只改一项，用同一片段对照。参数见[官方推理脚本](https://github.com/openvpi/GAME/blob/main/infer.py)。记录模型版本、参数及人工修订，保留选定的 MIDI 和 CSV 供后续演出复用。

## PDF 五线谱转可试听序列

1. 用 [Audiveris](https://github.com/Audiveris/audiveris) 在本地识别 PDF。先处理一页，保存识别工程，再[导出 MusicXML](https://audiveris.github.io/audiveris/_pages/tutorials/quick/export/)（通常为 `.mxl`）。
2. 在 [MuseScore Studio](https://handbook.musescore.org/file-management/working-with-musicxml-files) 打开文件并播放，对照原谱逐小节检查。重点听左右手是否错位、装饰音和连音组是否挤占下一拍、变速是否生效。
3. 保留校订后的 MusicXML 供脚本读取小节和声部，从 MuseScore 的文件菜单导出 MIDI 给音符事件和 DAW 使用。若只需快速试听，[PlayScore 2](https://www.playscore.co/blog/convert-sheet-music-to-midi/) 可直接导入 PDF 并导出 MIDI 和 MusicXML，需要 Professional 订阅。

复核连音组、谱号切换和中途变速时，可参考[《挪德卡莱》本地转换记录](../../works/nod-krai/README.md#本地转换实验)。谱面识别准确后仍需另做录音对齐。

## 已有软件时的捷径

- [FL Studio Edison](https://www.image-line.com/fl-studio-learning/fl-studio-online-manual/html/plugins/Edison_3.htm) 可试 Convert to score and dump to piano roll。单旋律也可在 [NewTone](https://www.image-line.com/fl-studio-learning/fl-studio-online-manual/html/plugins/Newtone.htm) 修音后送到钢琴卷帘。
- [Logic Pro Flex Pitch](https://support.apple.com/en-ng/guide/logicpro/lgcpe2fd1b83/mac) 适合在 Mac 上把单旋律变成 MIDI。[Ableton Live](https://www.ableton.com/en/manual/converting-audio-to-midi/) 可按旋律、和声或鼓选择转换方式。
- [Melodyne](https://helpcenter.celemony.com/M5/doc/melodyneAssistant5/en/M5tour_ExportMIDI_otherDAWs?env=dawsWithoutAra) 适合校正音符后导出 MIDI，复音编辑先查版本。[AnthemScore](https://lunaverus.com/documentation) 适合边看频谱边修谱。[Klangio](https://klang.io/help/download-formats/) 提供在线转录与多格式导出，先查套餐和素材上传条件。
- 人工精修用 [Transcribe!](https://www.seventhstring.com/xscribe/) 循环慢听，或在 [Sonic Visualiser](https://www.sonicvisualiser.org/features.html) 叠加频谱和标记。左声道放参考、右声道放重奏，或交替静音找错音。

## 如何与最终录音同步

1. 固定参考录音的版本和起点。分离、截取与转录时保留原始时间偏移。保留未量化的起音和原始音频，另存规整谱。
2. 按 MIDI 速度表把 tick 换成时间，合成参考音。比较首句、中段、末句的独特起音，记录录音时间减谱面时间。
3. 差值近似固定时整体平移。差值匀速变化时用两个锚点估算比例和偏移。局部变速时按乐句分段，锚点保持严格递增。缺小节、重复段或不同结尾先人工配对。
4. 结构一致但速度起伏时，可将参考 MIDI 合成音频，用 [Sync Toolbox](https://github.com/groupmm/synctoolbox) 的色度特征和动态时间规整（DTW）产生候选对应关系。先检查移调，重复段切开处理，抽稀为可编辑锚点。实时跟随另见 [Matchmaker](https://github.com/pymatchmaker/matchmaker)。
5. 用留出的起音复核。记录错音、漏音、多音、声部误分，以及起音绝对误差的中位数、最大值和位置。60 fps 下 1 帧约 16.7 毫秒。按画面需求判断误差，鼓点闪光和缓慢飘落可以采用不同容差。

### 首轮试验记录

| 片段与声部 | 输入版本 / 截取起点 | 工具与模型 | 错漏和多音 | 起音误差 | 人工修订耗时 | 是否保留 |
| --- | --- | --- | --- | --- | --- | --- |
| 待选 | — | — | — | — | — | — |

比较同一片段时，优先看达到可用效果所需的总时间。分离加转录和直接转录都留一份结果，防止分离伪影让后续修谱更费时。
