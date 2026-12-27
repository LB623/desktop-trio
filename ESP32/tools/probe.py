"""在 Mac 上检查口袋工地的 USB 连接。不指定模式时只列出候选串口。"""
import argparse
import binascii
from contextlib import contextmanager, suppress
import errno
import fcntl
import os
import re
import secrets
import select
import stat
import struct
import sys
import termios
import time
from typing import NamedTuple

USB = ("cu.usbserial", "cu.usbmodem", "cu.SLAB_USBtoUART", "cu.wchusbserial", "cu.wchusb")
SCREEN = ("未找到 0x3F 屏幕", "小屏已连接", "屏幕没有响应，检查接线")
VERSION, ARTWORK = 1, 2
LENGTH = 360  # Six seconds at 60 Hz, sampled at 25 Hz.


class Failure(Exception):
    pass


class Status(NamedTuple):
    protocol: int
    artwork: int
    challenge: int
    session: int
    sequence: int
    screen: int
    presses: int


def heartbeat(line):
    if not re.fullmatch(rb"@H[0-9A-F]{36}", line):
        return None
    raw = binascii.unhexlify(line[2:])
    if binascii.crc_hqx(b"H" + raw[:-2], 0xffff) != int.from_bytes(raw[-2:], "big"):
        return None
    h = Status(*struct.unpack("<BBIIIBB", raw[:-2]))
    if not h.challenge:
        return None
    if (h.protocol, h.artwork) != (VERSION, ARTWORK):
        raise Failure("请更新小屏固件，协议或图形版本不符")
    if h.screen < len(SCREEN) and (h.session or not h.sequence):
        return h
    return None


def snapshot(challenge, session, sequence, tick, hidden=False):
    # Roster ID, role, look, move, x, start. Seats keep each prop in its own columns.
    acts = ((1, 1, 1, 19, 19, 6),    # Dali, forge
            (2, 2, 0, 20, 43, 45),   # Aliu, gum
            (4, 4, 0, 22, 72, 123),  # Xiaoman, firefly
            (3, 3, 0, 21, 99, 84))   # Laojiao, plane
    body = struct.pack("<BBIIIIBBHH6B", VERSION, ARTWORK, challenge, session, sequence, tick,
                       int(hidden), 0, 0 if hidden else tick, 0 if hidden else LENGTH,
                       0, 0, 0, 64, 30, 0 if hidden else len(acts))
    if not hidden:
        for actor, role, look, move, x, start in acts:
            frame = tick - start
            if not 0 <= frame < 228:
                move, frame = 0, tick
            body += struct.pack("<BBBBHHBB", actor, role, look, move, frame,
                                228 if move else LENGTH, x, 30)
    return envelope(body)


def envelope(body):
    crc = binascii.crc_hqx(b"S" + body, 0xffff)
    return b"@S" + body.hex().upper().encode() + b"%04X\n" % crc


@contextmanager
def port(path, demo):
    flags = os.O_RDWR if demo else os.O_RDONLY
    fd = os.open(path, flags | os.O_NOCTTY | os.O_NONBLOCK | os.O_NOFOLLOW)
    try:
        fcntl.ioctl(fd, termios.TIOCEXCL)
        config = termios.tcgetattr(fd)
        # Raw 115200 8N1. In particular, never echo board messages to the board.
        config[:6] = [0, 0, termios.CS8 | termios.CREAD | termios.CLOCAL, 0,
                      termios.B115200, termios.B115200]
        config[6][termios.VMIN], config[6][termios.VTIME] = 1, 0
        termios.tcsetattr(fd, termios.TCSANOW, config)
        termios.tcflush(fd, termios.TCIFLUSH)
        yield fd
    finally:
        os.close(fd)


def send(fd, line):
    deadline = time.monotonic() + 0.25
    while line:
        left = deadline - time.monotonic()
        if left <= 0 or not select.select([], [fd], [], left)[1]:
            raise Failure("串口发送超时，请检查数据线")
        try:
            count = os.write(fd, line)
        except BlockingIOError:
            continue
        if not count:
            raise Failure("连接已断开")
        line = line[count:]


class Reader:
    def __init__(self):
        self.received = False
        self.partial = b""

    def read(self, fd, wake):
        if not select.select([fd], [], [], max(0, wake - time.monotonic()))[0]:
            return
        try:
            data = os.read(fd, 512)
        except BlockingIOError:
            return
        if not data:
            raise Failure("连接已断开，请检查原接口")
        self.received = True
        lines = (self.partial + data).split(b"\n")
        self.partial = lines.pop()[-38:]
        for line in lines:
            # A new '@' always restarts the frame. Never print serial input.
            _, marker, body = line.rpartition(b"@")
            h = heartbeat(marker + body)
            if h is not None:
                yield h


