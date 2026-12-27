# dawnwide.sh: the Planner's hero on big screens (planner-wide.css): the same day as dawnday.sh through the same lens, drawn for a wide screen, so nothing is
# stretched or cut. Out: hs-planner-wide-day.mp4 (193 frames, key frame every 8) + 25 hourly stills hs-planner-wide-00..24.webp. SKIP=1 keeps the frames in $OUT.
cd "$(dirname "$0")"; : "${OUT:?set OUT to a folder}"; D=${DEST:-../../web_public/renaissance/assets}; export WIDE=1; mkdir -p $OUT/wide
[ -n "$SKIP" ] || { for r in "0 49" "49 97" "97 145" "145 193"; do python3 dawnday.py frames 1920 ${SPP:-8} $OUT/wide $r & done; wait; }
ffmpeg -v error -y -framerate 30 -i $OUT/wide/%03d.png -vf "scale=1600:-2:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset slow -profile:v high -crf ${CRF:-25} -g 8 -keyint_min 8 -sc_threshold 0 -bf 0 \
  -x264-params aq-mode=3:aq-strength=1.1:deblock=-1,-1 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -an -movflags +faststart $D/hs-planner-wide-day.mp4
for h in $(seq 0 24); do ffmpeg -v error -y -i $OUT/wide/$(printf %03d $((h * 8))).png -c:v libwebp -quality ${Q:-82} -preset photo -compression_level 6 $D/hs-planner-wide-$(printf %02d $h).webp; done
ls -l $D/hs-planner-wide-* | awk '{print $5, $9}'
