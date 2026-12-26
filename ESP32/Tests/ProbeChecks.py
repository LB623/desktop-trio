"""Exercise the public probe modes on private PTYs and replay their poses with the board code."""
import builtins
from contextlib import ExitStack, redirect_stdout, redirect_stderr
import errno
import io
import os
from pathlib import Path
import pty
import select
import signal
import stat
import struct
import subprocess
import sys
import termios
import time
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import probe
from port import envelope

PORT = "/dev/cu.usbserial-offline"
PRIVATE = b"private serial chatter"


def choices():
    names = ["cu.usbserial-a", "cu.usbmodem-b", "cu.SLAB_USBtoUART", "cu.wchusbserial", "cu.wchusb123"]
    fake = names + ["tty.usbserial-a", "cu.Bluetooth", "cu.other", "stdout"]
    with patch.object(os, "open", side_effect=AssertionError), patch.object(os, "lstat", side_effect=AssertionError), \
            patch.object(os, "listdir", return_value=fake) as listing, redirect_stdout(io.StringIO()) as out:
        assert probe.main([]) == 0
        assert out.getvalue().splitlines() == sorted("/dev/" + name for name in names)
        for args in (["--listen", PORT, "--demo", PORT], ["--listen", "/dev/cu.other"],
                     ["--demo", PORT + "/../other"], ["--demo"], ["--find", PORT],
                     ["--find", "--listen", PORT], ["--demo", PORT, "--find"],
                     ["--find", "--port", PORT], ["--find", "--confirm", "ESP32"],
                     ["--find", "--write"], ["--find", "--handshake"], ["--find", "--inspect"]):
            with redirect_stderr(io.StringIO()):
                try:
                    probe.main(args)
                except SystemExit as exc:
                    assert exc.code == 2
                else:
                    assert False, args
        listing.assert_called_once_with("/dev")
    for code, expected in ((errno.EACCES, "访问被拒"), (errno.EBUSY, "串口不可用"),
                           (errno.ENOENT, "连接已断开")):
        with patch.object(os, "open", side_effect=OSError(code, "offline")) as opened, \
                patch.object(os, "listdir", side_effect=AssertionError), \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as err:
            assert probe.main(["--listen", PORT]) == 1 and expected in err.getvalue()
            assert opened.call_count == 1 and opened.call_args.args[0] == PORT


