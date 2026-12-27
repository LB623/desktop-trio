# 发布与增量更新

主仓库保留程序、绘制脚本、测试和封面。安装包、完整图集和离屏验收原片留在 Git 之外。发布用 [GitHub Releases](https://github.com/LB623/desktop-trio/releases)。以下命令在仓库根目录执行。

2.3 的 Mac 包沿用 2.0 的工坊和固件。工坊位于 `Mac/Studio/Studio.html`。构建时随 Mac 应用签名。独立附件 `desktop-trio-studio.zip` 收录同一 HTML、工坊说明、LICENSE、ARTWORK.md 和两份经核对的原创示例 `sprig.trio` 与 `tuque.trio`。个人项目和原图不进入仓库或安装包。离屏验收方法见[验证说明](../README.md#看代码和验证)。

首页为每支演示固定对应的发行版本。2.3 用 `desktop-trio-shift.mp4`。2.2 用 `desktop-trio-window.mp4`。独立奶糖预览与上版逐字节相同，沿用 2.1 的附件。2.1 用 `desktop-trio-light.mp4` 和 `desktop-trio-bunny.mp4`。2.0 的换图演示用 `desktop-trio-personal.mp4`。1.60 的云朵邮局用 `desktop-trio-post.mp4`。1.50 的掌心萤火用 `desktop-trio-palm.mp4`。1.40 的隔天回礼用 `desktop-trio-gifts.mp4`。其余三支基础演示沿用 1.30 附件。窗边朋友与小屏对照片用 `desktop-trio-preview.mp4`，工友小剧场用 `desktop-trio-workers.mp4`，小屏放大演示用 `desktop-trio-lcd.mp4`。发布前按[验证说明](../README.md#看代码和验证)重放，确认影片与当前程序一致，再核对附件名和校验值。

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

正式构建使用空的 `Mac/Resources` 目标。为保护旧资源，脚本发现该目录已存在时会退出。第一次构建用 `Mac/Ink/build.sh` 获取固定版本的 rust-skia 头文件和 arm64 CPU 静态库。两份归档的 SHA-256 固定在脚本里，每次构建时校验。保留 `Mac/.build/Ink/sdk`、绘图虚拟环境和已安装依赖即可在本机复用。SDK 和原图集留在 Git 之外。

已有完整的 `TRIO_PICTURES=1` 绘制结果时，以下命令可单独重打到新的 `Mac/Packed` 目录。已存在的应用请另选输出位置。普通绘制的中间图集缺少指令记录，需要重新绘制。

```sh
bash Mac/Ink/build.sh
Mac/Art/.venv/bin/python Mac/Art/pictures.py Mac/Art/Generated Mac/Packed
Mac/Art/.venv/bin/python Mac/Art/icon.py Mac/Packed/AppIcon.icns
xcrun swiftc -O -parse-as-library Mac/Tests/ShadowCalibration.swift -o Mac/.build/shadow-calibration
Mac/.build/shadow-calibration Mac/Packed/Friends/shadow.bits
xcrun swiftc -O -parse-as-library Mac/Tests/Surface.swift Mac/Tests/ActorCalibration.swift -o Mac/.build/actor-calibration
Mac/.build/actor-calibration Mac/Packed/SceneSampling.bin
bash Mac/Player/build.sh Mac/Packed
bash Mac/Tests/banks.sh
```

`Mac/Art/compact.py --release` 仍可用于重建旧式像素库。应用只从自身的 `Contents/Frameworks` 加载 `libTrioInk.dylib`，随附 Skia 的许可文件。命令行验收可通过 `TRIO_INK_LIBRARY` 指定本机的对应构建。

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

2.1 的 v7 保存按原有绘制顺序记录的路径、填色和透明度等指令。制作时，以原始 RGBA 为准，重放指令并逐像素比对。少量差异保存精确位置与颜色。无法直接重放或修补代价较高的切片使用原始像素。记录的长度和 CRC 校验涵盖图块身份、造型通道和尺寸。定版后必须核对所有切片、隐藏 RGB 和点击位，不能只看预览。个人作品始终走独立 PNG 路径。

播放时每个动作库只读取需要的页。下一拍的身体、手和道具可以在后台准备，命中时仍按实际图块编号取用。松手、换装或取消动作即时生效。大页淘汰时归还映射。四位工友各自活动时，暂停后静止的窗口停止重复绘制，定位、换装与显示器变化会触发重绘。

工友每帧的独立点击位图用 `HIT1` 共享相同的 256 位横行。启动时验证长度、行号和校验码，点击时直接查一行。旧的无头位图按原长度读取。文件长度恰好与旧格式相同时按旧格式处理，发行校验还须验证完整 ZIP 的 SHA-256 和应用签名。

日常构建使用独立的 v2 图集。旧版压缩时，程序从同一角色的每个动作库中均匀抽取至多 48 张切片，统计相邻像素的颜色组合，生成 `Characters/<角色>/neighbors.bin`。两套造型只有在轨道、尺寸和排列一致时才共用压缩页。无法配对的库可以独立保存。每个角色都有自己的色表，改一个角色不会改变其他人的色表。

v4 按相邻颜色的序号存储像素。色表以外的值保留完整 RGBA，包括完全透明处的 RGB。普通页解压后最多 2 MiB，拖起动作的页最多 1 MiB。新图块使用标记 5，旧版的标记 4 仍表示两套完整像素。播放器也可读原始图集和 v1～v3。发布时应整套复制资源，不能用新版色表搭配旧版压缩页。

v5 只复用同一角色、同一色表和相同两套造型的 v4 整页。三位老工友的串门起手可以借用各自的单人动作，大力回礼可以借用之前接住道具的动作。拖起中断只与相应的拖起动作配对。`pages.json` 中的 `shared` 标出开头有几页来自配对的库。播放器按固定的目录关系找到它们，一张图块只解压一页。旧播放器无法读取 v5，发布请保留完整的应用和配套素材。

1.30 的 v6 只用于成对造型的 `Pickup` 过渡。常用的前三个相邻颜色编号各占两位，第四种值表示另读一个原始编号。每四个像素按低位在前放进一个字节，最后不足四个时高位补零。扩展颜色和原始 RGBA 例外仍按原顺序保存。共享页只能引用同为 v6 的直接来源。播放器继续读取 v1 至 v5 和原始图库。

首次切换压缩格式会改动大量文件，通常直接发完整包更合适。以后只改程序时，保留相同的绘制环境、图集和打包方式，补丁就能复用旧版大部分内容。

## 工友图层与回放

2.3 在 2× 屏幕上按场景原有的层级、方向、透明度和位置合成工友。角色、道具、命中和小屏投影继续使用同一份状态。没有画面变化时不再交图。一次换装涉及多人时，先并行准备各人的目标姿态，再在同一拍应用。暂停时也可以换装。拎起或换手打断剧情后，松手仍按当下的动作接回。

`SceneSampling.bin` 存放梦泡和呼噜缩放时处在像素边界的采样位置。用上方两条校准命令从色块生成，表中不含角色图像。校准不可用时，睡醒仍由 SpriteKit 绘制。屏幕倍率不符、未收录的缩放、星标、键盘回声、掌心灯和特殊效果也会回到原渲染。回切前先检查状态，等新画面准备好再换。

窗边朋友只缓存当前待机或睡眠循环的相邻帧差分和点击掩码。每个活跃画布的可回收压缩块最多 2.5 MiB，索引和前帧另计。前后姿态或方向不符、容量不足、内容被回收时直接按原图重画。缓存不写盘，离场时释放。

从仓库根目录执行。测试只用离屏场景和内存中的模拟屏。

```sh
bash Mac/Tests/work-meter.sh
bash Mac/Tests/cache-tour.sh --planes
bash Mac/Tests/work-film.sh
```

第一项分别测单人、围桌三人、四人独立活动、围桌加小满和两位窗边朋友、四位工友加四位窗边朋友。在第 35 秒为独立工友点播，再每隔 28 秒加演，让两版表演时刻对齐。自然首次表演和睡眠仍由场景触发。每秒和操作时取样原始画面，每六帧计入一份模拟小屏数据。第二项连续跑两轮，记录原始 BGRA、命中和协议摘要。在 `--planes` 后依次附上 Player 目录、应用目录和旧版过程目录，就会逐帧比对。第三项将同一时刻的透明图层逐像素对照 SpriteKit，配合虚拟 I²C 总线重建 36 秒预览，解码核对每一帧的屏幕点阵。需要 FFmpeg 和绘图环境。

对比另一版时，给第一个脚本追加对应的 Player 和已构建应用目录。场景时间按 60 帧推进，旧渲染等 GPU 完成，新图层等内容提交。画面取样在单帧计时之外，进程累计 CPU 时间包括检查开销。两种测量均不包含桌面窗口和系统最终合成。

2.2 和 2.3 交替按旧、新、新、旧执行，每轮启一个新进程。第 60 秒内存单位为 MiB，P95 取前 60 秒，单位毫秒，跳过冷启动。每版列两轮的均值。

| 工友和窗边朋友 | 物理占用 2.2 → 2.3 | RSS 2.2 → 2.3 | P95 2.2 → 2.3 |
| --- | ---: | ---: | ---: |
| 单个工友 | 198.25 → 92.05 | 120.01 → 130.41 | 3.04 → 2.97 |
| 围桌三人 | 211.98 → 111.79 | 127.56 → 143.79 | 4.27 → 3.82 |
| 分开的四位工友 | 224.85 → 138.67 | 148.00 → 180.99 | 3.36 → 3.33 |
| 围桌、小满和两位朋友 | 237.58 → 136.88 | 153.72 → 177.10 | 4.90 → 4.35 |
| 分开的四位工友和四位朋友 | 240.33 → 148.21 | 166.41 → 203.38 | 4.15 → 3.42 |

物理占用取 macOS 的 `phys_footprint`。八人场景的图形内存记账项从 130.70 降到 0.08 MiB，RSS 仍然上升。继续让窗边朋友离开、重返 20 次，再活动 30 秒，2.3 的物理占用为 153.08 MiB。两轮各自峰值取平均是 160.50 MiB。五组活动期间都没有超过 16.67 毫秒的帧。八人场景首帧包括启动，平均耗时 647.89 毫秒。定位、切换显示器倍率和带特效的回退另验画面，未计入此表。

只留窗边朋友的专项没有加载工友缩放表。缓存省下循环绘制的时间，也可能占用更多内存。两位窗边朋友活动 60 秒，累计 CPU 时间从 8.56 降到 1.17 秒，物理占用从 76.64 增到 79.91 MiB。四位窗边朋友的物理占用接近持平，RSS 从 116.50 增到 126.87 MiB。

## 窗边角色的内存与画面

2.2 在 2× 屏幕用 160×204 的预乘 BGRA 图层显示一位窗边朋友。动作时钟、锚点、命中和名单仍来自同一个场景。构建时用离屏 SpriteKit 测出脚底阴影恰好落在像素边界时的取样，`Friends/shadow.bits` 共 2,408 字节。校准缺失、校验失败、图层不匹配或倍率不是 2× 时使用 SpriteKit，回到 2× 后重新选择画布。不要将换屏的离屏复验当成真机跨屏测试。

从仓库根目录执行以下命令。样例取自 2.0 工坊包。删去最后的 `--full` 可以只测窗边场景，`--compare` 只校验画面。程序不会打开窗口或读写用户偏好。

```sh
bash Mac/Tests/viewport-check.sh Mac/底下那仨.app /path/to/sprig.trio /path/to/tuque.trio --full
```

脚本先验证阴影表、两种朝向、动作中断、倍率回退、点击和小屏。每组再按原渲染、新渲染、新渲染、原渲染的顺序启动四个独立进程。每次运行 60 秒场景、20 次离场重返、30 秒继续待机和 5 秒暂停。用场景时间统计，不包含 AppKit 窗口或系统合成。原渲染等待 GPU 完成，新渲染提交同版图层。`--full` 增加工友资源和故事校验、菜单图及每六帧一次的模拟小屏数据。暂停段只量绘制开销。单角色版另跑 `Tests/solo.sh`，不含工友和小屏。

发行复验还用上一版源码、对应应用内的资源交替运行。四位窗边朋友同场第 60 秒，2.1 与 2.2 的 `phys_footprint` 均值分别为 210.0 和 81.4 MiB，RSS 分别为 128.0 和 115.15 MiB。两版各两轮均未超过每帧 16.67 毫秒。这组只测重新启动后单独显示窗边朋友，保留工友、切换过工友、飞行礼物或真实屏幕刷新可能有额外开销。

### 复现 2.2 演示

在 `Mac` 目录分别运行下面的邮局和工坊脚本。将两项打印的过程目录绝对路径分别赋给 `post` 和 `studio` 后再合成。保留 60 帧原速，最后校验每一帧的模拟小屏。

```sh
source Art/.venv/bin/activate
bash Tests/post.sh
bash Tests/studio.sh /path/to/studio-samples
python -B Tests/windowPreview.py "$post" "$studio" "$studio/window.mp4"
```

## 复现 2.1 演示

在 `Mac` 下运行下列命令。前三项分别打印各自的过程目录。最后一项的三个目录参数依次对应换班、邮局和工坊。目录内保留的原速前景以每秒 60 帧回放。两份 ZIP 只用于读取实际字节数，最后一项输出也放在本轮过程目录内。

```sh
source Art/.venv/bin/activate
bash Tests/crew.sh --outfits
bash Tests/post.sh
bash Tests/studio.sh /path/to/studio-samples
python -B Tests/lightPreview.py "$crew" "$post" "$studio" \
  ../dist/desktop-trio-2.0-macOS-arm64.zip \
  ../dist/desktop-trio-2.1-macOS-arm64.zip "$studio/light.mp4"
```

把 `crew`、`post`、`studio` 设成对应的绝对目录。工坊样例使用 2.0 的两份作品。模拟小屏来自同版固件显存。实物连线、真实窗口和能耗仍需单独验证。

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
