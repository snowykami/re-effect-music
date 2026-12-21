# Minecraft 拍摄环境

2026-12-20 核对。首选 Java 版 **26.3 + Fabric + ARM64 JDK 25**。以 Replay Mod、Iris、Sodium、BSL 均有正式发布为筛选条件。[Replay Mod 下载页](https://www.replaymod.com/download/) 最高列到 26.3，暂缓 26.4.1。26.2 和 1.21.11 也有对应版本。

## 独立实例 REM-26.3

保留 HMCL 日常实例。新实例使用独立游戏目录和测试世界。开发时也按同一组版本运行。以下为候选组合，已核对核心模组 JAR 的依赖和冲突声明，尚未联合启动或导出。

| 组件 | 版本 | 用途 |
| --- | --- | --- |
| [Fabric Loader](https://meta.fabricmc.net/v2/versions/loader/26.3) / [Fabric API](https://modrinth.com/mod/fabric-api/version/uim1dISX) | 0.20.1 / 0.170.0+26.3 | 模组环境 |
| [Sodium](https://modrinth.com/mod/sodium/version/WpLMZKBh) | 0.9.4 | 区块渲染 |
| [Iris](https://modrinth.com/mod/iris/version/fvZhQOqk) | 1.12.3 | 光影加载，要求 Sodium ≥ 0.9.3 |
| [BSL](https://modrinth.com/shader/bsl-shaders/version/7va59jcf) | 10.1.10 | 本地 REM-Midnight 的原包，放入 shaderpacks |
| [Replay Mod](https://www.replaymod.com/download/) | 26.3-2.6.28 | 录制、运镜和导出 |
| [Lithium](https://modrinth.com/mod/lithium/version/W9og9eYF) / [FerriteCore](https://modrinth.com/mod/ferrite-core/version/d5ddUdiB) | 0.26.6 / 9.0.0 | 分别优化游戏逻辑和内存占用，基础导出通过后添加 |
| [Mod Menu](https://modrinth.com/mod/modmenu/version/l3vdx2pJ) | 21.0.3 | 可选，检查模组和配置 |

备选光影为 [Complementary Reimagined](https://modrinth.com/shader/complementary-reimagined/version/fokAwHpM) 和 [Unbound](https://modrinth.com/shader/complementary-unbound/version/6R8q1g3h) r5.10.1。一次只启用一款，固定相同机位比较发光轨迹、暗部字幕和水面反射。

如粒子或文字绘制成为瓶颈，单独测试 [ImmediatelyFast 1.17.2](https://modrinth.com/mod/immediatelyfast/version/T5V2fmpY)。EntityCulling 和 MoreCulling 留到遮挡测试后再考虑。录制时先不加 Dynamic FPS，避免窗口失焦干扰预览测量。

## M5 验收

本机 1.21.11 Fabric 日志记录过 Iris 1.10.3、Sodium 0.8.1 和 BSL 10.1 加载并进入世界，未验证回放导出。[Iris 驱动说明](https://github.com/IrisShaders/Iris/blob/26.3-new/docs/usage/drivers.md) 提醒了 Apple ARM 的 OpenGL 风险。Iris 1.12.3 新增 Vulkan 光影支持，分别记录实际使用的渲染后端和光影配置。

1. 用 Sodium、Iris 和 Replay Mod 录制 10 秒运镜，先关闭光影，再启用 REM-Midnight 导出同一段 1080p60。检查 600 帧的画面、阴影、水面和拖影。
2. 加入自研模组后，用回放时间重建本曲轨迹和歌词。比较顺播、跳转和导出的同一帧，避免客户端特效遗漏或重复推进。
3. 每次加一个优化模组，复测同一镜头的帧耗时、内存和导出结果。若 REM-Midnight 异常，先换光影，再对照原 1.21.11 环境。
