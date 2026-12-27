#!/bin/bash
# The opening film at full size. Stop it whenever you like: the same line goes on where it was.
#   one machine:    bash tools/films/street/final.sh 0 1
#   two machines:   bash tools/films/street/final.sh 0 2    and    bash tools/films/street/final.sh 1 2
#   put together:   bash tools/films/street/final.sh join 2       (all part files in OUT)
# SIZE=804x1748 (phone; computer: SIZE=1920x1000 NAME=opening-wide)  SPP=64  FPS=24  OUT=<folder>
set -e
cd "$(dirname "$0")"; SIZE=${SIZE:-804x1748}; SPP=${SPP:-64}; FPS=${FPS:-24}; NAME=${NAME:-opening}; OUT=${OUT:-../../../research/design/agency-1226/shots/film}; W=${SIZE%x*}; H=${SIZE#*x}; F=${FRAMES:-$HOME/street-frames}/$NAME-$SIZE; mkdir -p "$F" "$OUT"; bash setup.sh
P="$HOME/bl/bin/python"; N=$((7 * FPS))
if [ "$1" = join ]; then
  for i in $(seq 0 $(($2 - 1))); do mkdir -p "$F/p$i"; ffmpeg -v error -y -i "$OUT/$NAME-part$i-of$2.mkv" "$F/p$i/%04d.png"; n=$i; for f in "$F/p$i"/*.png; do mv "$f" "$F/$(printf %04d $n).png"; n=$((n + $2)); done; done
else
  bash run.sh opening.py film "$F" $W $H $SPP $FPS $1 $2
  for n in $(seq $1 $2 $((N - 1))); do [ -f "$F/$(printf %04d $n).png" ] || { echo "picture $n is missing: run the same line again"; exit 1; }; done
  [ "$2" = 1 ] || { L=$(mktemp); for n in $(seq $1 $2 $((N - 1))); do echo "file '$F/$(printf %04d $n).png'"; done > $L; ffmpeg -v error -y -f concat -safe 0 -r $FPS -i $L -r $FPS -c:v libx264rgb -crf 6 -preset slow "$OUT/$NAME-part$1-of$2.mkv"; ls -la "$OUT/$NAME-part$1-of$2.mkv"; exit; }
fi
[ $(ls "$F" | grep -c '^[0-9]*\.png$') = $N ] || { echo "not all $N pictures are there"; exit 1; }
ffmpeg -v error -y -framerate $FPS -i "$F/%04d.png" -c:v libx264 -preset slow -crf ${CRF:-17} -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart -an "$OUT/$NAME-$SIZE.mp4"; ls -la "$OUT/$NAME-$SIZE.mp4"
