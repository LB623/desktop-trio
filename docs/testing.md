# 离屏测试指南

先按[构建说明](../README.md#从源码构建)生成 Mac 应用，保留原始图集和 Python 环境。下方命令都从仓库根目录执行。影片测试另需 FFmpeg 和存放原片的空间。

```sh
source Mac/Art/.venv/bin/activate
```

Mac 测试结果写入 `Mac/Review/过程/`，小屏测试结果写入 `ESP32/Review/过程/`。这些脚本用模拟输入或虚拟串口。桌面窗口、实际帧率、能耗和硬件表现需要另行实测。

## 工友和桌面联动

[Mac/Player](../Mac/Player) 用 AppKit 管理窗口，用 SpriteKit 组织角色与道具。先看 [Stage.swift](../Mac/Player/Stage.swift) 的单人动作，再看 [Visits.swift](../Mac/Player/Visits.swift) 怎样让两位工友接力。

| 想检查什么 | 在仓库根目录运行 |
| --- | --- |
| 原图集与打包素材逐像素比对 | `bash Mac/Tests/banks.sh` |
| 模拟输入与角色反馈 | `bash Mac/Tests/signals.sh`、`bash Mac/Tests/deskcheck.sh` |
| 名单、换装、暂停和离场 | `bash Mac/Tests/crew.sh --check` |
| 萤火接力和中途打断 | `bash Mac/Tests/lantern.sh --check` |
| 安全帽轮廓、星光和落地时机 | `bash Mac/Tests/sparks.sh --check` |
| 四位工友暂停、换装、定位和唤醒时的画面与小屏 | `bash Mac/Tests/still-check.sh` |

去掉 `--check` 可生成对应影片。`crew.sh` 改用 `--outfits` 生成《换班时间》。运行 `bash Mac/Tests/tour.sh` 可重播十段互动及相关半速测试，生成 60 秒演示。

## 窗边朋友和角色工坊

[Friends.swift](../Mac/Player/Friends.swift) 管动作与中断，[FriendWindows.swift](../Mac/Player/FriendWindows.swift) 管窗口、菜单和位置。[Keepsakes.swift](../Mac/Player/Keepsakes.swift) 负责配对，礼物的出手和接触位置由 [keepsakes.py](../Mac/Art/keepsakes.py) 生成。

- `bash Mac/Tests/friends.sh --check` 核对名单、点击、拖拽与小屏。去掉 `--check` 生成 66 秒双画面对照片。保留脚本打印的输出目录，后面可用它复现小屏片段。
- `bash Mac/Tests/gifts.sh` 用内存记录和模拟日期复现送礼、中断与隔天重逢。
- `bash Mac/Tests/post.sh` 重放 25 秒寄信、回信、拎起和四位伙伴独立活动。要验证旧固件兼容与轮显，另备 v1.50 的 ESP32 源码，运行 `bash Mac/Tests/post-check.sh /path/to/1.50/ESP32`。
- 解压[工坊样例](https://github.com/LB623/desktop-trio/releases/download/v2.0/desktop-trio-studio.zip)，把含有 `sprig.trio` 和 `tuque.trio` 的目录传给 `bash Mac/Tests/studio.sh /path/to/samples`。测试生成 1,200 帧图像和模拟小屏数据，另需约 3.3 GiB 空间，不修改个人存档。

## 小屏和掌心萤火

[Mac/Pocket](../Mac/Pocket) 把动作转换为小屏状态，[ESP32](../ESP32) 按状态绘制点阵。以下测试不连接实体板。

- `bash ESP32/Tests/check.sh` 检查模拟总线和虚拟串口。`bash ESP32/Tests/soak.sh 60` 连跑一分钟，核对 Mac 连接、固件主循环和模拟显存。省略时长会跑 61 分钟。
- `bash Mac/Tests/pocket.sh` 对照桌面和小屏。用 `bash ESP32/Tests/friend-film.sh /path/to/friends-output` 读取上节完整的 `friends.sh` 输出目录，复现放大的小屏片段。
- `bash ESP32/Tests/probe-film.sh` 从开机演到断连清屏。加 `--standalone` 可重现《小满的彩蛋》、Mac 中途接入和断连清屏。
- `bash Mac/Tests/palm.sh` 核对手、萤火虫、小屏和模拟灯的时序。`bash Mac/Tests/palm-film.sh` 生成[掌心萤火](../Mac/Tests/PalmFilm.swift)的主片和中断原片。

## 性能和画面

[Mac/Art](../Mac/Art) 生成角色与道具，[Mac/Ink](../Mac/Ink) 重放发行包里的绘制指令。窗边朋友在 2× 下由 [FriendCanvas.swift](../Mac/Player/FriendCanvas.swift) 合成角色、阴影与镜像，[FriendPlane.swift](../Mac/Player/FriendPlane.swift) 提交透明图层。[不同显示倍率的复验方法](../Mac/RELEASE.md#窗边角色的内存与画面)

- `bash Mac/Tests/launch.sh` 测量加载到首帧的时间，再演练 30 秒换装和拖拽。传入另一份兼容的 `Player` 源码目录可交替比较两个版本，每版六次。默认共用当前素材，旧版需要自己的图集时，用第二个参数指定旧版 `.app` 路径。
- `bash Mac/Tests/presence.sh` 记录不同人数时的首帧、活动一分钟和离场重返开销。`bash Mac/Tests/cache-tour.sh` 连跑两轮多人表演，记录画面、点击和小屏摘要。
- 复现 2.7 的《河畔茶楼》需要[发行构建](../Mac/RELEASE.md#制作完整包)。用 `bash Mac/Tests/work-film.sh --teahouse` 对照两条绘制路径和模拟小屏。计时请单独运行 `bash Mac/Tests/work-meter.sh`，详见[测量条件与结果](../Mac/RELEASE.md#围桌少重画)。
