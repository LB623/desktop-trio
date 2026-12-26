"""离线核验固件，或对明确指定的 ESP32 检查容量、备份和刷写。"""
import argparse
from datetime import datetime, timezone
import io
import os
from pathlib import Path
import sys

from firmware import CAPACITY, LAYOUT, PACKAGES, ROOT, checksum, load_local


def backup(stub):
    directory = ROOT / ".backups"
    directory.mkdir(mode=0o700, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = directory / f"esp32-{stamp}.bin"
    print("正在备份完整的 4 MiB Flash，请保持连接", flush=True)
    progress = 0

    def received(done, total):
        # esptool can report the final block twice, before checking its digest.
        nonlocal progress
        if total == CAPACITY and progress < 90 and done*100 >= (progress+10)*total:
            progress = min(90, done*10//total*10)
            print(f"备份读取 {progress}% · {done//1024} / {total//1024} KiB", flush=True)

    data = stub.read_flash(0, CAPACITY, progress_fn=received)
    if len(data) != CAPACITY:
        raise ValueError("备份读取不完整，未写入")
    with path.open("xb") as out:
        os.fchmod(out.fileno(), 0o600)
        out.write(data)
        out.flush()
        os.fsync(out.fileno())
    if path.read_bytes() != data:
        raise ValueError("备份文件回读不一致，未写入")
    digest = checksum(path.name, data)
    sums = path.with_suffix(".bin.sha256")
    with sums.open("x") as out:
        os.fchmod(out.fileno(), 0o600)
        out.write(digest)
        out.flush()
        os.fsync(out.fileno())
    if sums.read_text() != digest:
        raise ValueError("备份校验文件回读不一致，未写入")
    print("备份校验 100% · 4096 KiB，已校验原固件备份", path, flush=True)


def connect(tool, port, *, inspect, images):
    # Keep one connection from chip identification through backup and readback.
    with tool.detect_chip(port=port) as chip:
        if chip.CHIP_NAME != "ESP32":
            raise ValueError(f"检测到 {chip.CHIP_NAME}，只支持原版 ESP32")
        if chip.secure_download_mode or chip.get_secure_boot_enabled() or chip.get_flash_encryption_enabled():
            raise ValueError("设备启用了安全下载、安全启动或 Flash 加密，停止刷写")
        stub = chip if chip.IS_STUB else chip.run_stub()
        stub.change_baud(460800)
        size = tool.detect_flash_size(stub)
        if size != "4MB":
            raise ValueError(f"检测到 ESP32，Flash 容量为 {size or '未知'}，无法确认 4 MiB Flash，已停止")
        print("检测到原版 ESP32 · 4 MiB Flash", flush=True)
        if inspect:
            stub.hard_reset()
            print("检查完成，已请求重启，未读取备份或写入 Flash")
            return
        stub.flash_set_parameters(CAPACITY)
        backup(stub)
        if images is None:
            stub.hard_reset()
            print("备份完成，已请求重启，未写入 Flash")
            return

        # A replacement board may inherit the same USB path. Never reopen
        # the port mid-write and continue against an unverified target.
        stub.WRITE_FLASH_ATTEMPTS = 1
        # esptool 4.9 accepts file-like objects. Use precisely the bytes checked
        # before opening the port. Write only the four allocated ranges.
        files = []
        for name, offset in LAYOUT.items():
            data = io.BytesIO(images[name])
            data.name = name
            files.append((offset, data))
        try:
            tool.write_flash(stub, argparse.Namespace(
                addr_filename=files, flash_mode="keep", flash_freq="keep", flash_size="keep",
                force=False, erase_all=False, encrypt=False, encrypt_files=None,
                compress=True, no_compress=False, no_stub=False))
            for name, offset in LAYOUT.items():
                if stub.read_flash(offset, len(images[name])) != images[name]:
                    raise ValueError(f"{name} 回读不一致")
        except Exception:
            print("写入或回读中断，已停止。保留原备份，重新确认目标板后再操作。", file=sys.stderr)
            raise
        stub.hard_reset()
        print("四段固件回读一致，已重启")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--port", type=Path, help="明确指定本地 /dev/ 串口")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify", action="store_true", help="仅离线核验本地成品，不打开串口")
    mode.add_argument("--inspect", action="store_true", help="重启目标板，仅核对芯片与容量，不备份或写入 Flash")
    mode.add_argument("--backup-only", action="store_true", help="重启目标板，只在本地保存和核对原固件备份")
    mode.add_argument("--confirm", choices=["ESP32"], help="确认备份后覆盖板上原固件")
    args = parser.parse_args()
    if args.verify:
        if args.port:
            parser.error("--verify 不能指定串口")
        load_local()
        print("离线校验通过，未连接设备")
        return
    if not args.port:
        parser.error("需要用 --port 明确指定一块目标板")
    port = args.port.resolve()
    if not port.is_relative_to("/dev") or not port.is_char_device():
        parser.error("请指定实际存在的本地串口")
    images = load_local() if args.confirm else None
    tool = PACKAGES / "tool-esptoolpy"
    sys.path[:0] = [str(tool), str(tool / "_contrib")]
    import esptool
    if not esptool.__version__.startswith("4.9."):
        raise ValueError("请使用本项目 PlatformIO 配套的 esptool 4.9")
    print("将复位目标板并中断它正在运行的程序", flush=True)
    try:
        connect(esptool, str(port), inspect=args.inspect, images=images)
    except (Exception, KeyboardInterrupt):
        if images is None:
            print("本次操作未写入 Flash。若原程序没有恢复，请断开 USB，核对板型后重新上电。", file=sys.stderr)
        raise


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("操作已中止")
    except Exception as error:
        sys.exit(f"未完成 · {error}")
