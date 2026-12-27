"""在终端试 128×32 小屏。只用模拟的按键、串口和液晶屏。"""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import select
import shutil
import struct
import subprocess
import sys
import tempfile
import termios
import time
import tty
from typing import NamedTuple

import probe


class Member(NamedTuple):
    name: str
    actor: int
    role: int
    trick: int
    length: int
    doze: bool = False
    uniform: bool = False


# Sample roster only. Stable IDs travel with each member, independent of seat.
CAST = (Member("小满", 4, 4, 22, 228, uniform=True), Member("奶糖", 254, 5, 25, 216, True),
        Member("泡泡", 255, 6, 25, 216, True))
# Commands at 25 Hz. Pressing a control takes over at the current frame.
TOUR = {15: "b", 36: "l", 111: "c", 125: "b", 168: "p", 193: "p", 247: "n",
        270: "z", 312: "z", 345: "0", 363: "c", 380: "2", 421: "c", 440: "b",
        540: "h", 562: "h"}


@contextmanager
def board(lamp=False):
    # BoardFilm runs setup() once, then ten loop() passes per request. Only
    # the Arduino peripherals are fake. There are no device paths to open.
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="trio-lcd-") as folder:
        exe = Path(folder) / "board"
        profile = ["Tests/BoardFilm.cpp"]
        if lamp:
            profile = ["-DPOCKET_RGB_PINS=100,101,102", "-DPOCKET_RGB_INVERT=0",
                       "-DPOCKET_LIGHT_PIN=103", "-DPOCKET_LIGHT_DARK=50",
                       "-DPOCKET_LIGHT_BRIGHT=160", "Tests/LightBoard.cpp"]
        subprocess.run(["clang++", "-std=c++11", "-O2", "-ITests/fakes", "-Iinclude",
                        "src/main.cpp", "src/Link.cpp", "src/Render.cpp", *profile,
                        "-o", exe], cwd=root, check=True)
        with subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as chip:
            yield chip
            chip.stdin.close()
            if chip.wait(timeout=2):
                raise RuntimeError("模拟主板退出异常")


class Preview:
    def __init__(self, chip):
        self.chip = chip
        self.roster = CAST[:1]
        self.link = self.paused = self.sleeping = self.hidden = self.night = False
        self.status = None
        self.active = None
        self.waking = False
        self.next_actor = self.session = self.sequence = self.button = 0
        self.clock = self.began = self.frame = 0

    def control(self, key):
        if key in ("b", "l"):
            self.button = 3 if key == "b" else 32
        elif key == "c":
            self.link = not self.link
        elif key == "n" and any(a.uniform for a in self.roster):
            self.night = not self.night
        elif key == "h":
            self.hidden = not self.hidden
        elif key == "p":
            self.paused = not self.paused
        elif key == "z":
            self.sleeping = not self.sleeping
            self.active = None
            self.waking = not self.sleeping
            self.began = self.clock
        elif key.isdecimal() and int(key) <= len(CAST):
            i = int(key)
            self.roster = CAST[i-1:i] if i else CAST
            self.active = None
            self.waking = False
            self.next_actor = 0

    def pose(self, member):
        tick = self.clock * 60 // 25
        age = tick - self.began * 60 // 25
        if self.sleeping:
            if member.doze:
                return (6, age, 42) if age < 42 else (8, (age-42) % 180, 180)
            return 8, min(age, 60), 0
        if self.active == member and age < member.length:
            return member.trick, age, member.length
        if self.waking and age < 42:
            return 9, age, 42
        return 0, (tick + member.actor * 23) % 180, 180

    def packet(self):
        if not self.link or not self.status:
            return b""
        self.sequence += 1
        members = () if self.hidden else self.roster
        body = struct.pack("<BBIIIIBBHH6B", probe.VERSION, probe.ARTWORK, self.status.challenge,
                           self.session, self.sequence, self.frame * 60 // 25, int(self.hidden),
                           0, 0, 0, 0, 0, 0, 64, 30, len(members))
        for i, member in enumerate(members):
            x = (2*i+1)*128 // (2*len(members))
            look = int(x > 64) | (2 if self.night and member.uniform else 0) | (16 if self.paused else 0)
            body += struct.pack("<BBBBHHBB", member.actor, member.role, look, *self.pose(member), x, 30)
        return probe.envelope(body)

    def reply(self, status):
        if not status or status.screen != 1:
            raise RuntimeError("模拟小屏心跳异常")
        if not self.status or self.status.challenge != status.challenge:
            self.session += 1
            self.sequence = 0
        elif (self.link and self.status.session == status.session == self.session
              and (status.presses - self.status.presses) % 256 == 1
              and not (self.hidden or self.paused or self.sleeping)):
            self.press()
        self.status = status

    def press(self):
        self.active = self.roster[self.next_actor]
        self.next_actor = (self.next_actor + 1) % len(self.roster)
        self.waking = False
        self.began = self.clock

    def step(self):
        packet = self.packet()
        # At 115200 8N1 at most 115 complete bytes fit in 10 ms.
        for start in range(0, 460, 115):
            data = packet[start:start+115]
            self.chip.stdin.write(bytes((self.button > 0, len(data))) + data)
            self.chip.stdin.flush()
            size = self.chip.stdout.read(1)
            if not size:
                raise RuntimeError("模拟主板无响应")
            if size[0]:
                self.reply(probe.heartbeat(self.chip.stdout.read(size[0]).rstrip(b"\n")))
            ram = self.chip.stdout.read(512)
            if len(ram) != 512:
                raise RuntimeError("模拟小屏画面不完整")
        self.button = max(0, self.button-1)
        self.frame += 1
        if not (self.paused or self.hidden):
            self.clock += 1
        return ram


