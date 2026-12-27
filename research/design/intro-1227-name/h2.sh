#!/bin/bash
# h2.sh phone|wide rate scale : the copy for browsers without HEVC, two passes
cd /tmp/claude-0/s/145010101760/scratchpad/name; K=$1; F="[0:v]fps=60,setpts=N/60/TB,format=yuv444p10le[a];[1:v]setpts=N/60/TB,format=yuv444p10le[b];[a][b]concat=n=2:v=1,$3[v]"; I="-f concat -safe 0 -i $K-a.txt -f concat -safe 0 -i $K-b.txt"
V="-c:v libx264 -preset medium -b:v $2 -maxrate 60M -bufsize 60M -pix_fmt yuv420p -profile:v high -level 5.2 -g 60 -x264-params aq-mode=3:chroma-qp-offset=-5"
ffmpeg -y -v error $I -filter_complex "$F" -map '[v]' -r 60 -t 10.2 $V -pass 1 -passlogfile p-$K -an -f null /dev/null && ffmpeg -y -v error $I -i ../film1/master/song10.m4a -filter_complex "$F" -map '[v]' -map 2:a -r 60 -t 10.2 $V -pass 2 -passlogfile p-$K -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -c:a copy -movflags +faststart o-$K-h264b.mp4 && ls -la o-$K-h264b.mp4
