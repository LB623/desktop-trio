"""Run the actual six-second probe and Arduino loop through one private PTY."""
from pathlib import Path
import csv
import os
import select
import subprocess
import sys
import time

from ProbeChecks import Board, probe


def capture(exe, out):
    screens, rows = [], []
    visible = hidden = replies = acknowledgements = clicks = 0
    pending = b""
    with Board() as mac, subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as chip:
        start = time.monotonic()
        for t in range(1040):
            # 10 ms per loop and up to 115 bytes per direction at 115200 8N1.
            # Hold the USB test card for 2.5 s before connecting the probe.
            wait = start + t / 100 - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            down = 105 <= t < 179 or 340 <= t < 406 or 615 <= t < 648
            data = b""
            if select.select([mac.master], [], [], 0)[0]:
                data = os.read(mac.master, 115)
            pending += data
            while b"\n" in pending:
                line, pending = pending.split(b"\n", 1)
                packet = bytes.fromhex(line[2:-4].decode())
                assert line.startswith(b"@S") and len(packet) in (30, 70)
                if packet[18] == 1:
                    hidden += 1
                else:
                    visible += 1
            chip.stdin.write(bytes((down, len(data))) + data)
            chip.stdin.flush()
            length = chip.stdout.read(1)[0]
            if length:
                reply = chip.stdout.read(length)
                h = probe.heartbeat(reply.rstrip(b"\n"))
                assert h and h.screen == 1
                replies += 1
                if t >= 250:
                    if mac.process.poll() is None:
                        mac.put(reply)
                    if h.session:
                        assert h.sequence >= acknowledgements and clicks <= h.presses <= clicks + 1
                        acknowledgements, clicks = h.sequence, h.presses
            ram = chip.stdout.read(512)
            assert len(ram) == 512
            if t % 4 == 0:
                screens.append(ram)
                rows.append((t, int(down), clicks, acknowledgements, visible, hidden))
        chip.stdin.close()
        assert chip.wait(timeout=2) == 0 and not pending
        result, _ = mac.process.communicate(timeout=3)
        message = result.decode()
        assert mac.process.returncode == 0 and message.count("外接键按下一次") == 2, message
        assert "主板已接收测试画面" in message and "已接收清屏请求" in message
        assert "@H" not in message and "@S" not in message
    assert 135 <= visible <= 150 and hidden == 2 and clicks == 2 and acknowledgements == visible + 2
    assert len(screens) == 260
    assert screens[0] == screens[25] == screens[56] and screens[0][0] == 0x3f
    inverse = bytes(c ^ 255 for c in screens[0])
    assert inverse not in screens[:45] and screens[49] == inverse
    assert all(map(any, screens[68:210])) and not any(map(any, screens[220:]))
    assert len(set(screens[68:210])) >= 70
    (out / "lcd.bin").write_bytes(b"".join(screens))
    with (out / "lcd.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(("tick10", "key", "clicks", "ack", "poses", "hidden"))
        writer.writerows(rows)
    print(message.strip())
    print("PASS", len(screens), "frames,", len(set(screens)), "LCD states,", visible, "poses,", hidden,
          "hidden,", clicks, "presses,", replies, "heartbeats, final ACK", acknowledgements)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    capture(Path(sys.argv[1]), Path(sys.argv[2]))
