# loop.sh name N spp [kbit] : one world as a seamless 8 s loop of N frames (240 = 30 fps), 1080 x 2348, plus its sharp still (1206 wide)
cd "$(dirname "$0")"; : "${OUT:?set OUT to a scratch folder}"; n=$1; N=$2; P=$3; R=${4:-3200}; A=../../web_public/renaissance/assets; D=$OUT/w_$n; mkdir -p $D
python3 -c "
N=$N
for i in range(12): print(N*i//12, N*(i+1)//12, '$D/%02d.mkv'%i)" > $D/jobs; xargs -P 4 -L1 bash -c "nice -n 5 python3 worlds.py $n seg 1080 2348 $N $P \$0 \$1 \$2" < $D/jobs
awk '{print "file \047"$3"\047"}' $D/jobs > $D/list; ffmpeg -v error -y -f concat -safe 0 -i $D/list -c copy $D/all.mkv
bash enc.sh $n $R
nice -n 5 python3 worlds.py $n still 1206 2622 $((P*3)) $D/still.png
for q in 90 86 82 78 74 70 64 58; do ffmpeg -v error -y -i $D/still.png -c:v libwebp -quality $q -compression_level 6 $A/hs-world-$n.webp; [ $(stat -c %s $A/hs-world-$n.webp) -lt 245000 ] && break; done
ffprobe -v error -show_entries stream=nb_frames,duration -of csv=p=0 $A/hs-world-$n.mp4; ls -l $A/hs-world-$n.* | awk '{print $5,$9}'; date -u +%T
