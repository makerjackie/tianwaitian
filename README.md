# 天外天 · 云阙

**[观看 30 秒短片](https://tianwaitian-yunque.grey-hero-5712.chatgpt.site/#cinema)　·　[亲自飞一遍](https://tianwaitian-yunque.grey-hero-5712.chatgpt.site/#walk)　·　[下载 Blender 工程](https://github.com/makerjackie/tianwaitian/releases/latest/download/Tianwaitian.blend)**

[![天外天 · 云阙，盘龙柱下的行人与云海上的月门](web/art/cover-16x9.jpg)](https://tianwaitian-yunque.grey-hero-5712.chatgpt.site/)

> 梦入青云处，方知天外天。

第 10 秒，把视线往左下移一点。盘龙柱脚下站着两个人，柱子高 100 米。

我和 Codex 用 Python 在 Blender 里建了这座云上宫阙。摄影机从观云台出发，钻过玉带桥，沿石阶入殿，穿过月门后追着白鹤飞向云海。全程约 396 米，720 帧，一镜到底。

想看镜头之外的风景，打开[三维漫游](https://tianwaitian-yunque.grey-hero-5712.chatgpt.site/#walk)，选「跟飞」。拖进度条停在月门前，转过身，试试把晨曦换成月夜。

## 在自己的电脑上飞

仓库已经包含影片、模型、剧照和相机路径。下载或克隆仓库，在根目录启动静态服务器即可。

```sh
python3 -m http.server 8080 --bind 127.0.0.1 --directory web
```

访问 [http://127.0.0.1:8080/](http://127.0.0.1:8080/)。漫游需要 WebGL 2 和 DecompressionStream。网页加载从 Blender 导出的建筑网格，在浏览器里单独计算光照、山雾与云层。网页与正片共用相机路径，细节和光影有所不同。

## 改造这座宫殿

可以直接打开 [Releases 中的 Tianwaitian.blend](https://github.com/makerjackie/tianwaitian/releases/latest)，也可以从零生成。使用 Blender 5.2.3 和 Python 3.10 或更高版本，将 `blender` 加入 PATH，再运行以下命令。

```sh
cd blender
python3 project.py build
python3 project.py preview --frame 250
```

打开 `build/Tianwaitian.blend`，按数字键盘 0 切到影片机位。第 250 帧的预览保存在 `build/preview/0250.png`。场景约有 824 万个三角面，建议先测试这一帧，再安排全片渲染。

| 想改什么 | 从这里开始 |
| --- | --- |
| 殿堂尺度、飞行镜头 | [主体建模和摄影机](blender/stage.py) |
| 盘龙、月门和石阶 | [龙纹](blender/dragon.py) · [月门](blender/moongate.py) · [台阶](blender/landings.py) |
| 云海、斜光和群鹤 | [体积云](blender/storm.py) · [浮尘](blender/sundust.py) · [飞鹤](blender/cranes.py) |
| 渲染、调色和导出网页模型 | [Blender 操作说明](blender/README.md) |
| 在自己的网站上部署漫游 | [网页说明](web/README.md) · [实时渲染代码](web/world.js) |

[![云海之上的建筑](web/art/681.jpg)](https://tianwaitian-yunque.grey-hero-5712.chatgpt.site/#stills)

## 授权

MakerJackie 创作的代码、模型、相机数据、静帧和无声动画采用 [MIT 许可证](LICENSE)。下载的 Blender 工程中由本项目生成的场景与动画也采用相同许可。片名字图使用 Ma Shan Zheng 字体，字体许可见 [OFL](web/art/OFL.txt)。

线上配乐版的音乐节选自[参考视频](https://www.bilibili.com/video/BV1wEuu6sEdb/)，不包含在开源仓库和工程下载中。制作自己的版本时，可以按 [合成说明](blender/README.md) 加入已获授权的音乐。
