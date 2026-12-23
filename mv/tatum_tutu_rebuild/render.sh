#!/usr/bin/env bash
# 双进程逐帧渲染 → H.264 → 合入原片音轨（音频直接拷贝）
set -euo pipefail; ulimit -v 14000000; cd "$(dirname "$0")"; mkdir -p out
FF=${FFMPEG:-ffmpeg}; N=3450; MID=1725
enc() { node --max-old-space-size=600 src/render.js range "$1" "$2" | "$FF" -y -loglevel error -f rawvideo -pix_fmt rgba -s 1920x1080 -r 30 -i - -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset medium -crf 17 -profile:v high -g 60 -x264-params colorprim=bt709:transfer=bt709:colormatrix=bt709 -threads 1 "$3"; }
enc 0 $MID out/p0.mp4 & A=$!; enc $MID $N out/p1.mp4 & B=$!; wait $A; wait $B
printf "file 'p0.mp4'\nfile 'p1.mp4'\n" > out/list.txt
X="-c:v libx264 -preset medium -profile:v high -b:v 6300k -maxrate 14M -bufsize 20M -g 60 -aq-mode 3 -x264-params colorprim=bt709:transfer=bt709:colormatrix=bt709 -pix_fmt yuv420p"
# 两遍编码：约 90 MB，码率约为原片两倍，低于网盘单文件上限
"$FF" -y -loglevel error -f concat -safe 0 -i out/list.txt $X -pass 1 -passlogfile out/x -an -f null /dev/null
"$FF" -y -loglevel error -f concat -safe 0 -i out/list.txt -i assets/original.mp4 -map 0:v -map 1:a $X -pass 2 -passlogfile out/x -c:a copy -movflags +faststart out/tatum_tutu_rebuild_v1.mp4
ls -l out/tatum_tutu_rebuild_v1.mp4; echo DONE