def monitor(fd, demo):
    print("等待工友板回应", flush=True)
    previous = None
    reader = Reader()
    confirmed = False
    session = sequence = tick = 0
    start = next_send = None
    deadline = time.monotonic() + 3.2  # Opening a serial port can reboot the ESP32.
    try:
        while True:
            now = time.monotonic()
            if now >= deadline:
                if tick == LENGTH:
                    raise Failure("未收到清屏回执，请检查连接")
                if session:
                    raise Failure("未收到当前会话的新回执，已停止发送")
                if previous:
                    raise Failure("连接已断开，主板心跳超时")
                raise Failure("没有收到有效的工友板心跳" if reader.received else "等待工友板回应超时")
            if next_send is not None and now >= next_send:
                elapsed = now - start
                tick = min(int(elapsed * 60), LENGTH)
                sequence += 1
                send(fd, snapshot(previous.challenge, session, sequence, tick, tick == LENGTH))
                if tick == LENGTH:
                    # Wait for the exact hidden sequence, not just any late
                    # frame from the clip. The board replies every 500 ms.
                    next_send = None
                    deadline = time.monotonic() + 1.25
                else:
                    # Jump over missed frames instead of replaying a backlog.
                    next_send = start + (int(elapsed * 25) + 1) / 25
            wake = min(deadline, next_send) if next_send is not None else deadline
            for h in reader.read(fd, wake):
                same = previous and (h.challenge, h.session) == (previous.challenge, previous.session)
                if same:
                    delta = (h.presses - previous.presses) & 255
                    if (h.sequence - previous.sequence) & 0x80000000 or delta >= 128:
                        continue
                if demo:
                    if not session and h.session:
                        raise Failure("主板仍有会话，请先断开小屏，等两秒再试")
                    if session and (h.challenge != previous.challenge or h.session != session):
                        if not h.session and h.challenge == previous.challenge and start is None:
                            continue
                        raise Failure("主板已重启或会话已改变，请重新点播")
                    if session and not 1 <= h.sequence <= sequence:
                        continue
                    if h.screen != 1:
                        raise Failure("主板在线，" + SCREEN[h.screen])
                    if not session:
                        # Bind using an empty scene. Do not send the clip until this session is echoed.
                        session = secrets.randbelow(0xffffffff) + 1
                        sequence = 1
                        send(fd, snapshot(h.challenge, session, sequence, 0, True))
                    elif start is None:
                        start = next_send = time.monotonic()
                    elif tick == LENGTH and h.sequence == sequence:
                        print("测试片结束，主板已接收清屏请求")
                        return
                    elif h.sequence > 1 and not confirmed:
                        confirmed = True
                        print("主板已接收测试画面，请看实物小屏。可按外接键测试", flush=True)
                if same and h.session and delta == 1:
                    print("外接键按下一次", flush=True)
                if not previous or h.screen != previous.screen or (not demo and not same):
                    print("主板在线，" + SCREEN[h.screen], flush=True)
                if tick != LENGTH and (not demo or not same or h.sequence != previous.sequence):
                    deadline = time.monotonic() + 1.6
                previous = h
    except KeyboardInterrupt:
        if start is not None:
            with suppress(Failure, OSError):
                send(fd, snapshot(previous.challenge, session, sequence + 1, tick, True))
        raise


def candidate(name):
    return name.startswith(USB) and "/" not in name and name.isprintable()


def usb_names():
    # Inspect directory entries only. Never follow a link or open a candidate.
    paths = set()
    try:
        for name in os.listdir("/dev"):
            if not candidate(name):
                continue
            path = "/dev/" + name
            with suppress(FileNotFoundError):  # unplugged during this scan
                if stat.S_ISCHR(os.lstat(path).st_mode):
                    paths.add(path)
    except OSError as error:
        raise Failure("无法读取 /dev 设备列表，请检查访问权限。未打开串口") from error
    return paths


def find():
    baseline = previous = usb_names()
    print(f"已有 {len(baseline)} 个 USB 串口候选，未确认板型")
    for path in sorted(baseline):
        print(path)
    print("现在只接目标主板。等待 30 秒，不打开串口。按 Ctrl-C 退出", flush=True)
    deadline = time.monotonic() + 30
    repeats = 0
    while True:
        time.sleep(0.25)
        if time.monotonic() >= deadline:
            raise Failure("30 秒内没有稳定新增的 USB 串口候选。请检查数据线、USB 配件许可和串口驱动")
        current = usb_names()
        repeats = repeats + 1 if current == previous else 1
        previous = current
        # Settle the whole list together so a second interface can appear.
        if repeats != 3 or current == baseline:
            continue
        added = current - baseline
        baseline = current
        if not added:
            print(f"已移除串口，现有 {len(current)} 个候选。可以重新插入主板", flush=True)
            continue
        print(f"新增 {len(added)} 个 USB 串口候选，未确认板型")
        for path in sorted(added):
            print(path)
        if len(added) > 1:
            print("发现多个候选，未代选。请拔下目标主板，重跑 --find 后只接这块板")
        return


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--find", action="store_true", help="先启动再插板，等 30 秒找新增候选，不打开串口")
    mode.add_argument("--listen", metavar="PORT", help="只听主板，不发串口数据。Ctrl-C 退出")
    mode.add_argument("--demo", metavar="PORT", help="点播六秒四人测试片并检查回执")
    args = parser.parse_args(argv)
    try:
        if args.find:
            find()
            return 0
        path = args.listen if args.listen is not None else args.demo
        if path is None:
            names = sorted("/dev/" + name for name in os.listdir("/dev") if candidate(name))
            print("\n".join(names) or "没找到串口，请检查数据线与 USB 配件许可")
            return 0
        if not path.startswith("/dev/") or not candidate(path[5:]):
            parser.error("请指定列表中的 USB 串口完整路径")
        print("请先到「口袋工地 → 断开小屏」。打开串口可能使主板复位，本工具不刷写固件。", flush=True)
        with port(path, args.demo is not None) as fd:
            monitor(fd, args.demo is not None)
        return 0
    except KeyboardInterrupt:
        print("已停止")
        return 130
    except Failure as exc:
        print(exc, file=sys.stderr)
    except (OSError, termios.error) as exc:
        code = exc.args[0]
        if code in (errno.EACCES, errno.EPERM):
            message = "访问被拒，请解锁 Mac 并允许 USB 配件连接"
        elif code in (errno.ENOENT, errno.ENXIO, errno.ENODEV, errno.EIO):
            message = "连接已断开，请检查原接口"
        else:
            message = "串口不可用，请关闭串口监视器"
        print(message, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
