# 道具建模与实机检查

用代码写 REM JSON 和 PNG，或把建模软件导出的 OBJ 挂在骨骼上。示例见[昔涟道具生成器](../works/ripples-of-past-reverie/scene/props.py)。作品目录中的成品可直接构建。仅重新生成这套示例时才需要本地改编谱 cyrene.mid，生成器会覆盖七件示例的同名文件。

## 看样品

按[导演模式](director.md)准备好昔涟的地图与音源，在仓库根目录运行

```sh
uv run engine/preview.py ripples-of-past-reverie --props --isolated --effects full
uv run engine/preview.py ripples-of-past-reverie --props --background --stills 0 0.65 1.2 2.2 3 3.7 4.2 5.2
```

前 3 秒看全景，后 3 秒看相册。展示机位只在昔涟实现。琴弦取自谱面前 6 秒，旗面按两拍循环。示例相册用像素风景占位。默认演出保持原机位。

## 自制道具

在作品的 models 目录放同名的 tile.json 和 tile.png。文件名使用小写英文字母、数字、短横线或下划线。一个模型共用一张 PNG 图集。下面的面以左下角为局部原点，宽高各一格，一秒内绕 Y 轴转 45 度。

```json
{"bones":[{"parent":-1,"offset":[0,0,0],"keys":[[0,0,0,0],[1,0,45,0]],
"faces":[[[0,0,0,0,1],[1,0,0,1,1],[1,1,0,1,0],[0,1,0,0,0]]]}]}
```

- 每个顶点依次写 XYZ 和 UV。Y 向上，UV 左上为零、右下为一。每面三或四点，按顶点顺序算法线。使用实体裁切材质，适合不透明或透明镂空。
- parent 为父骨骼的数组下标，父级排在前面，根为 -1。offset 是相对父级的关节位置。keys 按局部秒数严格递增，每项为秒、X、Y、Z 角度，先转 X 再 Y 再 Z。四元数按短弧插值，区间外保持端点。连续整圈可分为数段小于 180 度的转动。
- 每面刚性绑定一根骨骼。翻页和旗面用相邻条带串成骨链，弯曲由关键帧控制。没有布料碰撞、重力求解或多骨骼权重蒙皮。
- 也可以写 `{"bones":[{"obj":"tile.obj"}]}`。OBJ 放同一目录，要求三角面或四边面、每点带 UV，导入时翻转 V。先在编辑器中烘焙变换并合并图集。忽略 MTL 和导出法线。暂不读取 bbmodel、GLB 或外部骨骼动画。

在作品的 models 回调中调用下例。命名空间使用 mod/project.json 的 id。位置为世界坐标，随后是三个角度、统一缩放和动画局部秒数。

```java
m.prop("rem_cyrene:tile", 0, 80, 0, 0, 25, 0, 1, frame.seconds());
```

模型随作品模组构建，缓存至客户端退出。修改后重新启动预览。没有实体与碰撞箱，不会写入地图。测试命令为 `uv run python -m unittest discover -s engine/test -p test_props.py`。
