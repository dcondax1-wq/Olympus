# enc.sh name [kbit] : the phone file from the master in $OUT. One key frame only (the first): a second one would show as a small jump
cd "$(dirname "$0")"; : "${OUT:?set OUT}"; n=$1; R=${2:-3250}; D=$OUT/w_$n; A=../../web_public/renaissance/assets
X="-c:v libx264 -preset slow -profile:v high -level 5.1 -pix_fmt yuv420p -b:v ${R}k -maxrate 14M -bufsize 14M -g 9999 -keyint_min 9999 -sc_threshold 0 -bf 3 -x264-params aq-mode=3:aq-strength=1.0:deblock=-1,-1:ipratio=1.6 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -an"
ffmpeg -v error -y -i $D/all.mkv $X -pass 1 -passlogfile $D/p -f null /dev/null && ffmpeg -v error -y -i $D/all.mkv $X -pass 2 -passlogfile $D/p -movflags +faststart $A/hs-world-$n.mp4; ls -l $A/hs-world-$n.mp4 | awk '{print $5,$9}'
