#!/usr/bin/env bash
# hs_trading.sh: the Trading home hero (hs_trading.py) -> renaissance/assets/hs-trading-{base,gaps}.webp + hs-trading-loop.mp4 (about 3 minutes)
set -e; cd "$(dirname "$0")"; : "${OUT:?set OUT to a folder}"; A=../../web_public/renaissance/assets; python3 hs_trading.py still $OUT; mkdir -p $OUT/hs
ffmpeg -v error -y -i $OUT/hs-trading-base.png -c:v libwebp -quality 88 $A/hs-trading-base.webp
ffmpeg -v error -y -i $OUT/hs-trading-gaps.png -vf scale=1206:-2 -c:v libwebp -quality 62 $A/hs-trading-gaps.webp
seq 0 15 224 | xargs -P 4 -I{} bash -c 'python3 hs_trading.py loop $OUT/hs/$(printf %03d {}).mkv 30 ${SPP:-14} {} $(({}+15))'; seq 225 15 239 | xargs -I{} bash -c 'python3 hs_trading.py loop $OUT/hs/225.mkv 30 ${SPP:-14} 225 240'
ls $OUT/hs/*.mkv | sort | sed "s/.*/file '&'/" > $OUT/hs/list; ffmpeg -v error -y -f concat -safe 0 -i $OUT/hs/list -c copy $OUT/hs_loop.mkv
X="-c:v libx264 -preset slow -profile:v high -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -an -movflags +faststart"
# one GOP for the whole loop: a keyframe every 2 s made the dark glass pop (0.29 of a level over the source; now only once, at the seam, 0.23)
ffmpeg -v error -y -i $OUT/hs_loop.mkv $X -crf 19 -g 240 -bf 2 -x264-params aq-mode=3:aq-strength=1.3:no-dct-decimate=1:deadzone-inter=6:deadzone-intra=4:ipratio=1.1:deblock=-2,-2 $A/hs-trading-loop.mp4; ls -l $A/hs-trading-*
