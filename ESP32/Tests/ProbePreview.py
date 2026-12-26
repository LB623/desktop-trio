"""Render the LCD readback. Headings and button indicators stay outside its bezel."""
import csv
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

work = Path(sys.argv[1])
ram = (work / "lcd.bin").read_bytes()
with (work / "lcd.csv").open() as data:
    rows = [{k: v if k == "phase" else int(v) for k, v in line.items()} for line in csv.DictReader(data)]
assert len(ram) == len(rows)*512
standalone = "phase" in rows[0]
if standalone:
    assert all(r["frame"]==i and r["ms"]==i*40 for i, r in enumerate(rows))
    assert len(rows)==525 and all(r["phase"]=="play" for r in rows[77:287])
    assert not any(ram[445*512:])
    print("PASS 210 frames before pairing,", len(set(ram[i*512:(i+1)*512] for i in range(77,287))), "LCD states")
font = "/System/Library/Fonts/STHeiti Medium.ttc"
big, mid, small, label = [ImageFont.truetype(font, n) for n in (46, 28, 23, 20)]
paper, gray, yellow = "#FFF2CB", "#B2C2D5", "#FFCB54"
lcd = "#C2DFA7"
intro = 0 if standalone else 200
if intro:
    log = (work / "find.txt").read_text().splitlines()
    mono = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 30)