def rows(ram, wide):
    def bit(x, y):
        return ram[y//8 * 128 + x] >> (y % 8) & 1
    # Keep all 4,096 pixels even on 80-column terminals.
    if wide:
        for y in range(0, 32, 2):
            yield "".join(" ▀▄█"[bit(x, y) + bit(x, y+1)*2] for x in range(128))
    else:
        dots = ((0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (0, 3), (1, 3))
        for y in range(0, 32, 4):
            yield "".join(chr(0x2800 + sum(bit(x+dx, y+dy) << i for i, (dx, dy) in enumerate(dots)))
                          for x in range(0, 128, 2))


def view(sim, ram, auto):
    width, height = shutil.get_terminal_size()
    wide = width >= 132 and height >= 23
    if width < 68 or height < 15:
        return "请放大终端至 68 列 × 15 行，按 Q 退出"
    label = "同步" if sim.link else "停发" if sim.sequence or sim.session > 1 else "待连接"
    states = ["、".join(a.name for a in sim.roster), "睡眠" if sim.sleeping else "清醒"]
    if sim.paused:
        states.append("暂停")
    if sim.night and any(a.uniform for a in sim.roster):
        states.append("夜班")
    if sim.hidden:
        states.append("收工")
    header = f"  口袋工地  /  虚拟小屏    {'自动演示' if auto else '手动'}    {label}    回执 {sim.status.sequence}"
    commands = "  ".join(f"{i} {a.name}" for i, a in enumerate(CAST, 1))
    screen = ["  \033[48;5;151;38;5;23m" + line + "\033[0m" for line in rows(ram, wide)]
    return "\033[K\n".join([header, *screen, "  模拟端    " + " · ".join(states),
                           "  C 接通或停发    B 短按    L 长按    H 收工或返回",
                           f"  {commands}  0 全部    N 换工装",
                           "  Z 睡醒    P 暂停或继续    Q 退出"])


def play(sim, tour=TOUR, display=view, keys=b"bclnhpz0123456789"):
    original = termios.tcgetattr(sys.stdin)
    auto = True
    try:
        tty.setcbreak(sys.stdin)
        print("\033[?1049h\033[?25l", end="")
        while True:
            deadline = time.monotonic() + .04
            if sim.frame > max(tour):
                auto = False
            if auto and sim.frame in tour:
                sim.control(tour[sim.frame])
            print("\033[H" + display(sim, sim.step(), auto) + "\033[J", end="", flush=True)
            while select.select([sys.stdin], [], [], max(0, deadline-time.monotonic()))[0]:
                key = os.read(sys.stdin.fileno(), 1).lower()
                if not key or key == b"q":
                    return
                if key in keys:
                    auto = False
                    sim.control(key.decode())
    finally:
        termios.tcsetattr(sys.stdin, termios.TCSAFLUSH, original)
        print("\033[0m\033[?25h\033[?1049l", end="", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        parser.error("请在交互式终端运行")
    if not shutil.which("clang++"):
        parser.error("请先安装 Xcode 命令行工具")
    try:
        with board() as chip:
            play(Preview(chip))
    except KeyboardInterrupt:
        pass
