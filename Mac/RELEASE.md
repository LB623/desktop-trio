# 发布与增量更新

主仓库保留程序、绘制脚本、测试和少量演示。安装包、完整图集和离屏验收原片留在 Git 之外。发布用 [GitHub Releases](https://github.com/LB623/desktop-trio/releases)。以下命令在仓库根目录执行。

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

从纯源码开始时，按[构建说明](../README.md#从源码构建)准备依赖和图集。已有最新原图集时只需执行下面几步。

```sh
Mac/Art/.venv/bin/python Mac/Art/compact.py --release
Mac/Art/.venv/bin/python Mac/Art/icon.py Mac/Resources/AppIcon.icns
bash Mac/Player/build.sh
bash Mac/Tests/banks.sh
python3.11 Mac/package.py
```

发布模式共享配套造型的压缩页。逐像素检查通过后，打包工具会核验本地签名和 arm64 架构，保留应用中文名和程序执行权限，在 `dist/` 生成以版本命名的 ZIP 并打印 SHA-256。这个签名是本地签名，未经过 Apple 公证。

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
