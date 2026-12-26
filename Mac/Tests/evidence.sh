#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
work="$1"
out="${RESULTS:-$PWD/Review/过程/三人离屏}"
mkdir -p "$out/透明帧"
# Preserve the exact 2x premultiplied BGRA render, including the invisible margin.
for pair in cards:100 cards:124 cards:142 cards:1199 cards:1209 lift:248 lift:260 lift:265 lift:304 lift:369 away:180 away:355 away:447 away:840 break:380; do
    clip="${pair%:*}"
    n="${pair#*:}"
    ffmpeg -y -v error -nostdin -i "$work/$clip.mkv" -vf "select=eq(n\\,$n)" -fps_mode vfr -frames:v 1 -pix_fmt rgba "$out/透明帧/$clip-$n.png"
done
# The short cut uses one background at a time. No retiming, interpolation or camera motion.
alpha="$(python3 Tests/alpha.py)"
ffmpeg -nostdin -v error -y -i "$work/cards.mkv" -i "$work/away.mkv" -i "$work/lift.mkv" \
-filter_complex_threads 3 -filter_complex "
[0:v]${alpha}trim=start_frame=0:end_frame=290,setpts=PTS-STARTPTS,crop=612:312:232:92[a];
[1:v]${alpha}trim=start_frame=86:end_frame=494,setpts=PTS-STARTPTS,crop=844:312:0:92[b];
[2:v]${alpha}trim=start_frame=48:end_frame=570,setpts=PTS-STARTPTS,crop=612:404:232:0[c];
color=c=0x272D45:s=924x446:r=60[bg0];
color=c=0xFAEFD9:s=924x446:r=60[bg1];
color=c=0x272D45:s=924x446:r=60[bg2];
[bg0][a]overlay=x=156:y=18:shortest=1:alpha=premultiplied:format=rgb[p];
[bg1][b]overlay=x=40:y=18:shortest=1:alpha=premultiplied:format=rgb[q];
[bg2][c]overlay=x=156:y=26:shortest=1:alpha=premultiplied:format=rgb[r];
[p][q][r]concat=n=3:v=1:a=0,scale=1386:670:flags=lanczos,format=yuv420p[video]" -map '[video]' -threads 3 -c:v libx264 -crf 14 -preset fast -movflags +faststart "$out/三人预览.mp4"
