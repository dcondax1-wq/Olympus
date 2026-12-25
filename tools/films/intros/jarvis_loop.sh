# jarvis_loop.sh [spp]: the JARVIS hero loop in 12 pieces -> $OUT/jloop.mkv -> renaissance/assets/hs-jarvis-loop.mp4 (rest on top, lit below) + the still
cd "$(dirname "$0")"; : "${OUT:?set OUT to a folder}"; P=${1:-24}; F=30; D=$OUT/jl; A=../../web_public/renaissance/assets; mkdir -p $D
[ -n "$ENC" ] || { for i in $(seq 0 11); do echo "$((i*25)) $((i*25+25)) $D/$(printf %02d $i).mkv"; done | xargs -P 4 -L1 bash -c "python3 jarvis_loop.py seg $F $P \$0 \$1 \$2"
for i in $(seq 0 11); do echo "file '$D/$(printf %02d $i).mkv'"; done > $D/list; ffmpeg -v error -y -f concat -safe 0 -i $D/list -c copy $OUT/jloop.mkv; }
X="-c:v libx264 -preset veryslow -tune film -profile:v high -level 5.1 -pix_fmt yuv420p -b:v ${R:-2700}k -maxrate 9M -bufsize 9M -g 150 -bf 2 -x264-params aq-mode=3:aq-strength=1.1:deblock=-1,-1 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -an"
ffmpeg -v error -y -i $OUT/jloop.mkv $X -pass 1 -passlogfile $OUT/jl.pass -f null /dev/null && ffmpeg -v error -y -i $OUT/jloop.mkv $X -pass 2 -passlogfile $OUT/jl.pass -movflags +faststart $A/hs-jarvis-loop.mp4; ls -l $A/hs-jarvis-loop.mp4
