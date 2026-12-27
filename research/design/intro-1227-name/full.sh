#!/bin/bash
# full.sh phone|wide : the last four pieces of the film (pictures 340-611) with the name, one after the other
cd /tmp/claude-0/s/145010101760/scratchpad/name; K=$1; if [ $K = phone ]; then W=1206; H=2622; else W=3840; H=2400; fi
for s in 5 6 7 8; do [ -s n-$K-$s.mkv ] && continue
  ffmpeg -v error -i ../film1/master/$K-$s.mkv -f rawvideo -pix_fmt yuv444p10le - | ./name ../film1/pk inter5.sdf $W $H $((s*68)) 68 2>>full-$K.log | ffmpeg -v error -y -f rawvideo -pix_fmt yuv444p10le -s ${W}x$H -r 60 -i - -c:v libx264 -preset ultrafast -crf 4 -pix_fmt yuv444p10le -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv t-$K-$s.mkv && mv t-$K-$s.mkv n-$K-$s.mkv && echo "$K $s done $(date +%T)"
done
