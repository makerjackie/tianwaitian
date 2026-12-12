# 天外天 · 云阙 / Blender

整座云殿由 Python 生成。场景以米为单位，Z 轴向上。先建模即可打开工程，拖动时间轴预览 720 帧的一镜飞行。第 07 个集合里有一条默认隐藏的摄影机轨迹，开启集合后可见，轨迹本身不参与渲染。

## 先看一帧

以下命令在本目录执行。使用 Blender 5.2.3 和 Python 3.10 以上版本。请把 Blender 加入 PATH，或在每个需要它的命令后附上 `--blender "/path/to/blender"`。场景含约 824 万个三角面，建议使用支持 EEVEE 的独立渲染机。开源工程不需要网络服务、贴图下载或插件。

```sh
python3 project.py build
python3 project.py preview --frame 250
```

第一步生成 `build/Tianwaitian.blend` 和 `build/notes/flight.csv`，第二步用 8 个采样渲染 `build/preview/0250.png`，分辨率 960 × 540。打开工程后按数字键盘 0 切换相机视角。也可只用 Blender 生成工程。

```sh
blender -b --factory-startup --python-exit-code 1 -P stage.py
```

## 导出正片

渲染 PNG 用 Blender 自带的 Python。调色与视频合成需要另行安装外部 Python 依赖和带 libx264 的 FFmpeg。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python project.py render
python project.py encode
```

默认输出 `build/Tianwaitian.mp4`，1920 × 1080、24 fps、30 秒、无声。若使用自己的已授权音频，执行 `python project.py encode --audio "music.wav"`。音频从片头开始，长于影片时截短，短于影片时末尾补静音，另存 `build/Tianwaitian-audio.mp4`。发布版配乐不随源码分发。

- 从空目录一次跑完建模、渲染、合成，可用 `python project.py movie --output-dir build-new`。分步操作时给每个命令传同一个 `--output-dir`。
- 先验证短片段时，给 `render` 和 `encode` 都加上 `--start 250 --end 273`，得到 24 帧试片。帧从 1 开始，包含结束帧。
- `render` 默认跳过已生成的正片 PNG。修改模型或运镜后请更换输出目录，或加 `--overwrite`，以免复用旧帧。预览图使用单独目录。
- 编码器在影片全部写完以后才替换目标 MP4。输出失败时检查 Blender 渲染日志、剩余空间和 FFmpeg 的 libx264 支持。

## 其他输出

| 命令 | 产物 |
| --- | --- |
| `python3 project.py web` | `build/web/art/palace.dat` 与 `build/web/route.json`，供网页三维漫游加载。按同样相对路径复制到网页静态目录即可更新。 |
| `python3 project.py check` | `build/notes/clearance.json`，检查摄影机与静态几何的净空，排除云、飞鹤与浮尘。 |
| `python project.py stills` | 8 张 3840 × 2160 静帧，32 个采样，关闭运动模糊。原图在 `build/posters/`，调色版在 `build/stills/`。 |

## 改造入口

- 建筑与镜头见 [stage.py](stage.py) 的 `assemble()`、`hall()`、`camera()`。楼梯和悬廊见 [landings.py](landings.py) 与 [highwalk.py](highwalk.py)，金龙纹饰见 [dragon.py](dragon.py)。
- [storm.py](storm.py) 驱动翻卷的体积云，[sundust.py](sundust.py) 控制斜光和浮尘，[cranes.py](cranes.py) 驱动群鹤。调整太阳方向时同步修改 `stage.py`、`storm.py` 和 `finish.py` 的光轴。
- [finish.py](finish.py) 按每帧的相机方向计算高光扩散、色调和颗粒。[webmesh.py](webmesh.py) 另行抽取适合浏览器的建筑几何。网页与 Blender 使用两套光照实现。
