# 发布与增量更新

主仓库保留程序、绘制脚本、测试和封面。安装包、完整图集和离屏验收原片留在 Git 之外。发布用 [GitHub Releases](https://github.com/LB623/desktop-trio/releases)。以下命令在仓库根目录执行。

2.0 的工坊位于 `Mac/Studio/Studio.html`。构建时随 Mac 应用签名。独立附件 `desktop-trio-studio.zip` 收录同一 HTML、工坊说明、LICENSE、ARTWORK.md 和两份经核对的原创示例 `sprig.trio` 与 `tuque.trio`。个人项目和原图不进入仓库或安装包。离屏验收方法见[验证说明](../README.md#看代码和验证)。

首页为每支演示固定对应的发行版本。2.0 的换图演示用 `desktop-trio-personal.mp4`。1.60 的云朵邮局用 `desktop-trio-post.mp4`。1.50 的掌心萤火用 `desktop-trio-palm.mp4`。1.40 的隔天回礼用 `desktop-trio-gifts.mp4`。其余三支基础演示沿用 1.30 附件。窗边朋友与小屏对照片用 `desktop-trio-preview.mp4`，工友小剧场用 `desktop-trio-workers.mp4`，小屏放大演示用 `desktop-trio-lcd.mp4`。发布前按[验证说明](../README.md#看代码和验证)重放，确认影片与当前程序一致，再核对附件名和校验值。

## 用补丁升级

需要 Python 3.11 和上次下载的原始 ZIP。补丁只适用于发行说明中列出的起始版本。请先把文件放到同一台 Mac 的本地磁盘上，留足新 ZIP 的空间。输出目录须支持硬链接，例如本机的 APFS 卷。

下面用 1.17 升 1.18 示范文件名。实际使用时，请换成手中两个版本的名字。先用 `shasum -a 256` 和发行说明中的摘要核对下载的补丁，完成后再核对还原出的 ZIP。

```sh
shasum -a 256 dist/v1.17-to-1.18.dtpatch
python3.11 Mac/delta.py apply \
  dist/desktop-trio-1.17-macOS-arm64.zip \
  dist/v1.17-to-1.18.dtpatch \
  dist/desktop-trio-1.18-macOS-arm64.zip
shasum -a 256 dist/desktop-trio-1.18-macOS-arm64.zip
```

补丁工具只读旧包。校验补丁和旧包后，把原样保留的内容和变化部分组装成新的完整 ZIP，再校验结果。工具不会把 ZIP 展开成应用目录，也不会启动应用或修改已安装的版本。目标文件已存在时会停止。校验失败时请检查版本及下载是否完整，或直接取完整包。

## 制作完整包

正式发布建议从干净的源码目录开始。按[构建说明](../README.md#从源码构建)准备好 Python 3.11 和 Xcode 工具。直接用 `--release` 绘制并压缩一次。

```sh
bash Mac/fetch-resources.sh --release
bash Mac/Player/build.sh
bash Mac/Tests/banks.sh
python3.11 Mac/package.py
```

已有最新原图集和图标时，可将第一条命令换成 `Mac/Art/.venv/bin/python Mac/Art/compact.py --release`。如果原图、打包素材和应用之间出现多余或缺失的文件，先查明来源。换过目录结构或压缩模式时，在新目录重建可避免混入过期素材。

逐像素检查通过后，打包工具会核验本地签名和 arm64 架构，保留应用中文名和程序执行权限，在 `dist/` 生成以版本命名的 ZIP 并打印 SHA-256。这个签名是本地签名，未经过 Apple 公证。

## 单角色体验版

生成运行素材后，选择 `Friends/list.json` 中的一个角色。下例只打包奶糖，换用 `seal` 时应用名为「底下那仨·泡泡」。每位伙伴各有自己的应用标识和偏好。若目标应用已经存在，请用 `--output` 指定新的父目录，并把对应路径传给测试与打包脚本。测试命令在 `Mac` 目录解析相对路径，下面使用绝对路径。

```sh
python3.11 Mac/Solo/build.py bunny
bash Mac/Tests/solo.sh "$PWD/Mac/底下那仨·奶糖.app"
python3.11 Mac/package.py "$PWD/Mac/底下那仨·奶糖.app"
```

演示需要 FFmpeg 和绘图环境。测试命令末尾加 `--check` 时只做离屏回放和计时。测试包括连续拎起、道具中断、睡眠、暂停和离场重返。每次运行的输出目录由脚本打印。单角色版没有 USB 或系统输入采集模块。发布附件名在版本号后加角色标识，例如 `-bunny-macOS-arm64.zip`。

## 图集与体积

日常构建使用独立的 v2 图集。发布时，程序从同一角色的每个动作库中均匀抽取至多 48 张切片，统计相邻像素的颜色组合，生成 `Characters/<角色>/neighbors.bin`。两套造型只有在轨道、尺寸和排列一致时才共用压缩页。无法配对的库可以独立保存。每个角色都有自己的色表，改一个角色不会改变其他人的色表。

v4 按相邻颜色的序号存储像素。色表以外的值保留完整 RGBA，包括完全透明处的 RGB。普通页解压后最多 2 MiB，拖起动作的页最多 1 MiB。新图块使用标记 5，旧版的标记 4 仍表示两套完整像素。播放器也可读原始图集和 v1～v3。发布时应整套复制资源，不能用新版色表搭配旧版压缩页。

v5 只复用同一角色、同一色表和相同两套造型的 v4 整页。三位老工友的串门起手可以借用各自的单人动作，大力回礼可以借用之前接住道具的动作。拖起中断只与相应的拖起动作配对。`pages.json` 中的 `shared` 标出开头有几页来自配对的库。播放器按固定的目录关系找到它们，一张图块只解压一页。旧播放器无法读取 v5，发布请保留完整的应用和配套素材。

1.30 的 v6 只用于成对造型的 `Pickup` 过渡。常用的前三个相邻颜色编号各占两位，第四种值表示另读一个原始编号。每四个像素按低位在前放进一个字节，最后不足四个时高位补零。扩展颜色和原始 RGBA 例外仍按原顺序保存。共享页只能引用同为 v6 的直接来源。播放器继续读取 v1 至 v5 和原始图库。

首次切换压缩格式会改动大量文件，通常直接发完整包更合适。以后只改程序时，保留相同的绘制环境、图集和打包方式，补丁就能复用旧版大部分内容。

## 制作增量包

可选。两版都要用完整原始 ZIP。下例假定刚生成的 1.18 包还在 `dist/`。补丁大小取决于这次更换的图集数量和打包格式。改动范围很大时可以只发布完整包。

```sh
python3.11 Mac/delta.py make \
  dist/desktop-trio-1.17-macOS-arm64.zip \
  dist/desktop-trio-1.18-macOS-arm64.zip \
  dist/v1.17-to-1.18.dtpatch
python3.11 Mac/delta.py apply \
  dist/desktop-trio-1.17-macOS-arm64.zip \
  dist/v1.17-to-1.18.dtpatch \
  dist/roundtrip-1.18.zip
cmp dist/desktop-trio-1.18-macOS-arm64.zip dist/roundtrip-1.18.zip
```

发布前核对 `git status --short` 和 `git diff --cached --stat`。发行说明写清起止版本，附上完整 ZIP、补丁及各自的 SHA-256。ESP32 另发[固件源码包](../ESP32/固件说明.md)，板上备份和本地构建的镜像留在自己的设备上。
