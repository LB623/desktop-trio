# 从动作源生成素材

在仓库根目录运行 `bash Mac/fetch-resources.sh`。第一次用 Python 3.11 创建本地虚拟环境，安装 [requirements.txt](requirements.txt) 中的依赖，然后绘制和压缩。无需下载旧安装包，也无需安装 Blender。关节位置已存入 `bake.json`。

- [Cast](Cast) 定义阵容、外观和各人的行动偏好。[workers.py](workers.py) 生成独立工友、脚和手的定位点、眼球位置和点击区域。
- [render.py](render.py) 按依赖顺序运行绘制脚本。每套配色在独立进程中绘制，输出到 `Art/Generated/`。动作和道具分层，用图块编号引用每一帧。
- [hatch.py](hatch.py) 绘制「今天谁带娃」。三条路线共用前 157 帧，最后一次弹起后按选中的工友分开。运行 `bash Tests/hatch.sh` 可在 Mac 目录离屏回放三种结局，检查原速、半速和选人时机。
- [compact.py](compact.py) 逐组校验点击蒙版，将相邻姿势合并成小页，用 Brotli 无损压缩到 `Mac/Resources/`。调色板之外的颜色保留原值。独立行走时的蒙版另存，排除脚底阴影。
- [Frames.swift](../Player/Frames.swift) 用系统 Compression 框架按需读取。正式运行无需 Python 或联网。

## 只调整大力喝咖啡

完整构建过一次后，在仓库根目录执行以下命令。第一条只重绘这组动作，第二条跳过没变的图集，第三条重新签名打包。

```sh
cd Mac
Art/.venv/bin/python Art/moments.py coffee dali
Art/.venv/bin/python Art/compact.py
bash Player/build.sh
bash Tests/banks.sh
```

可把 `coffee` 换成 `type`、`cinema`、`heat` 或 `cell`。角色可选 `dali`、`night`（大力夜班装）、`aliu` 或 `laojiao`。改变共用的造型、骨架或笔刷后，重新执行完整构建。

原图和动作素材适用[素材使用说明](../../ARTWORK.md)。
