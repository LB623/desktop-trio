"""掌心萤火 · 终端模拟 RGB 灯和光敏电阻。无需接板。"""
import argparse
import binascii
import math
import shutil
import struct
import sys

import probe
import virtual

# Each keeper has a separate roster ID and can lend their hands and brim.
KEEPERS = (virtual.Member("小满", 4, 4, 23, 120, uniform=True),
           virtual.Member("大力", 1, 1, 23, 120, uniform=True),
           virtual.Member("阿溜", 2, 2, 23, 120, uniform=True))
TOUR = {12: "b", 90: "d", 143: "f", 220: "b", 285: "c", 306: "2",
        343: "c", 365: "b", 431: "d", 469: "f", 547: "h", 571: "h"}
KEYS = b"bdfc1230npzh"


def lamp_packet(challenge, session, sequence, rgb):
    raw = struct.pack("<BIII3B", 1, challenge, session, sequence, *rgb)
    return b"@L" + raw.hex().upper().encode() + b"%04X\n" % binascii.crc_hqx(b"L"+raw, 0xffff)


class PalmLight(virtual.Preview):
    def __init__(self, chip):
        super().__init__(chip)
        self.link = True
        self.roster = KEEPERS[:1]
        self.hand = self.covered = self.ready = False
        self.rgb = bytes(3)
        self.phase = "待机"

    def phase_at(self, name):
        self.phase = name
        self.began = self.clock
        if name == "待机":
            self.active = None

    def control(self, key):
        if key in ("d", "f"):
            self.hand = key == "d"
        elif key.isdecimal() and int(key) <= len(KEEPERS):
            i = int(key)
            self.roster = KEEPERS[i-1:i] if i else KEEPERS
            self.next_actor = 0
            self.waking = False
            self.phase_at("待机")
        else:
            super().control(key)
            if key in ("h", "z"):
                self.phase_at("待机")
            if self.hidden:
                self.ready = self.covered = False

    def reply(self, h):
        if not self.status or self.status.challenge != h.challenge:
            self.ready = self.covered = False
            self.phase_at("待机")
        super().reply(h)

    def press(self):
        # A second press cannot teleport a firefly already in flight.
        if self.ready and self.phase == "待机":
            super().press()
            self.phase_at("放飞")

    def accessory(self, line):
        raw=bytes.fromhex(line[2:-5].decode())
        if line[:2] != b"@A" or binascii.crc_hqx(b"A"+raw, 0xffff) != int(line[-5:-1], 16):
            raise RuntimeError("灯光报告校验失败")
        version, caps, nonce, session, seq, covered, _ = struct.unpack("<BBIIIBB", raw)
        if (version == 1 and caps & 3 == 3 and nonce == self.status.challenge
                and session == self.session and seq == self.status.sequence
                and self.link and not self.hidden):
            self.ready = True
            self.covered = bool(covered)

    def flight(self):
        age = self.clock-self.began
        if not self.paused:
            if self.phase == "放飞" and age >= 50:
                self.phase_at("灯上")
            elif self.phase == "灯上" and self.covered:
                self.phase_at("寻找")
            elif ((self.phase == "寻找" and not self.covered) or
                  (self.phase == "灯上" and age >= 175)):
                self.phase_at("飞回")
            elif self.phase == "飞回" and age >= 62:
                self.phase_at("待机")

    def packet(self):
        if not self.link or not self.status:
            return b""
        if not self.active:
            return super().packet()
        self.flight()
        if not self.active:
            return super().packet()
        self.sequence += 1
        age = self.clock-self.began
        seat = self.roster.index(self.active)
        center = (2*seat+1)*128 // (2*len(self.roster))
        d = -1 if center > 64 else 1
        edge = 127 if d == 1 else 0
        rgb, star, owners, x, y = None, 0, 0, 64, 30
        move = (7, age*60//25 % 96, 96)
        if self.phase == "放飞":
            move = (self.active.trick, age*60//25, self.active.length)
            star = self.active.actor
            if age < 24:
                owners = 1 << seat
                x, y = center+11*d, 22-round(age*8/23)
            else:
                u = (age-23)/26
                x = round(center+11*d+(edge-center-11*d)*u*u)
                y = round(14-9*math.sin(u*math.pi))
        elif self.phase == "灯上":
            glow = round(18*math.cos(age*math.pi/23))
            rgb = (232+glow, 150+glow, 26)
        elif self.phase == "寻找":
            rgb = (max(9, 225-45*age), max(3, 140-28*age), 1)
        elif self.phase == "飞回":
            star = self.active.actor
            remaining = max(0, 1-age/35)
            x = round(center+3*d + (edge-center-3*d)*remaining**2)
            y = round(4+10*remaining-5*math.sin(math.pi*remaining))
            if age >= 35:
                move = (5, (age-35)*60//25, 65)
        h = self.status
        raw = struct.pack("<BBIIIIBBHH6B", probe.VERSION, probe.ARTWORK, h.challenge,
                          self.session, self.sequence, self.frame*60//25, 0, 0, 0, 0,
                          star, 5 if star else 0, owners, x, y, len(self.roster))
        for i, member in enumerate(self.roster):
            seat_x = (2*i+1)*128 // (2*len(self.roster))
            look = int(seat_x > 64) | (2 if self.night else 0) | (16 if self.paused else 0)
            pose = move if member == self.active else (0, (self.clock*60//25+member.actor*23)%180, 180)
            raw += struct.pack("<BBBBHHBB", member.actor, member.role, look, *pose, seat_x, 30)
        prefix = lamp_packet(h.challenge, self.session, self.sequence, rgb) if rgb else b""
        return prefix + probe.envelope(raw)

    def step(self):
        packet = self.packet()
        for start in range(0, 460, 115):
            data = packet[start:start+115]
            self.chip.stdin.write(bytes((0 if self.hand else 200, self.button>0, len(data))) + data)
            self.chip.stdin.flush()
            result = self.chip.stdout.read(516)
            if len(result) != 516:
                raise RuntimeError("模拟小屏无响应")
            self.rgb = result[:3]
            for line in self.chip.stdout.read(result[-1]).splitlines(keepends=True):
                if line.startswith(b"@H"):
                    h = probe.heartbeat(line.rstrip(b"\n"))
                    if not h or h.screen != 1:
                        raise RuntimeError("小屏心跳异常")
                    self.reply(h)
                else:
                    self.accessory(line)
        self.button = max(0, self.button-1)
        self.frame += 1
        if not (self.paused or self.hidden):
            self.clock += 1
        return result[3:515]


def view(sim, ram, auto):
    width, height = shutil.get_terminal_size()
    if width < 68 or height < 15:
        return "请放大终端至 68 列 × 15 行，按 Q 退出"
    wide = width >= 132 and height >= 23
    label = "停发" if not sim.link else "收工" if sim.hidden else "暂停" if sim.paused else (
        "睡觉" if sim.sleeping else sim.phase)
    head = f"  掌心萤火    {'自动演示' if auto else '手动'}   {label}   {'、'.join(a.name for a in sim.roster)}"
    lines = ["  \033[48;5;151;38;5;23m"+row+"\033[0m" for row in virtual.rows(ram, wide)]
    colour = 16+sum(w*round(v/51) for w, v in zip((36, 6, 1), sim.rgb))
    if colour == 16 and any(sim.rgb):
        colour = 52
    bulb = f"  灯  \033[48;5;{colour}m        \033[0m  #{sim.rgb.hex().upper()}"
    bulb += ("   手已罩住" if sim.hand else "   手已松开") + ("   传感器已遮光" if sim.covered else "")
    return "\033[K\n".join([head, *lines, bulb, "  B 放飞    D 罩住    F 松手    C 停发或重连",
                         "  1 小满    2 大力    3 阿溜    0 全部    N 换装",
                         "  Z 睡醒    P 暂停    H 收工或返回    Q 退出"])


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        parser.error("请在交互式终端运行")
    if not shutil.which("clang++"):
        parser.error("请先安装 Xcode 命令行工具")
    try:
        with virtual.board(lamp=True) as chip:
            virtual.play(PalmLight(chip), TOUR, view, KEYS)
    except KeyboardInterrupt:
        pass
