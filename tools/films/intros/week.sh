# week.sh : the Personal page's pictures and its 8 s loop, from the film's own last picture -> $DEST (needs ffmpeg, OUT set)
cd "$(dirname "$0")"; : "${OUT:?set OUT to a folder}"; D=${DEST:-../../web_public/renaissance/assets}; mkdir -p $D
[ -n "$LOOPONLY" ] || python3 week.py still 1206 2622 ${2:-128} $OUT && python3 -c "
from PIL import Image
Image.open('$OUT/base.png').save('$D/hs-personal-full.webp',quality=90,method=6); Image.open('$OUT/lit_a.png').resize((960, 1528), 1).save('$D/hs-personal-light.webp',quality=78,alpha_quality=70,method=6)" 
[ -z "$STILLONLY" ] || exit 0
seq 0 30 210 | xargs -P 4 -I{} bash -c "python3 week.py loop 1080 2348 30 ${1:-96} 8 $OUT/loop_\$(printf %03d {}).mkv {} \$(({}+30))"
for f in $OUT/loop_???.mkv; do echo "file '$f'"; done > $OUT/loop.txt; ffmpeg -v error -y -f concat -safe 0 -i $OUT/loop.txt -c copy $OUT/loop.mkv
ffmpeg -v error -y -i $OUT/loop.mkv -c:v libx264 -preset slow -profile:v high -pix_fmt yuv420p -crf 21 -maxrate 3200k -bufsize 6M -g 60 -bf 2 -x264-params aq-mode=3:aq-strength=1.1:deblock=-1,-1 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -an -movflags +faststart $D/hs-personal-full.mp4; ls -l $D/hs-personal-*
