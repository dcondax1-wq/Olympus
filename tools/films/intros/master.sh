# master.sh name [spp]: full iPhone size, 60 fps, then the phone file (H.264 High, about 4.5 MB, no sound) + a poster frame
cd "$(dirname "$0")"; : "${OUT:?set OUT to a folder}"; N=$1; D=${DEST:-../../../research/design/team-1225/intros}; mkdir -p $D
bash draft.sh $N 1080 2348 60 ${2:-28} _m; S=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $OUT/${N}_m.mkv); R=$(python3 -c "print(int(min(8200,4.45*8e3/$S)))")
X="-c:v libx264 -preset slow -profile:v high -level 5.1 -pix_fmt yuv420p -b:v ${R}k -maxrate 16M -bufsize 12M -g 60 -bf 2 -x264-params aq-mode=3:aq-strength=1.0:deblock=-1,-1 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -an"
ffmpeg -v error -y -i $OUT/${N}_m.mkv $X -pass 1 -passlogfile $OUT/$N.pass -f null /dev/null && ffmpeg -v error -y -i $OUT/${N}_m.mkv $X -pass 2 -passlogfile $OUT/$N.pass -movflags +faststart $D/$N.mp4
ffmpeg -v error -y -sseof -0.75 -i $OUT/${N}_m.mkv -frames:v 1 -vf scale=390:-2 -c:v libwebp -quality 82 $D/$N.webp; ls -l $D/$N.mp4
