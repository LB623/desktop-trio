# 底下那仨

住在 Mac 桌面边上的像素小伙伴。你敲键盘，大力、阿溜和老焦掏出小键盘跟打。小满捧着一只萤火虫来串门。窗边还有垂耳兔奶糖和小海豹泡泡。卷角云羊绵绵和邮差蓝鹊啾啾，刚在这里开了间云朵邮局。

[下载 Mac 版](https://github.com/LB623/desktop-trio/releases/latest) · [看 44 秒河畔茶楼](https://github.com/LB623/desktop-trio/releases/download/v2.7/desktop-trio-tea.mp4) · [往期演示](#往期演示) · [接一块小屏](#接一块小屏) · [从源码构建](#从源码构建) · [授权范围](#授权范围)

[![大力、阿溜、老焦和小满与垂耳兔奶糖、小海豹泡泡站在窗台上](docs/cover.png)](https://github.com/LB623/desktop-trio/releases/download/v1.30/desktop-trio-preview.mp4)

## 第一次见面

适用于 Apple Silicon 和 macOS 13 及以上。在发行页选择 `desktop-trio-版本号-macOS-arm64.zip`，解压后打开「底下那仨」。应用只做了本地签名，未经 Apple 公证，系统可能阻止直接打开。也可以在自己的 Mac 上从源码构建。

2.7 完整 ZIP 为 **82.03 MiB**，解压后的文件合计 104.84 MiB。2.0 的两个数字分别是 789.4 和 917.3 MiB。内置角色、日夜装、拖拽过渡和离线工坊都在。首次使用无需联网补下载素材。已有的个人作品继续用原来的存档。

2.7 围桌打牌时，重用已经画过的动作。同一段 60 秒表演，进程 CPU 用时从 31.96 秒降至 7.96 秒。2× 离屏运行 60 秒，围桌三人物理占用 59.92 MiB，八人 78.52 MiB。八人整轮物理峰值均值 93.70 MiB，第 60 秒 RSS 为 141.70 MiB。带对照画面的压力测试占用更高。实机窗口与能耗待验。详见[场景与测量方法](Mac/RELEASE.md#围桌少重画)。

只想留几位窗边朋友，可以先邀请伙伴，在「窗边朋友」选「只看小动物」，再退出重开。从 2.2 开始，窗边朋友在 2× 显示器上直接提交原尺寸图像。恢复这种名单时，等你叫回工友才创建工友的独立场景和窗口。其他倍率沿用 SpriteKit。2.1 到 2.2，四位窗边朋友活动一分钟，同机离屏进程物理占用均值从 210.0 降至 81.4 MiB。实机窗口、系统合成、工友同场和送礼飞行时的占用不同，详见[测试范围](Mac/RELEASE.md#窗边角色的内存与画面)。

菜单栏里找「那仨」。桌面版背景透明，窗台、屋顶、手势和字幕只出现在演示里。

### 把自己画的角色带到桌面

[下载离线工坊和两个样例](https://github.com/LB623/desktop-trio/releases/download/v2.0/desktop-trio-studio.zip) · [工坊说明](Mac/Studio/README.md)

在「窗边朋友」选「打开角色工坊…」，或用浏览器打开解压后的 `Studio.html`。拖入自己的透明 PNG，标出眼睛、左右手和脚底，看看它怎样伸手摘星。还能画一张 16×20 的小头像，看看在 128×32 小屏上的样子。

点「导出伙伴」，回到「窗边朋友」选「试用 .trio 作品…」。选「取消试用，恢复原阵容」回到之前的名单。想一直留下它，就选「保留…，替换自定义伙伴」。只有一个自定义位置，换之前可先「导出我的作品…」备份，内置伙伴不受影响。自定义伙伴能和其他伙伴一起玩，使用工坊生成的九个动作和动态拎起过渡，暂不参加专属回礼剧情。

作品包含编辑用图、动作图集、锚点和小屏点阵。编辑和存档都在本机完成。分享前请确认你拥有相关素材的分发权。示例供本机编辑试用。

### 只想先试一只

[下载奶糖单角色版](https://github.com/LB623/desktop-trio/releases/download/v2.6/desktop-trio-2.6-bunny-macOS-arm64.zip) · [看 19 秒演示](https://github.com/LB623/desktop-trio/releases/download/v2.1/desktop-trio-bunny.mp4)

2.6 奶糖体验版 ZIP 为 6.98 MiB。解压后打开「底下那仨·奶糖」，在菜单栏找「奶糖」。轻点打招呼，双击看草莓从一边耳朵跳到另一边。半空中把她拎走，刚落地再拎一次。菜单里可以打盹、暂停、放慢、开启鼠标穿透或收工。单角色版可离线玩，单独保存位置和设置，不包含工友、桌面联动和小屏连接。

### 窗边朋友

- **先叫奶糖来。** 在「窗边朋友 → 奶糖 · 垂耳兔」里选「叫奶糖来」。轻点打招呼，双击玩「草莓跳跳糖」。草莓弹到一半也能把奶糖拎起来。
- **再叫泡泡来。** 双击小海豹，看它用鼻尖顶出一颗星。它俩能各自打盹、暂停、放慢到半速。打开「鼠标穿透」后，仍能从菜单里点播动作，或选「找个空位」挪开它。
- **想单独留一只**，选「只看奶糖」或「只看泡泡」。选「只看奶糖和泡泡」能让它们两个一起出现。选「叫工友回来」恢复工友，选「送小动物回家」让它们休息。名单和位置会留到下次打开。

### 云朵邮局

在「窗边朋友」选「只看云朵邮局」，绵绵和啾啾就会一起出现。绵绵打个喷嚏，云信落到啾啾头上。隔天再见面，啾啾把回信折成纸飞机。两只都空闲时，选「预演隔天回礼」可以立刻看回信。

也可以先选「只看啾啾」，再叫泡泡来。把它们调成相同速度，选「让两只坐到一起」，看泡泡送来一颗星。已经送过的礼物不会重复记账。「都来玩」会请所有已安装的窗边朋友一起出现。

### 隔天回礼

在「窗边朋友」里选「只看奶糖和泡泡」。奶糖在左，泡泡在右。保持相同速度，等几秒，泡泡会送出星星。奶糖接稳后，隔天让它们再见面，泡泡会收到奶糖送出的草莓。可以先让一只回家再叫回来，或第二天重新打开应用。一直待在一起跨过午夜不会打断它们。

等不及第二天，可以选「预演隔天回礼」。预演不修改记忆。试试在草莓飞到半路时拎走泡泡，真正的回礼会留到下一次两只都有空。每对伙伴只完成一次见面礼和一次回礼。记忆只在本机保存双方角色标识、日期和回礼状态。关闭「自动送见面礼和回礼」可停用自动互动，打开应用前启用系统的「减弱动态效果」，也只保留手动预演。

小屏沿用原协议。空闲时用一颗星光表示正在飞行的礼物，牌桌、箱子和工友道具优先。桌面与小屏分别保留两只的动作。

### 工友小剧场

- **连续打字十几秒**，看谁先接班。刚掏出键盘时点他一下，小心红键飞出来。
- **打开「工友名单 → 小满 → 叫小满上场」**，双击她，再趁她刚捧起萤火虫时点一下。她有花扣工装和星灯夜班两套衣服。三人围桌时她可以在旁边独自玩，选「各自活动」后她也会参与跟打、喝咖啡等桌面联动。
- **选「只看小满」**，下次打开还会记住她。也可以从名单里逐个叫人、让人休息，或选「全员上场」。再选「围桌打牌」即可叫回原来三人。散开时至少留一位，想暂时全部隐藏可选「收工」。
- **选「工友名单 → 当班工友换上夜班装」**，大力戴薄荷帽，阿溜亮出月牙，老焦别上火苗，小满点亮星灯。已经休息的人保留原来的衣服。桌边三人可以在「小剧场设置」里单独换装。独自活动的工友，包括在旁边玩的小满，都在「工友名单 → 人名 → 动作与设置」里换装。每个人都会记住自己的选择。
- **找不到人时**，从名单点「找一下」，工友头顶会短暂亮起一枚标记。暂停和午睡都不会被打断。要调整速度，也可以在各自的换装菜单里设置。
- **把一个人拖远**，另外两人可以接着玩。按住 ⌥ 点角色试试隔空串门，双击看他的拿手戏。
- **选「各自活动」，等工友站好，轻点安全帽**。帽檐弹起时会冒出星光，穿日班装的四位工友各有一种颜色。把工友拎起来再放手，两只鞋先后着地，脚下会扬起一点尘土。「桌面联动」里可以开关「轻点帽子和落地特效」。还没手动选过时，启动会跟随系统设置，开启「减弱动态效果」就会关闭这两种特效。
- **点播「隔空串门 → 萤火接力」**。叫小满和大力上场，给他们留点距离，也可以按住 ⌥ 点小满。萤火虫停在大力帽檐上，等他捧稳，猜猜它会飞向谁？再试一次，放飞之后把小满拖开。
- **试试「点播小剧场」**。可以让他们偷看视频、喝咖啡，或是忙着给发热的电脑扇风。点播无需等电池耗尽或机器发热。
- **点播「今天谁带娃」**。蛋在安全帽上弹跳时，点一下大力、阿溜或老焦。星光会跟着你最后点的那个人。三顶帽子都有自己的结局，不选就轮流来。
- **想安静一会儿**，选「全员午睡」或「收工」。桌面联动的各项开关也可以单独调整。

## 掌心萤火

[看小满放飞萤火虫](https://github.com/LB623/desktop-trio/releases/download/v1.50/desktop-trio-palm.mp4)。不用接硬件，在仓库根目录执行 `python3.11 ESP32/tools/palm.py`。按 `B` 放飞，灯亮后按 `D` 遮光，等小满转身寻找，再按 `F` 松开。用 `C` 试断连和恢复，`Q` 退出。需要 Xcode 命令行工具。

终端演示使用简化的动作输入。[离屏影片](Mac/Tests/PalmFilm.swift)使用实际 Mac 场景、模拟按键和固件主循环。桌面版只有在设备声明灯光能力后，才会让「各自活动」中轮到点播的放飞者把光送到小灯。旧设备继续原来的点播。默认固件未给灯和光敏元件分配引脚，实物仍待验证。

## 接一块小屏

小屏每页最多显示六位。人数超出时，工友留在原位，窗边朋友每八秒轮换。交换礼物时，当事双方会相邻、相向，送完后恢复轮换。全组窗边朋友都暂停时停止翻页。2.0 固件在握手后能画出自定义头像，旧固件用奶糖代替。1.60 固件能认出绵绵和啾啾，1.50 固件沿用兔子和海豹的轮廓。

**手边没板也能试。** 在仓库根目录运行 `python3.11 ESP32/tools/virtual.py`，先看自动演示，再按 `C` 停发，按 `3` 换成泡泡，等两秒后按 `C` 重连。按 `Q` 退出。需要 Xcode 命令行工具。[虚拟小屏操作说明](ESP32/固件说明.md#先玩虚拟小屏)

**只留一个小满，她也会一直在。** 菜单显示「小屏同步中」时，应用每 40 毫秒把当前名单和动作发给 ESP32。小满换装、睡着、暂停、醒来，128×32 单色屏上的她也跟着变。她可以独自待着，也能和另外三位工友、奶糖和泡泡一起出现。小屏用专门绘制的点阵表现同一动作，保留各自的节奏。[看放大的模拟屏](https://github.com/LB623/desktop-trio/releases/download/v1.30/desktop-trio-lcd.mp4)

「收工」会清屏。通信中断时，仍在供电的屏幕会短暂保留画面，连续 1.4 秒没收到新状态才清空。重新连上就跟随当前动作。本次运行中应用会重试同一个端口，若端口名变了，请从菜单重选。

目前针对原版 ESP32 和 KEYES ST7567A 模块做了离线联调，实物待验。第一次在 Mac 上运行 `python3.11 ESP32/tools/probe.py --find`，再只接主板。它会列出插入后新增的 USB 串口候选，不打开串口，也无法判断板型。

按[首次接板说明](ESP32/固件说明.md#第一次接)核对芯片和容量。断电并确认[屏幕型号和电平](ESP32/固件说明.md#接线前核对电平)后再接屏。从 1.28 起需要图形版本 2 的[固件源码包](https://github.com/LB623/desktop-trio/releases/download/v2.0/desktop-trio-esp32-keyes-source.zip)。刷好固件，在应用菜单「口袋工地 · ESP32」里手动选择端口。串口传输角色、道具、按键和同步数据，具体范围见[串口协议](ESP32/PROTOCOL.md)。

如果接了外部按键，刷好固件后重新上电，看到 `USB` 就按住 1.2 秒。还没连接 Mac 应用时，小屏会自己演一遍「小满的彩蛋」。接入时，Mac 的当前画面会接手。各人的夜班装在小屏上以帽灯标记。

日常同步只需保持应用运行。若要[单独试小屏](ESP32/固件说明.md#在-mac-上单独试小屏)，先断开应用里选中的端口。在 Mac 上运行 `python3.11 ESP32/tools/probe.py` 只列出候选端口。选择 `--listen` 听主板回应，或用 `--demo` 点播六秒四人短片，两种方式都不会刷写固件。

## 他们能感知什么

跟打只使用系统输入的累计次数，不读取按键内容。视频反应根据部分前台播放器或浏览器是否正在输出声音来推测，不采集音频、画面或网址。此功能需要 macOS 14.2 及以上，听音乐也可能触发，静音视频可能错过。

电量取自内置电池，发热使用系统热状态等级。选择来货文件夹后，应用检查该目录下的文件名和文件属性来判断有无新件，不打开文件内容。设置保存在本机。

## 从源码构建

需要 Apple Silicon Mac、Python 3.11 和带有 macOS 14.2 或更新 SDK 的 Xcode 或 Command Line Tools。构建应用建议预留 14 GiB 空间，离屏影片另计。下方命令只取最新版本，省去历史演示视频。角色动画在本机生成，无需下载旧发行包。要看完整提交历史，可去掉 `--depth 1`。

```sh
git clone --depth 1 https://github.com/LB623/desktop-trio.git
cd desktop-trio
bash Mac/fetch-resources.sh
bash Mac/Player/build.sh
```

第一条脚本在 `Mac/Art/.venv` 内安装绘制依赖，生成中间图集和压缩后的运行素材。第二条生成 `Mac/底下那仨.app`，不会启动应用。修改 Swift 后只需重跑最后一条命令。日常构建优先节省绘制和压缩时间。想生成 2.7 的小体积版本，从干净目录用 `bash Mac/fetch-resources.sh --release` 代替第一条构建命令。首次另取固定版本的 Skia 开发文件和静态库，详见[发布与增量更新](Mac/RELEASE.md)。

在已经生成素材的仓库里，也可以[独立构建一只窗边朋友](Mac/RELEASE.md#单角色体验版)。

发行页如有适用于你手中**原始完整 ZIP** 的 `.dtpatch`，可[离线还原新版 ZIP](Mac/RELEASE.md#用补丁升级)。第一次安装、只留了解压后的应用，或找不到对应版本的补丁时，直接下载完整包。

## 看代码和验证

- [Mac/Player](Mac/Player) 包含 AppKit 窗口、SpriteKit 场景、角色状态和桌面信号。可从 [Stage.swift](Mac/Player/Stage.swift) 的单人动作和 [Visits.swift](Mac/Player/Visits.swift) 的多人串门读起。
- [Mac/Ink](Mac/Ink) 重放内置绘制指令。运行 `bash Mac/Tests/presence.sh` 记录不同人数下的首帧、活动一分钟和离场重返开销。`bash Mac/Tests/still-check.sh` 比对四位独立工友暂停、换装、找人和唤醒的画面与模拟小屏。`bash Mac/Tests/cache-tour.sh` 连跑两轮多人表演，记录每帧画面、点击与小屏摘要。
- [Mac/Art](Mac/Art) 提供基础角色、道具和互动动作的绘制脚本。试着单独重绘大力喝咖啡的两种结局。
- 在仓库里构建 Mac 版，解压工坊 ZIP 后执行 `bash Mac/Tests/studio.sh /path/to/样例目录`。目录中要有 `sprig.trio`、`tuque.trio`。测试会在 `Mac/Review/过程/` 生成 1,200 帧 Mac 图像和模拟小屏数据，另需约 3.3 GiB 空间。不会更改个人存档。
- `bash Mac/Tests/post.sh` 离屏重放 25 秒寄信、回信、拎起和四位伙伴独立活动。另备 1.50 仓库中的 ESP32 源码目录，运行 `bash Mac/Tests/post-check.sh /path/to/1.50/ESP32` 验证旧固件兼容与轮显。
- 构建 Mac 版后运行 `bash Mac/Tests/palm.sh`，核对手、萤火虫、小屏和模拟灯的时序。运行 `bash Mac/Tests/palm-film.sh` 生成主片和中断原片，需要绘图环境与 FFmpeg。
- [Keepsakes.swift](Mac/Player/Keepsakes.swift) 按角色标识配对，出手和接触点从 [keepsakes.py](Mac/Art/keepsakes.py) 生成。运行 `bash Mac/Tests/gifts.sh` 离屏复现送礼、中断与模拟次日重逢。测试只使用内存中的记录和模拟日期。
- [FriendCanvas.swift](Mac/Player/FriendCanvas.swift) 合成 2× 角色、阴影和镜像。[FriendPlane.swift](Mac/Player/FriendPlane.swift) 提交透明图层。用[离屏复验](Mac/RELEASE.md#窗边角色的内存与画面)比较原画面、切换倍率、动作中断、触控和模拟小屏。
- [Friends.swift](Mac/Player/Friends.swift) 管理小动物动作和中断。[FriendWindows.swift](Mac/Player/FriendWindows.swift) 管理窗口、菜单和位置。构建好应用后，运行 `bash Mac/Tests/friends.sh --check` 核对名单、点击、拖拽和小屏。激活绘图环境、安装 FFmpeg 后，去掉 `--check` 可生成 66 秒双画面对照片。
- 在完整仓库内运行 `bash ESP32/Tests/soak.sh 60`，用私有虚拟串口跑一分钟，核对 Mac 连接、固件主循环和模拟显存。省略时长会跑 61 分钟。将上一条完整对照片测试打印的输出目录作为参数传给 `bash ESP32/Tests/friend-film.sh`，可复现放大的小屏片段。测试不打开实体串口。
- [Mac/Pocket](Mac/Pocket) 和 [ESP32](ESP32) 分别负责动作投影和小屏绘制。在 Mac 上运行 `bash ESP32/Tests/check.sh` 可用模拟总线和虚拟串口测试。构建好 Mac 版后，激活绘图环境并安装 FFmpeg，运行 `bash Mac/Tests/pocket.sh` 可离屏对照两边的画面。这些测试不连接实体板。
- [Mac/Tests](Mac/Tests) 包含离屏测试。构建完成后，运行 `bash Mac/Tests/banks.sh` 逐像素核对原图集与应用内的图集。`bash Mac/Tests/signals.sh` 和 `bash Mac/Tests/deskcheck.sh` 分别检查模拟输入和角色反馈。`bash Mac/Tests/crew.sh --check` 检查名单、换装、暂停和离场。去掉 `--check` 可生成找人的演示，改用 `--outfits` 可生成四位工友的《换班时间》。测试结果在 `Mac/Review/过程/`。影片测试需 FFmpeg，可先执行 `source Mac/Art/.venv/bin/activate` 使用绘图环境中的 Python 依赖。
- `bash Mac/Tests/lantern.sh` 同时检查双人接力和虚拟小屏。加 `--check` 可只测状态和中断，跳过影片。
- `bash Mac/Tests/sparks.sh` 对照开启和关闭特效时的画面、点击区域与小屏数据，生成《帽檐星光》。加 `--check` 可只测帽子轮廓、触发时机和中断。
- `bash Mac/Tests/tour.sh` 从当前应用的离屏画面和模拟小屏生成 60 秒演示。它会重播十段互动和相关的半速测试，请另留空间存放原片。
- `bash ESP32/Tests/probe-film.sh` 用虚拟串口连接联调工具和固件入口，生成从开机到自动清屏的演示。加上 `--standalone` 可用模拟按键重现《小满的彩蛋》、Mac 中途接入和断连清屏。结果在 `ESP32/Review/过程/`。
- `bash Mac/Tests/launch.sh` 测量从加载角色到离屏首帧的时间，再演练 30 秒换衣和拖拽。传入另一份兼容的 `Player` 源码目录可交替比较两个版本，每版 6 次，逐帧核对图像和触点。两版共用当前素材，如旧版需要原来的图集，用第二个参数指定旧版 `.app` 的路径。该测试不会打开应用窗口。

本版只做过离屏验证。真实桌面的点击穿透、全屏和双屏表现、耗电及实际帧率仍待实机验证。

## 往期演示

[看 34 秒星星玩具铺](https://github.com/LB623/desktop-trio/releases/download/v2.6/desktop-trio-toys.mp4)

[看 35 秒雪山缆车站](https://github.com/LB623/desktop-trio/releases/download/v2.5/desktop-trio-station.mp4) · [看 34 秒夜市开张了](https://github.com/LB623/desktop-trio/releases/download/v2.4/desktop-trio-fair.mp4) · [看 36 秒屋顶值班记](https://github.com/LB623/desktop-trio/releases/download/v2.3/desktop-trio-shift.mp4)

[看 32 秒窗边小事](https://github.com/LB623/desktop-trio/releases/download/v2.2/desktop-trio-window.mp4) · [看 30 秒动作对照](https://github.com/LB623/desktop-trio/releases/download/v2.1/desktop-trio-light.mp4) · [看 36 秒换图演示](https://github.com/LB623/desktop-trio/releases/download/v2.0/desktop-trio-personal.mp4)

[看云朵邮局](https://github.com/LB623/desktop-trio/releases/download/v1.60/desktop-trio-post.mp4) · [看隔天回礼](https://github.com/LB623/desktop-trio/releases/download/v1.40/desktop-trio-gifts.mp4) · [看窗边朋友和小屏同步](https://github.com/LB623/desktop-trio/releases/download/v1.30/desktop-trio-preview.mp4)

[看 1.30 工友小剧场](https://github.com/LB623/desktop-trio/releases/download/v1.30/desktop-trio-workers.mp4)

## 授权范围

本项目的程序代码采用 [MIT 许可证](LICENSE)。正式包的 Skia 组件另附上游 `LICENSE_SKIA`。角色、美术和动画素材保留所有权利。绘制脚本的代码与其中表达的美术内容授权不同，详见[素材使用说明](ARTWORK.md)。
