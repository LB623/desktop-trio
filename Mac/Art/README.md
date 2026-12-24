# 互动动作素材

这里的脚本把关节动作和分层像素画打包成动画帧、点击区域和拖起过渡。构建 Mac 应用时可直接使用发布版素材，无需安装 Python。

## 试做大力喝咖啡

在仓库根目录执行以下命令。示例使用 Apple Silicon、Python 3.11 和下列版本的依赖。

```sh
cd Mac
python3.11 -m venv Art/.venv
source Art/.venv/bin/activate
python3 -m pip install skia-python==144.1 Pillow==10.4.0 numpy==1.26.4
python3 Art/moments.py coffee dali
```

看到 `PASS dali coffee 229 88 148` 即表示两条分支都已生成。打开 `Art/Generated/Moments/dali/coffee/` 可以找到 7 个文件。主目录包含图块、索引、动作轨迹和分支时机，`Pickup/` 包含拖起过渡。重复执行会覆盖同一组生成文件，应用内的素材保持不变。

可将 `coffee` 换成 `type`（跟打）、`cinema`（偷看）、`cell`（电量）或 `heat`（散热）。角色可选 `dali`、`night`（大力夜班装）、`aliu` 或 `laojiao`。每次用单独的 Python 进程运行一组动作，让各套皮肤的配色彼此独立。

想直接看图，可执行 `python3 Art/cards.py`，在 `Art/Generated/` 查看两张牌桌样张。

## 范围

`bake.json` 提供预先算好的关节位置。这里还包含牌局、玩具、串门和桌面联动的绘制代码。部分脚本依赖先生成的道具或动作，例如生成搬运事件前需先执行 `python3 Art/crate.py`。本目录未包含全部基础角色图集和整套资源构建流程，不能单独重建完整应用。
