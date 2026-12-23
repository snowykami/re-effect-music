# REM · Minecraft 音乐演出

**I 打开导演面板，H 查看快捷键，空格播放或暂停。**

## 快捷键

按 I 进入导演模式。用 Esc 或 I 收起面板后，导演机位仍可直接使用快捷键。按 H 可打开面板查看帮助。聊天和游戏菜单中不会触发演出快捷键。

| 操作 | 按键 |
| --- | --- |
| 播放 / 暂停 | 空格 |
| 跳转章节 | 数字 1–7 |
| 定位 / 逐帧 / 回到开头 | 按住鼠标左键拖动时间轴 / ← → / Home |
| 切换音轨（含静音），当前实例按作品记住选择 | M 依次切换 |
| 切换倍速 | R |
| 设入点 / 设出点 / 开关循环 | Shift + I / O / L |
| 自由机位 / 导演机位 | C |
| 开关粒子 | P |
| 切换全屏和窗口 | F |
| 收起面板，保留演出 | Esc 或 I |
| 停止演出，交还相机 | X |

收起面板后按 **C** 自由飞行，再按 **C** 回到分镜。自由飞行时空格和数字键留给 MC，按 I 打开面板可恢复全部演出快捷键。音符盒受游戏主音量控制，整曲试听音量独立。

## 启动工作区

运行 `uv run engine/preview.py --list` 查看作品。用 `uv run engine/preview.py endless-dreams` 启动，或用 `--last` 返回上次的作品。只有一个配置完整的作品时可以省略名称。

换设备请先按[另一台 Mac 的导出测试](docs/director.md#另一台-mac-的导出测试)准备客户端和本地素材。运行 `uv run engine/preview.py endless-dreams --doctor` 核对路径，找不到时复制 [.env.example](.env.example) 为 `.env` 填写本机配置。

[首次构建](docs/director.md#构建和验证) · [打包整合包](docs/modpack.md) · [AI 知识库](docs/README.md)
