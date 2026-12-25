# loop_home.sh W H fps spp name : the seamless loop in pieces, 4 at a time, joined near-lossless
cd "$(dirname "$0")"; W=$1;H=$2;F=$3;P=$4;N=$5; mkdir -p seg_$N; n=$((8*F)); s=20
for a in $(seq 0 $s $((n-1))); do b=$((a+s)); [ $b -gt $n ] && b=$n; printf '%s %s seg_%s/%04d.mkv\n' $a $b $N $a; done | xargs -P 4 -L1 bash -c '[ -s $2 ] || python3 loop_home.py '"$W $H $F $P"' $0 $1 $2'
ls seg_$N/*.mkv | sed "s/^/file '/;s/$/'/" > $N.txt; ffmpeg -v error -y -f concat -safe 0 -i $N.txt -c copy $N.mkv; ffprobe -v error -show_entries format=duration,size -of csv=p=0 $N.mkv
