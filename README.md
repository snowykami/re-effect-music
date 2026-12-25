# REM · Minecraft 音乐演出

**I 打开导演面板，H 查看快捷键，空格播放或暂停。**

## 快捷键

按 I 进入导演模式。用 Esc 或 I 收起面板后，导演机位保留自由鼠标，底部悬浮进度条可点击或拖动定位，不改变歌词位置。再按 I 展开，按 Esc 打开游戏菜单。按 H 可打开面板查看帮助。聊天和游戏菜单中不会触发演出快捷键。

| 操作 | 按键 |
| --- | --- |
| 播放 / 暂停 | 空格 |
| 跳转章节 | 数字 1–9（按作品章节数） |
| 定位 / 逐帧 / 回到开头 | 按住鼠标左键拖动时间轴 / ← → / Home |
| 切换音轨（含静音），当前实例按作品记住选择 | M 依次切换 |
| 切换倍速 | R |
| 设入点 / 设出点 / 开关循环 | Shift + I / O / L |
| 从当前镜头脱离 / 回到导演机位 | C |
| 开关粒子 | P |
| 切换全屏和窗口 | F |
| 收起面板，保留贴底进度条 | Esc 或 I |
| 停止演出，交还相机 | X |

收起面板后按 **C**，收起底栏并从当前画面原地接手飞行，再按 **C** 回到当前时间的分镜。自由飞行时空格和数字键留给 MC，按 I 打开面板可恢复全部演出快捷键。音符盒受游戏主音量控制，整曲试听音量独立。

## 快速看景

进入导演模式后收起面板，在聊天栏输入 `/rem:tp` 查看当前作品的传送点。输入 `/rem:tp ` 后按 Tab 可补全。跳到章节或自定义机位会定位演出时间并暂停，方便自由飞行看细节。

| 命令 | 用途 |
| --- | --- |
| `/rem:tp 2` | 跳到第二章，也能直接用章节名 |
| `/rem:tp 中控室` | 查看《昔涟》的 Luna 推杆场景 |
| `/rem:tp save 水边` | 保存当前时间、位置和朝向 |
| `/rem:tp 水边` | 回到保存的机位 |
| `/rem:tp remove 水边` | 移除自定义点 |
| `/rem:tp last` | 取回上次自由机位，保留当前进度 |

传送点按作品分开保存。详见[自由机位与传送点](docs/director.md#自由机位与传送点)。

## 启动工作区

运行 `uv run engine/preview.py --list` 查看作品。用 `uv run engine/preview.py endless-dreams` 启动，或用 `--last` 返回上次的作品。只有一个配置完整的作品时可以省略名称。

换设备请先按[另一台 Mac 的导出测试](docs/director.md#另一台-mac-的导出测试)准备客户端和本地素材。运行 `uv run engine/preview.py endless-dreams --doctor` 核对路径，找不到时复制 [.env.example](.env.example) 为 `.env` 填写本机配置。

[首次构建](docs/director.md#构建和验证) · [打包整合包](docs/modpack.md) · [AI 知识库](docs/README.md)

启动加 `--watch`，保存作品代码、模型、歌词或光影后自动构建，导演面板显示结果。试改地图用 `--isolated --watch`，只在临时副本更新方块。AI 修改作品后须同轮完成生成和构建。手动命令及限制见 [运行中更新](docs/director.md#运行中更新)。

## 作品演示

- **《昔涟》（Ripples of Past Reverie）**（`works/ripples-of-past-reverie`）：[Bilibili 4K 120帧 HDR / Hi-Res 成品](https://www.bilibili.com/video/BV1bKShzVEQi/)
- **《Endless Dreams》**（`works/endless-dreams`）：[Bilibili 成品](https://www.bilibili.com/video/BV1tnSAzFEhX/)

## 开源协议与版权说明

- **引擎与工具代码**（`core/`、`engine/`、`tools/`、`studio/` 等）：采用 [GNU GPL-3.0](LICENSE) 协议开源。
- **原创作品编排与自设素材**（`works/` 下的原创分镜脚本、粒子编排及 SnowyKami 自设皮肤）：采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans)（署名-非商业性使用-相同方式共享）。
- **第三方版权声明**：作品涉及的原曲、歌词时间轴（如 AMLL TTML DB）、游戏角色设定及第三方字体（见 [engine/licenses/](engine/licenses)）版权均归原权利人所有，本仓库仅作非商业技术学习与粉丝二创用途，不包含任何私有版权音频或视频文件。
