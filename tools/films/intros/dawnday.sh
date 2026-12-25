# dawnday.sh: the Planner's home screen pictures (dawnday.py), about 4 minutes on 4 CPUs. Out: hs-planner-day.mp4 (193 frames, a key frame every 8
# so a phone can wind it to any minute) + 25 hourly stills hs-planner-00..24.webp. SKIP=1 keeps the frames already in $OUT/day.
cd "$(dirname "$0")"; : "${OUT:?set OUT to a folder}"; D=${DEST:-../../web_public/renaissance/assets}; F=$OUT/day; mkdir -p $F
[ -n "$SKIP" ] || { for r in "0 49" "49 97" "97 145" "145 193"; do python3 dawnday.py frames 1206 14 $F $r & done; wait; }
ffmpeg -v error -y -framerate 30 -i $F/%03d.png -vf "scale=1080:-2:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset slower -profile:v high -crf ${CRF:-23} -g 8 -keyint_min 8 -sc_threshold 0 -bf 0 \
  -x264-params aq-mode=3:aq-strength=1.1:deblock=-1,-1 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -an -movflags +faststart $D/hs-planner-day.mp4
for h in $(seq 0 24); do ffmpeg -v error -y -i $F/$(printf %03d $((h * 8))).png -c:v libwebp -quality ${Q:-80} -preset photo -compression_level 6 $D/hs-planner-$(printf %02d $h).webp; done
ls -l $D/hs-planner-*
