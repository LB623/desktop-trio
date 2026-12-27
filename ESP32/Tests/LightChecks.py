"""Firmware lamp checks and the production Swift transport on a private PTY."""
from contextlib import contextmanager
import os
from pathlib import Path
import pty
import select
import struct
import subprocess
import sys
import time

from port import envelope
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import probe
import palm
from VirtualChecks import terminal

OFF, GOLD, EMBER = bytes(3), bytes((236, 145, 32)), bytes((8, 2, 1))


class Board:
    def __init__(self, proc):
        self.proc = proc
        self.ms = 0
        self.reports = []
        self.ack = None
        self.covered = False
        self.edges = []
        self.features = 3

    def step(self, data=b"", raw=200, down=False, fault=False):
        self.proc.stdin.write(bytes((raw, down | (fault<<1), len(data))) + data)
        self.proc.stdin.flush()
        self.lamp = self.proc.stdout.read(3)
        self.lcd = self.proc.stdout.read(512)
        self.ms += 10
        n = self.proc.stdout.read(1)[0]
        buf = self.proc.stdout.read(n)
        assert len(self.lcd) == 512 and len(buf) == n and n%39 == 0
        self.reports = buf.splitlines(keepends=True)
        for line in self.reports:
            if line.startswith(b"@H"):
                self.ack = probe.heartbeat(line.rstrip(b"\n"))
                assert self.ack and (self.ack.screen == 1 or fault)
            else:
                body = bytes.fromhex(line[2:-5].decode())
                assert envelope(b"A", body) == line
                ver, caps, nonce, sid, seq, shaded, _ = struct.unpack("<BBIIIBB", body)
                assert (ver, caps, nonce, sid, seq) == (1, self.features, *self.ack[2:5])
                if self.covered != bool(shaded):
                    self.edges.append((self.ms, shaded))
                self.covered = bool(shaded)


@contextmanager
def board(exe):
    with subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as p:
        b = Board(p)
        b.step()
        assert b.ack.session == 0 and b.lamp == OFF and len(b.reports) == 1
        yield b
        p.stdin.close()
        assert p.wait(timeout=2) == 0


def cue(nonce, session, seq, rgb=GOLD):
    return envelope(b"L", struct.pack("<BIII", 1, nonce, session, seq) + rgb)


def checks(exe):
    with board(exe) as b:
        nonce = b.ack.challenge
        def snap(n, hidden=False):
            return probe.snapshot(nonce, 17, n, 22, hidden)
        def light(n):
            return cue(nonce, 17, n)
        b.step(light(1)+snap(1))  # Before binding, L must be ignored.
        assert b.ack.session == 17 and b.lamp == OFF and any(b.lcd)
        b.step(light(2))
        assert b.lamp == OFF
        b.step(snap(2))
        assert b.lamp == GOLD
        b.step(snap(3))
        assert b.lamp == OFF and any(b.lcd)
        for n, prefix in enumerate((cue(nonce, 18, 4), cue(nonce+1, 17, 5),
                                    light(7), light(7)[:-5]+b"ABCD\n",
                                    light(8)[:20], light(8)), 4):
            b.step(prefix+snap(n))
            assert b.lamp == OFF
        invalid = envelope(b"L", struct.pack("<BIII", 2, nonce, 17, 10) + GOLD)
        b.step(invalid+snap(10))
        assert b.lamp == OFF
        b.step(light(11))
        for _ in range(11):
            b.step()
        b.step(snap(11))
        assert b.lamp == OFF
        packet = light(12)+snap(12)
        for i in range(0, len(packet)-1, 30):
            b.step(packet[i:min(i+30, len(packet)-1)])
            assert b.lamp == OFF
        b.step(packet[-1:])
        assert b.lamp == GOLD
        for raw in [0]*5+[255]*5+[100]*10:
            b.step(raw=raw)
        assert not b.edges
        for raw in [0]*14+[110]*15+[250]*14:
            b.step(raw=raw)
        assert [value for _, value in b.edges] == [1, 0], b.edges
        b.step(light(13)+snap(13, True))
        assert b.lamp == OFF and not any(b.lcd)
        b.step(light(14)+snap(14))
        assert b.lamp == OFF and any(b.lcd)
        b.step(light(15)+snap(15))
        assert b.lamp == GOLD and any(b.lcd)
        for _ in range(139):
            b.step(light(16))
        assert b.lamp == GOLD
        b.step(light(16))
        assert b.lamp == OFF and not any(b.lcd) and b.ack.challenge != nonce
        b.step(light(16)+snap(16))
        assert b.lamp == OFF and not any(b.lcd)
        old = nonce
        nonce = b.ack.challenge
        b.step(snap(0xffffffff))
        b.step(cue(old, 17, 0)+snap(0))
        assert b.lamp == OFF and any(b.lcd)
        b.step(light(1)+snap(1))
        assert b.lamp == GOLD
        print("PASS pre-bind, fragmented L+S, stale/CRC/session/version, no-prefix off, debounce",
              b.edges, "hidden, L-only 1400ms timeout, fresh link, sequence wrap")


