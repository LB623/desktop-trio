"""Render the LCD readback. Headings and button indicators stay outside its bezel."""
import csv
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

work = Path(sys.argv[1])
ram = (work / "lcd.bin").read_bytes()
with (work / "lcd.csv").open() as data:
    rows = [{k: int(v) for k, v in line.items()} for line in csv.DictReader(data)]
assert len(ram) == len(rows)*512
font = "/System/Library/Fonts/STHeiti Medium.ttc"
big, mid, small, label = [ImageFont.truetype(font, n) for n in (46, 28, 23, 20)]
paper, gray, yellow = "#FFF2CB", "#B2C2D5", "#FFCB54"
lcd = "#C2DFA7"
blank = Image.new("RGB", (1280, 720), "#151B2D")
frame = ImageDraw.Draw(blank)
frame.rounded_rectangle((64, 182, 1215, 520), 24, "#0B1221")
frame.rounded_rectangle((64, 174, 1215, 512), 24, "#384762", "#4A5E76", 3)
frame.rounded_rectangle((116, 203, 1163, 482), 12, "#0E1729")
for x in (90, 1190):
    for y in (202, 482):
        frame.ellipse((x-7, y-7, x+7, y+7), "#172338")
        frame.line((x-3, y+3, x+3, y-3), "#8B9CB3", 2)
frame.text((74, 50), "口袋工地   /   小屏联调", font=small, anchor="lm", fill=yellow)
frame.text((1206, 50), "ESP32   ·   ST7567A   ·   离屏模拟", font=small, anchor="rm", fill=gray)
frame.text((1206, 117), "128 × 32   /   8 倍放大", font=label, anchor="rm", fill=gray)


def render(i, state):
    data = ram[i*512:(i+1)*512]
    show = state["poses"] > 0
    finished = state["hidden"] == 2 and not any(data)
    if finished:
        title = "03   表演结束，屏幕自动清空"
        hint = "等两秒，再从 Mac 菜单连接这块屏。"
    elif show or state["hidden"]:
        title = "02   四位工友，六秒钟轮流亮相"
        hint = "按一下外接键，终端应报一次。长按只记一次。"
    else:
        title = "01   先看四角和 USB 字样"
        hint = "刚通电时，按住外接键，整屏反色。"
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
    d.text((1205, 579), "× " + str(state["clicks"]) if show else "自检",
           font=small, fill=paper if show else gray, anchor="rm")
    d.line((74, 630, 1206, 630), "#35415B", 3)
    d.line((74, 630, 74+1132*i//(len(rows)-1), 630), yellow, 3)
    d.text((74, 672), "虚拟串口   /   115200   /   画面取自模拟屏幕显存", font=label, fill=gray, anchor="lm")
    d.text((1205, 672), f'画面帧数  {state["poses"]:03}       回执序号  {state["ack"]:03}',
           font=label, fill=gray, anchor="rm")
    return picture.tobytes()


target = work / "小屏联调.mp4"
cmd = ["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
       "-s", "1280x720", "-r", "25", "-i", "-", "-an", "-filter_complex_threads", "2",
       "-filter_complex", "[0:v]format=yuv420p,split[main][half];[half]setpts=2*N,fps=25:round=up[slow]"]
for key, path in (("main", target), ("slow", work / "半速.mp4")):
    cmd += ["-map", f"[{key}]", "-c:v", "libx264", "-crf", "12", "-preset", "fast",
            "-threads", "2", "-movflags", "+faststart", path]
with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
    for i, row in enumerate(rows):
        proc.stdin.write(render(i, row))
    proc.stdin.close()
    assert proc.wait() == 0
for path, count in ((target, len(rows)), (work / "半速.mp4", len(rows)*2)):
    frames = subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                                      "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", path])
    assert int(frames) == count
    print("PASS", path.name, count, "frames")