def discovery():
    names = {"A": "cu.usbserial-before", "B": "cu.usbmodem-new", "C": "cu.wchusbserial-other"}
    noise = {"cu.usbserial-file": stat.S_IFREG, "cu.usbmodem-link": stat.S_IFLNK,
             "cu.wchusb-dir": stat.S_IFDIR, "cu.usbserial-vanished": None}

    def metadata(path):
        name = path.removeprefix("/dev/")
        assert path == "/dev/" + name
        if name in names.values():
            return terminal
        if noise[name] is None:
            raise FileNotFoundError
        return SimpleNamespace(st_mode=noise[name])

    # Each string is a directory snapshot. Repeat the final one until completion.
    def run(rows, added="", message="", code=0):
        now = 0

        def wait(seconds):
            nonlocal now
            assert seconds == 0.25 and now < 30
            now += seconds

        def listing(folder):
            assert folder == "/dev"
            row = rows[min(int(now * 4), len(rows) - 1)]
            if isinstance(row, BaseException):
                raise row
            return [names[k] for k in row] + list(noise) + ["tty.usbserial-a", "cu.other", "cu.usbmodem\n"]

        folder = SimpleNamespace(listdir=listing, lstat=metadata)
        clock = SimpleNamespace(monotonic=lambda: now, sleep=wait)
        with patch.object(probe, "os", folder), patch.object(probe, "time", clock), \
                redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            assert probe.main(["--find"]) == code, (rows, out.getvalue(), err.getvalue())
        result = out.getvalue()
        assert message in result + err.getvalue(), (rows, result, err.getvalue())
        initial = rows[0] if isinstance(rows[0], str) else ""
        if isinstance(rows[0], str):
            assert result.startswith(f"已有 {len(initial)} 个 USB 串口候选，未确认板型")
        expected = ["/dev/" + name for group in (initial, added) for name in sorted(names[k] for k in group)]
        assert [s for s in result.splitlines() if s.startswith("/dev/")] == expected, (rows, result)
        if added:
            assert f"新增 {len(added)} 个 USB 串口候选，未确认板型" in result
            assert ("未代选" in result) == (len(added) > 1)
        else:
            assert "新增" not in result
        return now

    with ExitStack() as cleanup:
        master, slave = pty.openpty()
        cleanup.callback(os.close, master)
        cleanup.callback(os.close, slave)
        terminal = os.fstat(slave)
        before = termios.tcgetattr(slave)
        with ExitStack() as blocked:
            for owner, methods in [(probe, ("port", "monitor", "send")), (builtins, ("open",)),
                                   (io, ("open",)), (os, ("open", "read", "write")), (probe.fcntl, ("ioctl",)),
                                   (termios, ("tcgetattr", "tcsetattr", "tcflush", "tcsendbreak"))]:
                for method in methods:
                    blocked.enter_context(patch.object(owner, method, side_effect=AssertionError(method)))
            assert run(["", "B"], "B") == 0.75
            run(["CA", "ABC", "BAC", "ACB"], "B")
            run(["A", "BC"], "BC")
            assert run(["A", "AB", "ACB", "ABC", "ACB"], "BC") == 1
            assert run(["A", "AB", "ACB", "AB"], "B") == 1.25
            run(["A", "", "", "", "A"], "A", "已移除串口")
            run(["AB", "A", "A", "A", "AC"], "C", "已移除串口")
            for rows in ([""], ["A"], ["A", ""], ["A", "", "", "A"], ["", "B", "B", ""], [""]*118 + ["B"]):
                assert run(rows, message="30 秒内没有稳定新增", code=1) == 30
            run([PermissionError()], message="无法读取 /dev", code=1)
            run(["A", "AB", PermissionError()], message="无法读取 /dev", code=1)
            run(["", "B", KeyboardInterrupt()], message="已停止", code=130)
        assert termios.tcgetattr(slave) == before
        assert not select.select([master, slave], [], [], 0)[0]
    print("PASS --find snapshots, stable add/remove/replug, multiple, bounce, non-device, timeout, "
          "denied, Ctrl-C, PTY unchanged, zero serial opens, bytes or control calls")


def child(slave, mode):
    # The CLI sees a USB name. Resolve only that name to our inherited private PTY.
    real_open = os.open
    path = os.ttyname(slave)
    opened = []

    def selected(name, flags):
        assert name == PORT and not opened
        assert flags & os.O_ACCMODE == (os.O_RDONLY if mode == "--listen" else os.O_RDWR)
        opened.append(real_open(path, flags))
        return opened[0]

    with patch.object(os, "open", selected), patch.object(os, "listdir", side_effect=AssertionError):
        result = probe.main([mode, PORT])
    assert len(opened) == 1
    try:
        os.fstat(opened[0])
    except OSError as exc:
        assert exc.errno == errno.EBADF
    else:
        raise AssertionError("probe did not release its port")
    sys.exit(result)


def hello(nonce=701, session=0, sequence=0, lcd=1, press=0, protocol=1, art=2):
    return envelope(b"H", struct.pack("<BBIIIBB", protocol, art, nonce, session, sequence, lcd, press))


