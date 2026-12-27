#!/bin/bash
# enc.sh phone|wide hevc|h264
cd /tmp/claude-0/s/145010101760/scratchpad/name; M=../film1/master; K=$1; C=$2
for s in 0 1 2 3 4; do echo "file '$PWD/$M/$K-$s.mkv'"; done > $K-a.txt; for s in 5 6 7 8; do echo "file '$PWD/n-$K-$s.mkv'"; done > $K-b.txt
T="-color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv"; if [ $K = phone ]; then Z=null; HS=crf; else Z="scale=3456:2160:flags=lanczos"; fi
if [ $C = h264 ] && [ $K = wide ]; then Z="scale=2880:1800:flags=lanczos"; fi
if [ $C = hevc ]; then
  if [ $K = phone ]; then V="-c:v libx265 -preset slow -crf 18.5 -x265-params aq-mode=3:aq-strength=1.0:vbv-maxrate=45000:vbv-bufsize=45000:keyint=60:log-level=error"; else V="-c:v libx265 -preset medium -crf 17.5 -x265-params aq-mode=3:aq-strength=0.9:no-sao=1:deblock=-2,-2:psy-rd=2.6:psy-rdoq=2.0:rd=4:vbv-maxrate=60000:vbv-bufsize=60000:keyint=60:level-idc=5.1:high-tier=1:log-level=error"; fi
  V="$V -pix_fmt yuv420p10le -profile:v main10 -tag:v hvc1"
else V="-c:v libx264 -preset slow -crf ${CRF:-17} -maxrate 60M -bufsize 60M -pix_fmt yuv420p -profile:v high -level 5.2 -g 60 -x264-params aq-mode=3:chroma-qp-offset=-5"; fi
ffmpeg -y -v error -f concat -safe 0 -i $K-a.txt -f concat -safe 0 -i $K-b.txt -i $M/song10.m4a -filter_complex "[0:v]fps=60,setpts=N/60/TB,format=yuv444p10le[a];[1:v]setpts=N/60/TB,format=yuv444p10le[b];[a][b]concat=n=2:v=1,$Z[v]" -map '[v]' -map 2:a -r 60 -t 10.2 $V $T -c:a copy -movflags +faststart o-$K-$C.mp4 && ls -la o-$K-$C.mp4