def panel_loss(exe):
    with board(exe) as b:
        nonce=b.ack.challenge
        def pair(seq, tick):
            return cue(nonce, 17, seq)+probe.snapshot(nonce, 17, seq, tick)
        while b.ms<460:
            b.step()
        b.step(probe.snapshot(nonce, 17, 1, 0))
        b.step(pair(2, 2))
        while b.ms<1470:
            b.step()
            assert b.lamp == GOLD
        # At probe+1490 ms lose the display during a real changed write.
        # At probe+1500 ms a working panel returns, with no new S.
        b.step(pair(3, 88), fault=True)
        assert b.ack.screen == 2 and b.lamp == OFF
        b.step()
        print("LCD recovery without fresh scene", b.ack, b.lamp.hex())
        assert b.ack.screen == 1 and b.lamp == OFF
        for _ in range(10):
            b.step()
            assert b.lamp == OFF
        b.step(pair(4, 120))
        assert b.lamp == GOLD and any(b.lcd)
        print("PASS panel fault 10 ms before reprobe, no stale light, new cue accepted")


def firefly(exe, out):
    with subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as chip, \
            (out/"palm.tsv").open("w") as log, (out/"palm.bin").open("wb") as film:
        sim=palm.PalmLight(chip)
        print("frame", "key", "session", "sequence", "hand", "covered", "phase", "rgb", "ink",
              sep="\t", file=log)
        for i in range(600):
            key=palm.TOUR.get(i)
            if key:
                sim.control(key)
            ram=sim.step()
            if key or i%10==0:
                for wide in (False, True):
                    terminal(sim, ram, wide, palm.view)
            h=sim.status
            print(i, key or "-", h.session, h.sequence, int(sim.hand), int(sim.covered),
                  sim.phase, sim.rgb.hex(), sum(b.bit_count() for b in ram), sep="\t", file=log)
            film.write(ram)
            assert any(ram) == (not (319<=i<343 or 547<=i<571))
            assert any(sim.rgb) == (62<=i<146 or 270<=i<319 or 415<=i<472)
            if 102<=i<145 or 444<=i<471:
                assert sim.covered and sim.rgb==bytes((9, 3, 1))
        assert sim.phase=="待机" and sim.status.session==2 and sim.status.presses==3
        sim.control("0")
        sim.control("b")
        for i in range(66):
            assert any(sim.step())
        assert any(sim.rgb)
        sim.control("p")
        frozen=[(sim.step(),sim.rgb) for _ in range(30)]
        assert len(set(frozen[1:]))==1
        sim.control("p")
        sim.control("z")
        for _ in range(100):
            assert any(sim.step()) and sim.rgb==OFF
        sim.control("z")
        sim.control("3")
        sim.control("b")
        for _ in range(71):
            assert any(sim.step())
        assert any(sim.rgb)
        sim.control("h")
        assert not any(sim.step()) and sim.rgb==OFF
        sim.control("h")
        for _ in range(50):
            assert any(sim.step()) and sim.rgb==OFF
        chip.stdin.close()
        assert chip.wait(timeout=2)==0
        print("PASS PalmLight 600 frames, cover and release, correct dark frames, three keepers,"
              " pause, sleep, switch, hide while lit, resume dark")