class Board:
    def __init__(self, mode="--demo"):
        self.master, self.slave = pty.openpty()
        self.process = subprocess.Popen([sys.executable, "-B", __file__, "--child", str(self.slave), mode],
                                        pass_fds=(self.slave,), stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT, bufsize=0)
        self.buffer = b""

    def __enter__(self):
        self.expect("打开串口可能使主板复位")
        self.expect("等待工友板回应")
        attrs = termios.tcgetattr(self.slave)
        assert not attrs[3] & (termios.ECHO | termios.ICANON)
        assert attrs[4] == attrs[5] == termios.B115200
        return self

    def __exit__(self, *exc):
        if self.process.poll() is None:
            self.process.terminate()
        self.process.wait(timeout=3)
        self.process.stdout.close()
        if self.master is not None:
            os.close(self.master)
        os.close(self.slave)

    def expect(self, message):
        assert select.select([self.process.stdout], [], [], 3)[0], message
        line = self.process.stdout.readline()
        assert PRIVATE not in line and message in line.decode(), (message, line)

    def finish(self, code, message):
        output, _ = self.process.communicate(timeout=5)
        assert self.process.returncode == code and message in output.decode(), (code, output)
        assert not any(s in output for s in (PRIVATE, b"@H", b"@S", b"Traceback", "外接键按下".encode()))
        return output.decode()

    def put(self, stream):
        assert os.write(self.master, stream) == len(stream)

    def quiet(self):
        assert not self.buffer and not select.select([self.master], [], [], 0.06)[0], "unexpected serial data"

    def read(self):
        while b"\n" not in self.buffer:
            assert select.select([self.master], [], [], 2)[0], "no scene"
            self.buffer += os.read(self.master, 512)
        line, self.buffer = self.buffer.split(b"\n", 1)
        body = bytes.fromhex(line[2:-4].decode())
        assert envelope(b"S", body) == line + b"\n"
        protocol, art, nonce, session, sequence, tick = struct.unpack_from("<BBIIII", body)
        assert protocol == 1 and art == 2 and nonce == 701 and session and sequence
        hidden = body[18] == 1
        assert (len(body), body[29]) == ((30, 0) if hidden else (70, 4))
        if not hidden:
            roster = [(body[i], body[i+1], body[i+8]) for i in range(30, 70, 10)]
            assert roster == [(1, 1, 19), (2, 2, 43), (4, 4, 72), (3, 3, 99)]
        assert line + b"\n" == probe.snapshot(nonce, session, sequence, tick, hidden)
        return session, sequence, tick, hidden

    def bind(self):
        self.put(hello())
        self.expect("主板在线，小屏已连接")
        session, seq, tick, hidden = self.read()
        assert (seq, tick, hidden) == (1, 0, True)
        self.quiet()
        return session


def listen():
    with Board("--listen") as board:
        board.put(PRIVATE + b"\n@H1234" + hello(nonce=0) + hello(lcd=9) + hello(sequence=3))
        board.put(b"@H" + b"A"*1000 + b"\n" + hello()[:-5] + b"0000\n")
        board.quiet()
        first = hello(701, 5, 10, lcd=0, press=255)
        board.put(b"@H000" + first[:9])
        board.quiet()
        board.put(first[9:])
        board.expect("未找到 0x3F")
        board.put(hello(701, 5, 11, lcd=2, press=255))
        board.expect("屏幕没有响应")
        board.put(hello(701, 5, 12, press=255))
        board.expect("小屏已连接")
        board.put(hello(701, 5, 13, press=0)*3 + first + hello(701, 5, 13, press=255))
        board.expect("外接键按下一次")
        board.put(hello(701, 5, 14, press=0) + hello(701, 5, 15, press=3))
        board.put(hello(702, 7, 1, press=4)*2)
        board.expect("主板在线，小屏已连接")
        board.process.send_signal(signal.SIGINT)
        board.finish(130, "已停止")
        board.quiet()
    print("PASS probe USB names, selection, release, listen PTY zero bytes, LCD 0/2/1, "
          "split/resync, button 255→0, duplicates, reorder, count gap, restart and Ctrl-C")


