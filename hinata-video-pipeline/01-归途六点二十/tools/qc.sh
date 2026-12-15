#!/usr/bin/env bash
# 用法: ./tools/qc.sh out/S01_take01.mp4
# 产出: qc/S01_take01/f01.png..f05.png (0/25/50/75/95%) + sheet.png 联系表 + info.txt
set -euo pipefail
src="${1:?usage: qc.sh <mp4>}"
name="$(basename "${src%.*}")"
dst="qc/$name"
mkdir -p "$dst"
ffprobe -v error -show_entries stream=width,height,r_frame_rate,nb_frames,codec_name \
  -of default=nw=1 "$src" > "$dst/info.txt"
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$src")
for p in 0 25 50 75 95; do
  t=$(python3 -c "print(f'{$dur*$p/100:.3f}')")
  ffmpeg -y -v error -ss "$t" -i "$src" -frames:v 1 "$dst/f$(printf %02d $((p/25+1))).png"
done
ffmpeg -y -v error -i "$dst/f%02d.png" -filter_complex \
  "tile=5x1:padding=8:color=white" -frames:v 1 "$dst/sheet.png"
echo "OK -> $dst/sheet.png"; cat "$dst/info.txt"