def discover(i):
    picture = Image.new("RGB", (1280, 720), "#151B2D")
    d = ImageDraw.Draw(picture)
    d.text((74, 50), "口袋工地   /   插板前后", font=small, anchor="lm", fill=yellow)
    d.text((1206, 50), "模拟设备名   ·   未连接实物", font=small, anchor="rm", fill=gray)
    title = "先运行命令，再只接主板" if i < 63 else "认出新增的那一行"
    d.text((74, 116), title, font=big, fill=paper, stroke_width=1, anchor="lm")
    d.rounded_rectangle((64, 174, 1215, 512), 18, "#0B1221", "#384762", 3)
    d.text((104, 233), "$ python3.11 tools/probe.py --find", font=mono, fill=paper, anchor="lm")
    for j, line in enumerate(log[:2] if i < 63 else log):
        d.text((104, 304+50*j), line, font=mono if j == 3 else mid,
               fill=gray if j < 2 else lcd, anchor="lm")
    if i < 63:
        hint = "在源码的 ESP32 目录运行。看到提示后，插入 USB 数据线。"
    elif i < 132:
        hint = "这里只列候选，不会打开串口。多个候选时请核对，别逐个试。"
    else:
        hint = "下一段演示已核对板型、刷好固件、断电接屏后重新上电的效果。"
    d.text((74, 578), hint, font=mid, fill=paper, anchor="lm")
    d.line((74, 630, 1206, 630), "#35415B", 3)
    d.line((74, 630, 74+1132*i//(intro+len(rows)-1), 630), yellow, 3)
    d.text((74, 672), "候选端口无法确认板型和屏幕型号", font=label, fill=gray, anchor="lm")
    d.text((1206, 672), "只读设备列表", font=label, fill=gray, anchor="rm")
    return picture.tobytes()


blank = Image.new("RGB", (1280, 720), "#151B2D")
frame = ImageDraw.Draw(blank)
frame.rounded_rectangle((64, 182, 1215, 520), 24, "#0B1221")
frame.rounded_rectangle((64, 174, 1215, 512), 24, "#384762", "#4A5E76", 3)
frame.rounded_rectangle((116, 203, 1163, 482), 12, "#0E1729")
for x in (90, 1190):
    for y in (202, 482):
        frame.ellipse((x-7, y-7, x+7, y+7), "#172338")
        frame.line((x-3, y+3, x+3, y-3), "#8B9CB3", 2)
frame.text((74, 50), "口袋工地   /   小满的彩蛋" if standalone else "口袋工地   /   小屏联调", font=small, anchor="lm", fill=yellow)
frame.text((1206, 50), "ESP32   ·   ST7567A   ·   离屏模拟", font=small, anchor="rm", fill=gray)
frame.text((1206, 117), "128 × 32   /   8 倍放大", font=label, anchor="rm", fill=gray)


def captions(i, state, data):
    if standalone:
        for end, title, hint in [
            (77, "短按试屏，长按开演", "短按松手后反色。再按住 1.2 秒，等进度条走满。"),
            (151, "小满放出一只萤火虫", "还没连接 Mac，板子自己就能演。"),
            (241, "老焦的帽子里孵出了谁？", "看看小鸟的胡子，再看看它藏的牌。"),
            (317, "小鸟飞回去了", "一场 8.4 秒。按住不松手，也只演一遍。"),
            (392, "再来一场，这次中途连上 Mac", "接到 Mac 的画面，大力就接手了。"),
            (445, "收工，再开工", "收工时清屏，重新开工时显示当前动作。"),
            (525, "断开后，画面安静下来", "失联 1.4 秒后清屏。再按按钮也不会擅自重播。"),
        ]:
            if i < end:
                return title, hint
    if state["hidden"] == 2 and not any(data):
        title = "03   表演结束，屏幕自动清空"
        hint = "等两秒，再从 Mac 菜单连接这块屏。"
    elif state["poses"] or state["hidden"]:
        title = "02   手动点播，四位工友轮流亮相"
        hint = "按一下外接键，终端应报一次。长按只记一次。"
    else:
        title = "01   先看四角和 USB 字样"
        hint = "刚通电时，短按外接键。松开后，整屏短暂反色。"
    return title, hint


def render(i, state):
    data = ram[i*512:(i+1)*512]
    title, hint = captions(i, state, data)
    picture = blank.copy()
    d = ImageDraw.Draw(picture)
    d.text((74, 116), title, font=big, fill=paper, stroke_width=1, anchor="lm")
    screen = Image.new("RGB", (128, 32), lcd)
    for col, bits in enumerate(data):
        for bit in range(8):
            if bits & (1 << bit):
                screen.putpixel((col%128, col//128*8+bit), (22, 62, 58))
    picture.paste(screen.resize((1024, 256), Image.Resampling.NEAREST), (128, 215))
    d.text((75, 578), hint, font=mid, fill=paper, anchor="lm")
    down = state["key"] == 1
    d.ellipse((979, 558, 1021, 600), "#0B1221")
    y = 579 if down else 572
    d.ellipse((982, y-18, 1018, y+18), yellow if down else "#6A7990")
    d.text((1044, 579), "按住" if down else "松开", font=small, fill=yellow if down else gray, anchor="lm")
    if standalone:
        stage = "脱机" if i < 370 else "联机" if i < 445 else "失联"
        hint = "主板独立演出   /   模拟按键与串口   /   画面取自液晶屏显存模拟"
        count = f'{state["ms"]/1000:.2f} 秒      25 帧 / 秒'
    else:
        stage = "× " + str(state["clicks"]) if state["poses"] else "自检"
        hint = "另运行 python3.11 tools/probe.py --demo 指定端口，主动发送测试画面"
        count = f'画面帧数  {state["poses"]:03}       回执序号  {state["ack"]:03}'
    d.text((1205, 579), stage, font=small, fill=paper, anchor="rm")
    d.line((74, 630, 1206, 630), "#35415B", 3)
    d.line((74, 630, 74+1132*(intro+i)//(intro+len(rows)-1), 630), yellow, 3)
    d.text((74, 672), hint, font=label, fill=gray, anchor="lm")
    d.text((1205, 672), count, font=label, fill=gray, anchor="rm")
    return picture.tobytes()


target = work / ("小满的彩蛋.mp4" if standalone else "插板前后.mp4")
cmd = ["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
       "-s", "1280x720", "-r", "25", "-i", "-", "-an", "-filter_complex_threads", "2",
       "-filter_complex", "[0:v]format=yuv420p,split[main][half];[half]setpts=2*N,fps=25:round=up[slow]"]
for key, path in (("main", target), ("slow", work / "半速.mp4")):
    cmd += ["-map", f"[{key}]", "-c:v", "libx264", "-crf", "12", "-preset", "fast",
            "-threads", "2", "-movflags", "+faststart", path]
with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
    for i in range(intro):
        proc.stdin.write(discover(i))
    for i, row in enumerate(rows):
        proc.stdin.write(render(i, row))
    proc.stdin.close()
    assert proc.wait() == 0
for path, scale in ((target, 1), (work / "半速.mp4", 2)):
    count = len(rows)*scale
    frames = subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                                      "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", path])
    assert int(frames) == count+intro*scale
    grid = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", path,
        "-vf", f"trim=start_frame={intro*scale},crop=1024:256:128:215:exact=1,scale=128:32:flags=neighbor",
        "-f", "rawvideo", "-pix_fmt", "gray", "-"])
    assert len(grid)==128*32*count
    threshold = bytes(int(i<120) for i in range(256))
    for i in range(count):
        pixels = grid[i*4096:(i+1)*4096].translate(threshold)
        data = ram[i//scale*512:(i//scale+1)*512]
        expected = bytes((data[128*(y//8)+x]>>(y%8))&1 for y in range(32) for x in range(128))
        assert pixels == expected, (path, i)
    print("PASS", path.name, int(frames), "frames,", len(grid), "LCD pixels")