def failures():
    for frame, message in ((hello(art=1), "请更新小屏固件"), (hello(protocol=2), "请更新小屏固件"),
                           (hello(session=91, sequence=3), "主板仍有会话"),
                           (hello(lcd=0), "未找到 0x3F"), (hello(lcd=2), "屏幕没有响应")):
        with Board() as board:
            board.put(frame)
            board.finish(1, message)
            board.quiet()
    with Board() as wrong, Board() as silent, Board() as stale, Board("--listen") as lost:
        wrong.put(PRIVATE + b"\n" + hello().lower())
        stale.bind()
        lost.put(hello())
        lost.expect("主板在线")
        stale.finish(1, "未收到当前会话")
        lost.finish(1, "主板心跳超时")
        wrong.finish(1, "没有收到有效")
        silent.finish(1, "等待工友板回应超时")
        for board in (wrong, silent, stale, lost):
            board.quiet()
    with Board("--listen") as board:
        os.close(board.master)
        board.master = None
        board.finish(1, "连接已断开")
    for restarted in (False, True):
        with Board() as board:
            session = board.bind()
            other = hello(702) if restarted else hello(701, 1 + session % 0xffffffff, 1)
            board.put(hello(701, session, 77) + other)
            assert "已接收" not in board.finish(1, "会话已改变")
            board.quiet()
    print("PASS probe unavailable, denied, version, LCD, occupied, invalid/silent input, "
          "missing ACK, unplug, wrong or unsent ACK, no serial text disclosed")


def demo():
    with Board() as board:
        first = board.bind()
        board.put(hello(701, first, 1))
        assert not board.read()[-1]
        board.process.send_signal(signal.SIGINT)
        while not board.read()[-1]:
            pass
        assert "已接收" not in board.finish(130, "已停止")
    with Board() as board:
        session = board.bind()
        assert session != first
        board.put(hello(701, session, 1, press=255))
        last, previous = 1, 0
        start = time.monotonic()
        while True:
            current, seq, tick, hidden = board.read()
            assert current == session and seq == last + 1 and tick >= previous
            last, previous = seq, tick
            if hidden:
                break
            if seq == 2:
                board.put(hello(701, session, seq, press=0)*2)
                board.expect("主板已接收测试画面")
                board.expect("外接键按下一次")
            elif seq % 10 == 0:
                board.put(hello(701, session, seq))
        assert tick == 360 and 120 <= last-2 <= 151 and 5.8 <= time.monotonic()-start < 8
        board.put(hello(701, session, last-1))
        board.quiet()
        assert board.process.poll() is None
        board.put(hello(701, session, last))
        board.finish(0, "已接收清屏请求")
    with Board() as lost:
        session = lost.bind()
        lost.put(hello(701, session, 1))
        while True:
            _, seq, _, hidden = lost.read()
            if hidden:
                break
            if seq % 10 == 0:
                lost.put(hello(701, session, seq))
        lost.put(hello(701, session, seq-1))
        lost.finish(1, "未收到清屏回执")
        lost.quiet()
    print(f"PASS probe active PTY, fresh binding, interrupt, {last-2} visible frames, matching ACK and hide")


def replay(exe):
    lines = [probe.snapshot(701, 17, i+1, i, i == 0) for i in range(360)]
    lines += [b"-\n"]*110
    lines += [probe.snapshot(702, 29, i+1, i, i >= 31) for i in range(42)]
    pixels = subprocess.check_output([exe, exe.parent / "probe-replay.csv"], input=b"".join(lines))
    assert len(pixels) == len(lines)*512
    frames = [pixels[i:i+512] for i in range(0, len(pixels), 512)]
    assert not any(frames[0]) and all(map(any, frames[6:360]))
    assert not any(map(any, frames[450:470])) and all(map(any, frames[475:500]))
    assert not any(frames[-1])
    assert all(not any(pixels[x::128]) for x in (0, 31, 57, 87, 127))
    for left, right in ((1, 31), (32, 57), (58, 87), (88, 127)):
        poses = {b"".join(f[i+left:i+right] for i in range(0, 512, 128)) for f in frames[6:360]}
        assert len(poses) >= 10 and all(map(any, poses))
    print("PASS probe Link.cpp + Render.cpp, four moving workers, clear on loss, fresh recovery and hidden end")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    if len(sys.argv) == 4 and sys.argv[1] == "--child":
        child(int(sys.argv[2]), sys.argv[3])
    if len(sys.argv) != 2:
        raise SystemExit("Run Tests/check.sh to build the offline probe replay")
    choices()
    discovery()
    listen()
    failures()
    demo()
    replay(Path(sys.argv[1]))