def live(exe, client, out):
    master, slave = pty.openpty()
    try:
        with board(exe) as b, subprocess.Popen([client, os.ttyname(slave)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE) as mac, \
                (out/"light.tsv").open("w") as trace, (out/"light.bin").open("wb") as frames:
            try:
                assert select.select([mac.stdout], [], [], 5)[0]
                assert mac.stdout.readline() == b"PORT waiting\n"
                os.write(master, b.reports[0])
                pending = bytearray()
                states = []
                commands = {300:b"p", 325:b"p", 350:b"h", 395:b"r", 420:b"h", 555:b"l", 590:b"l"}
                print("ms", "adc", "button", "session", "seq", "covered", "rgb", "ink", sep="\t", file=trace)
                start = time.monotonic()
                for i in range(1300):
                    time.sleep(max(0, start+i/100-time.monotonic()))
                    if i in commands:
                        mac.stdin.write(commands[i])
                        mac.stdin.flush()
                    lost = 650 <= i < 850
                    if select.select([master], [], [], 0)[0]:
                        pending.extend(os.read(master, 4096))
                    if lost:
                        pending.clear()
                    chunk = pending[:115]
                    del pending[:115]
                    raw = 0 if 150<=i<154 or 175<=i<245 else 200
                    button = 124<=i<138
                    b.step(chunk, raw, button)
                    for line in b.reports:
                        if lost:
                            continue
                        if line.startswith(b"@A") and i<70:
                            # Bad extension version, no lamp, wrong challenge,
                            # session or sequence. Valid CRC in each case.
                            for offset, mask in [(0, 1), (1, 1), (2, 1), (6, 1), (10, 1)]:
                                payload=bytearray.fromhex(line[2:-5].decode())
                                payload[offset]^=mask
                                os.write(master, envelope(b"A", payload))
                            continue
                        if line.startswith(b"@A") and 1000<=i<1230:
                            continue  # H continues, A expires independently.
                        os.write(master, line)
                    frames.write(b.lcd)
                    ink = sum(x.bit_count() for x in b.lcd)
                    print(10*i, raw, int(button), b.ack.session, b.ack.sequence, int(b.covered),
                          b.lamp.hex(), ink, sep="\t", file=trace)
                    states.append((b.lamp, ink, b.ack.session))
                mac.stdin.write(b"q")
                mac.stdin.flush()
                assert mac.wait(timeout=3) == 0
                log = mac.stdout.read().decode()
                print(log, end="")
                assert log.count("TAP")==1 and log.count("LIGHT 1 1")==1
                assert [value for _, value in b.edges] == [1, 0], b.edges
                for first, last, colour in [(0, 70, OFF), (120, 175, GOLD), (205, 245, EMBER),
                        (270, 350, GOLD), (370, 420, OFF), (500, 555, GOLD), (575, 590, OFF),
                        (610, 650, GOLD), (800, 850, OFF), (980, 1050, GOLD),
                        (1150, 1230, OFF), (1290, 1300, GOLD)]:
                    assert all(row[0]==colour for row in states[first:last]), (first, last)
                assert all(ink for _,ink,_ in states[20:350]+states[450:650]+states[980:])
                assert not any(ink for _,ink,_ in states[370:420]+states[800:850])
                assert states[200][2] and states[980][2] and states[200][2]!=states[980][2]
                print("PASS 1300 steps, 10ms PTY, Mac and firmware, bad/missing A, held key,"
                      " cover/release, pause, hide, roster change, nil colour, unplug/reconnect")
            finally:
                if mac.poll() is None:
                    mac.terminate()
    finally:
        os.close(master)
        os.close(slave)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit("Use Tests/check.sh without Python optimization")
    output=Path(sys.argv[1]).resolve()
    checks(output/"light-board")
    panel_loss(output/"light-board")
    firefly(output/"light-board", output)
    live(output/"light-board", output/"light-port", output)
