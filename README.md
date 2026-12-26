# 底下那仨

大力、阿溜和老焦住在你的 Mac 桌面底下。你敲键盘，他们掏出小键盘跟打。你忙着工作，老焦可能会扔一架纸飞机。落在大力头上，他会扔回去。至于能不能飞回老焦手里，还得看阿溜。

[下载 Mac 版](https://github.com/LB623/desktop-trio/releases/latest) · [看 25 秒演示](docs/preview.mp4) · [从源码构建](#从源码构建) · [授权范围](#授权范围)

[![三位像素工友在屋顶跟着你敲键盘](docs/cover.png)](docs/preview.mp4)

## 第一次见面

适用于 Apple Silicon 和 macOS 13 及以上。下载发行页里以 `macOS-arm64.zip` 结尾的安装包，解压后打开「底下那仨」。应用只做了本地签名，未经 Apple 公证，系统可能阻止直接打开。也可以在自己的 Mac 上从源码构建。

菜单栏里找「那仨」。桌面版背景透明，屋顶和字幕只出现在演示里。

- **连续打字十几秒**，看谁先接班。刚掏出键盘时点他一下，小心红键飞出来。
- **把一个人拖远**，另外两人可以接着玩。按住 ⌥ 点角色试试隔空串门，双击看他的拿手戏。
- **试试「点播小剧场」**。可以让他们偷看视频、喝咖啡，或是忙着给发热的电脑扇风。点播无需等电池耗尽或机器发热。
- **点播「今天谁带娃」**。蛋在安全帽上弹跳时，点一下大力、阿溜或老焦。星光会跟着你最后点的那个人。三顶帽子都有自己的结局，不选就轮流来。
- **想安静一会儿**，选「全员午睡」或「收工」。桌面联动的各项开关也可以单独调整。

## 他们能感知什么

跟打只使用系统输入的累计次数，不读取按键内容。视频反应根据部分前台播放器或浏览器是否正在输出声音来推测，不采集音频、画面或网址。此功能需要 macOS 14.2 及以上，听音乐也可能触发，静音视频可能错过。

电量取自内置电池，发热使用系统热状态等级。选择来货文件夹后，应用检查该目录下的文件名和文件属性来判断有无新件，不打开文件内容。设置保存在本机。

## 从源码构建

需要 Apple Silicon Mac、Python 3.11 和带有 macOS 14.2 或更新 SDK 的 Xcode 或 Command Line Tools。第一次构建建议预留 6 GB 空间。Git 只存源文件和演示，角色动画在本机生成，无需下载旧发行包。

```sh
git clone https://github.com/LB623/desktop-trio.git
cd desktop-trio
bash Mac/fetch-resources.sh
bash Mac/Player/build.sh
```

第一条脚本在 `Mac/Art/.venv` 内安装绘制依赖，生成中间图集和压缩后的运行素材。第二条生成 `Mac/底下那仨.app`，不会启动应用。修改 Swift 后只需重跑最后一条命令。维护者可用 `python3.11 Mac/package.py` 把已签名应用打包到 `dist/`，脚本保留已有的同名包。

## 看代码和验证

- [Mac/Player](Mac/Player) 包含 AppKit 窗口、SpriteKit 场景、角色状态和桌面信号。可从 [Stage.swift](Mac/Player/Stage.swift) 的单人动作和 [Visits.swift](Mac/Player/Visits.swift) 的多人串门读起。
- [Mac/Art](Mac/Art) 提供基础角色、道具和互动动作的绘制脚本。试着单独重绘大力喝咖啡的两种结局。
- [Mac/Tests](Mac/Tests) 包含离屏测试。构建完成后，运行 `bash Mac/Tests/banks.sh` 逐像素核对原图集与应用内的图集。`bash Mac/Tests/signals.sh` 和 `bash Mac/Tests/deskcheck.sh` 分别检查模拟输入和角色反馈。测试结果在 `Mac/Review/过程/`。影片测试需 FFmpeg，可先执行 `source Mac/Art/.venv/bin/activate` 使用绘图环境中的 Python 依赖。

本版只做过离屏验证。真实桌面的点击穿透、全屏和双屏表现、耗电及实际帧率仍待实机验证。

## 授权范围

程序代码采用 [MIT 许可证](LICENSE)。角色、美术和动画素材保留所有权利。绘制脚本的代码与其中表达的美术内容授权不同，详见[素材使用说明](ARTWORK.md)。
