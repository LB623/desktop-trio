"""Build the two LCD review films from controller RAM, with no pixels over the LCD."""
import csv
from functools import lru_cache
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

work = Path(sys.argv[1])
with (work / "origin/friends.csv").open() as stream:
    mac = list(csv.DictReader(stream))
with (work / "lcd.csv").open() as stream:
    rows = [{k: int(v) for k, v in r.items()} for r in csv.DictReader(stream)]
ram = (work / "lcd.bin").read_bytes()
assert len(mac) == 3960 and len(rows) == 1650 and len(ram) == len(rows)*512
assert all(int(m["frame"]) == i for i, m in enumerate(mac))


def screen(i):
    return ram[i*512:(i+1)*512]


for i, r in enumerate(rows):
    assert r["tick"] == i and r["source"] == i*12//5
    assert bool(r["bytes"]) == (mac[r["source"]]["signal"] == "true")
    if r["bytes"]:
        assert r["sequence"] == 1+r["source"]
        assert r["rxMS"]-r["sendMS"] == (r["bytes"]*10000+115199)//115200
    assert r["changedMS"] <= r["paintMS"] <= r["readMS"]
    assert (r["shownSource"] < 0) == (not any(screen(i)))
    if r["shownSource"] >= 0:
        assert r["paused"] == (mac[r["shownSource"]]["flags"] == "pause")

paused = [i for i, r in enumerate(rows) if r["paused"]]
assert len(paused) == 43 and len({screen(i) for i in paused}) == 1
blank = [i for i, r in enumerate(rows) if not r["ink"]]
assert blank == list(range(blank[0], blank[-1]+1))
loss, back = rows[blank[0]], rows[blank[-1]+1]
assert loss["changedMS"]-loss["rxMS"] == 1400
assert back["changedMS"] == back["rxMS"] and back["shownSource"] == back["source"]
assert mac[back["shownSource"]]["moves"] == "cheer"
print("PASS", len(rows), "readbacks,", len(paused), "frozen, last packet", loss["rxMS"],
      "clear", loss["changedMS"], "rejoin", back["rxMS"], "ms, pose", mac[back["source"]]["samples"])

# Cut on the pose seen by the display. The most recently delivered serial
# packet sometimes belongs to the next take. Keep the entire interruption.
takes = ["hello", "berry", "bubble", "cart", "solo", "link", "pillow"]
names = ["初次见面", "奶糖", "泡泡", "小车出场", "小满", "断线重连", "全员午睡"]
timeline = []
with (work / "preview.csv").open("w") as mapping, (work / "cuts.csv").open("w") as cuts:
    trace, cut = csv.writer(mapping), csv.writer(cuts)
    trace.writerow(["output", "take", "n", *rows[0]])
    cut.writerow(["take", "start", "end", "tickStart", "tickEnd", "sendFirst", "sendLast",
                  "shownFirst", "shownLast"])
    for take in takes:
        ranges = [(0, 540), (750, 936)] if take == "solo" else [(0, 3960)]
        for a, b in ranges:
            first = len(timeline)
            for i, r in enumerate(rows):
                # The source clock keeps running while the screen is empty.
                frame = mac[r["shownSource"] if r["bytes"] else r["source"]]
                n = int(frame["n"])
                if frame["take"] == take and a <= n < b:
                    trace.writerow([len(timeline), take, n, *r.values()])
                    timeline.append((i, take, n))
            left, right = timeline[first][0], timeline[-1][0]
            assert len(timeline)-first == right-left+1
            cut.writerow([take, first, len(timeline)-1, left, right, rows[left]["source"],
                          rows[right]["source"], rows[left]["shownSource"], rows[right]["shownSource"]])
assert 36*25 <= len(timeline) <= 50*25
assert [i for i, _, _ in timeline if not rows[i]["ink"]] == blank


def caption(r, take, n):
    if take == "hello":
        return "轻点一下，打个招呼", "先点左边的垂耳兔奶糖，再点右边的小海豹泡泡。"
    if take == "berry":
        return "奶糖的草莓跳跳糖", "双击奶糖。一个喷嚏，草莓夹从一只耳朵蹦到另一只。"
    if take == "bubble":
        return "泡泡顶出一颗星", "双击泡泡，看它一拍双鳍，把气泡变成海星。"
    if take == "cart":
        return "阿溜推车，谁搭便车？", "选「小车出场」，再让小满、奶糖和泡泡各显身手。"
    if take == "solo":
        if n < 381:
            return "小满一个人也能打盹", "给小满换上夜班装，在她的菜单里选「睡一会儿」。"
        if r["paused"]:
            return "暂停，呼噜也停了", "选「暂停」，小满停在这一帧。"
        if n < 800:
            return "继续午睡", "选「继续」恢复动作。这里略去约 3.5 秒午睡。"
        return "该起床啦", "选「叫醒小满」，看她抬头眨眨眼。"
    if take == "link":
        if n < 122:
            return "奶糖也睡着了", "接下来只中断通信，模拟主板仍在运行。"
        if not r["bytes"]:
            return "失联 1.4 秒后自动清屏", "这时在 Mac 上点醒奶糖，再双击它。"
        return "重新连上，正好赶上草莓跳", "小屏直接接上奶糖正在做的动作。"
    return "这回大家一起睡", "选「全员午睡」。工友们先打盹，泡泡和奶糖也慢慢合上眼。"


