# 从动作源生成素材

在仓库根目录运行 `bash Mac/fetch-resources.sh`。第一次用 Python 3.11 创建本地虚拟环境，安装 [requirements.txt](requirements.txt) 中的依赖，然后绘制和压缩。无需下载旧安装包，也无需安装 Blender。关节位置已存入 `bake.json`。

- [Cast](Cast) 定义阵容、外观和各人的行动偏好。存档用 `skinID` 识别装扮，互动图集用 `art` 指定目录名，省略时取 `characterID`。[workers.py](workers.py) 生成独立工友、脚和手的定位点、眼球位置和点击区域。
- [render.py](render.py) 按依赖顺序运行绘制脚本。每套配色在独立进程中绘制，输出到 `Art/Generated/`。动作和道具分层，用图块编号引用每一帧。
- [icon.py](icon.py) 用原班三人的绘图代码和系统的 `iconutil` 生成应用图标。16 和 32 像素单独调整轮廓。名单和衣柜头像直接取每套造型的动作帧。
- [hatch.py](hatch.py) 绘制「今天谁带娃」。三条路线共用前 157 帧，最后一次弹起后按选中的工友分开。在 `Mac/` 目录运行 `bash Tests/hatch.sh` 可离屏回放三种结局，检查原速、半速和选人时机。
- [bunny.py](bunny.py) 和 [seal.py](seal.py) 分别绘制奶糖和泡泡。[friends.py](friends.py) 生成 160×204 的透明动作帧、接触阴影和拎起时的过渡。以每个可打断的姿势为起点，预绘 10 帧接到拎起动作。生成时把不同起点的同一步放在一起压缩，播放时按各自的动作路径读取。
- [compact.py](compact.py) 逐组校验点击蒙版，将相邻姿势合并成小页，用 Brotli 无损压缩到 `Mac/Resources/`。调色板之外的颜色保留原值。独立行走时的蒙版另存，排除脚底阴影。
- [Frames.swift](../Player/Frames.swift) 用系统 Compression 框架按需读取。正式运行无需 Python 或联网。

## 只调整大力喝咖啡

完整构建过一次后，在仓库根目录执行以下命令。只重绘这组动作，压缩后重新签名打包并检查图集。

```sh
cd Mac
Art/.venv/bin/python Art/moments.py coffee dali
Art/.venv/bin/python Art/compact.py
bash Player/build.sh
bash Tests/banks.sh
```

可把 `coffee` 换成 `type`、`cinema`、`heat` 或 `cell`。常服图集用 `dali`、`aliu`、`laojiao`、`xiaoman`，对应的夜班图集依次是 `night`（大力薄荷夜班）、`indigo`（阿溜月牙蓝工装）、`ember`（老焦炉火红背心）和 `star`（小满星灯夜班）。存档中的夜班装都用 `skinID=night`。

[shifts.py](shifts.py) 在绘制阿溜和老焦的衣、裤和帽子时切换画笔。月牙与炉火徽跟着帽子转身、下压和弹起。调整这两套造型后，重绘对应的角色库，在 `Mac/` 目录执行 `Art/.venv/bin/python Tests/check_shifts.py`，对照日夜动作的轮廓、锚点、道具和手部。构建应用后执行 `bash Tests/crew.sh --outfits` 可回放换装。

## 只调整小满的萤火检修员

[xiaoman.py](xiaoman.py) 绘制两套造型。[firefly.py](firefly.py) 定义掌心落点、检修动作和花瓣加演。[handoff.py](handoff.py) 用同一帧的双腕位置生成八帧拖起过渡。修改演出后，在 `Mac/` 目录依次重绘两套造型的演出和过渡，再按上方步骤压缩、打包和检查。

```sh
for art in xiaoman star; do
    Art/.venv/bin/python Art/toys.py "$art"
    Art/.venv/bin/python Art/handoff.py "$art"
done
```

改变共用的造型、骨架或笔刷后，重新执行完整构建。

## 发布时压缩图集

日常构建默认使用 Brotli 质量 6。首次直接做发布包，在仓库根目录运行 `bash Mac/fetch-resources.sh --release`，一次完成绘制和质量 10 的压缩。已经有最新原图时，可在 `Mac/` 目录运行下方命令，跳过重绘。两种模式解码后的 RGBA 像素完全相同。切换模式会重新压缩全部图集，质量 10 耗时更长。沿用相同模式时，构建会跳过未变化的图集。

日常构建每套造型单独存一份 v2 图集。发布时使用 v4 相邻颜色表。两套造型的动作轨道、图块顺序和尺寸相同时，共用压缩页和一份 RGBA 色对表，各自的颜色和透明度都能还原。夜班目录的 `poses.bin` 留空，实际数据在配套的日班目录。改了任何一套都会重建这一对。如果色表发生变化，也会重建使用它的其他动作库。

有些串门动作的开头和单人拿手戏完全相同，回礼也会沿用接住道具的姿势。v5 让这些动作直接读取已有的整页，保留各自的时间线和点击区域。无法配对的造型和独立道具仍可用 v2。成对的拖起过渡使用 v6 短码，仍能独立读取一页，保留两套造型各自的手部和道具。播放器也可读取未分页的原始图集和 v1～v5。色表存放位置、每页大小和增量打包见[发布与增量更新](../RELEASE.md#图集与体积)。

```sh
Art/.venv/bin/python Art/compact.py --release
bash Player/build.sh
bash Tests/banks.sh
```

原图和动作素材适用[素材使用说明](../../ARTWORK.md)。