paper, muted, gold = "#FFF3D8", "#BDCBDA", "#FFC85B"
green, shade = "#90E5BF", "#34445D"
font = "/System/Library/Fonts/STHeiti Medium.ttc"
big, body, small, label = [ImageFont.truetype(font, n) for n in (48, 30, 24, 22)]
base = Image.new("RGB", (1280, 720), "#151C2E")
d = ImageDraw.Draw(base)
d.text((74, 48), "口袋工地   /   奶糖和泡泡", font=small, fill=gold, anchor="lm")
d.text((1206, 48), "ESP32 模拟显存   ·   128 × 32   ·   放大 8 倍", font=small, fill=muted, anchor="rm")
d.rounded_rectangle((64, 183, 1215, 520), 24, "#0B1221")
d.rounded_rectangle((64, 174, 1215, 513), 24, "#384861", "#52647C", 3)
d.rounded_rectangle((116, 204, 1163, 483), 12, "#0D1727")
for x in (90, 1190):
    for y in (202, 484):
        d.ellipse((x-7, y-7, x+7, y+7), "#172338")
        d.line((x-3, y+3, x+3, y-3), "#8B9CB3", 2)


@lru_cache(maxsize=12)
def card(title, hint, take):
    page = base.copy()
    draw = ImageDraw.Draw(page)
    assert draw.textlength(title, font=big) < 848 and draw.textlength(hint, font=body) < 1120
    draw.text((74, 115), title, font=big, fill=paper, anchor="lm", stroke_width=1)
    draw.text((74, 575), hint, font=body, fill=paper, anchor="lm")
    for j, name in enumerate(names):
        x = 74+164*j
        draw.line((x, 630, x+148, 630), shade, 4)
        draw.text((x+74, 671), name, font=label, fill=gold if takes[j] == take else muted, anchor="mm")
    return page


def pixels(i):
    data = screen(i)
    return bytes((data[128*(y//8)+x]>>(y%8))&1 for y in range(32) for x in range(128))


def picture(i, take, n, elapsed, duration):
    r = rows[i]
    page = card(*caption(r, take, n), take).copy()
    draw = ImageDraw.Draw(page)
    text, color = "通信正常", green
    if r["paused"]:
        text, color = "已暂停", gold
    elif not r["ink"]:
        text, color = "已清屏", muted
    elif not r["bytes"]:
        remaining = 1400-(r["readMS"]-r["rxMS"])
        text, color = f"距清屏 {remaining/1000:.2f} 秒", gold
    elif take == "link" and r["session"] == 29:
        text = "已重连"
    x = 1206-draw.textlength(text, font=small)
    draw.ellipse((x-25, 109, x-13, 121), fill=color)
    draw.text((1206, 115), text, font=small, fill=color, anchor="rm")
    x = 74+164*takes.index(take)
    draw.line((x, 630, x+148*elapsed//duration, 630), gold, 4)
    lcd = Image.frombytes("P", (128, 32), pixels(i))
    lcd.putpalette([194, 223, 167, 21, 44, 40])
    page.paste(lcd.resize((1024, 256), Image.Resampling.NEAREST), (128, 216))
    return page


normal, slow = work / "奶糖和泡泡.mp4", work / "半速.mp4"
cmd = ["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
       "-s", "1280x720", "-r", "25", "-i", "-", "-an", "-filter_complex_threads", "1",
       "-filter_complex", "[0:v]format=yuv420p,split[main][half];[half]setpts=2*N,fps=25:round=up[slow]"]
for key, path in (("main", normal), ("slow", slow)):
    cmd += ["-map", f"[{key}]", "-c:v", "libx264", "-crf", "12", "-preset", "veryfast",
            "-threads", "1", "-movflags", "+faststart", path]
with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
    for take in takes:
        clip = [item for item in timeline if item[1] == take]
        for t, item in enumerate(clip):
            proc.stdin.write(picture(*item, t+1, len(clip)).tobytes())
    proc.stdin.close()
    assert proc.wait() == 0

# Both films must decode to exactly the same controller bit at every pixel,
# including the dropped connection, all hold frames and both end frames.
threshold = bytes(int(i < 120) for i in range(256))
for path, repeat in ((normal, 1), (slow, 2)):
    grid = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "1",
        "-i", path, "-filter_threads", "1", "-vf", "crop=1024:256:128:216:exact=1,scale=128:32:flags=neighbor",
        "-f", "rawvideo", "-pix_fmt", "gray", "-"])
    assert len(grid) == len(timeline)*4096*repeat
    for j in range(len(timeline)*repeat):
        assert grid[j*4096:(j+1)*4096].translate(threshold) == pixels(timeline[j//repeat][0]), (path, j)
    print("PASS", path.name, len(timeline)*repeat, "frames,", len(grid), "LCD pixels")
