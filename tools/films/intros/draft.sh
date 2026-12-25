# draft.sh name W H fps spp [tag]: one intro in 4 parallel pieces, joined to $OUT/<name><tag>.mkv
cd "$(dirname "$0")"; : "${OUT:?set OUT to a folder}"; N=$1;W=$2;H=$3;F=$4;P=$5;G=$6; D=$OUT/seg_$N$G; mkdir -p $D
python3 -c "
import importlib,sys;b=int(round(importlib.import_module('$N').DUR*$F));n=max(4,b//22);e=[b*i//n for i in range(n+1)]
print('\n'.join(f'{e[i]} {e[i+1]} $D/{i:03d}.mkv' for i in range(n)))" > $D/jobs; xargs -P 4 -L1 bash -c "python3 film.py $N seg $W $H $F $P \$0 \$1 \$2" < $D/jobs
awk '{print "file \047"$3"\047"}' $D/jobs > $D/list; ffmpeg -v error -y -f concat -safe 0 -i $D/list -c copy $OUT/$N$G.mkv; ffprobe -v error -show_entries stream=nb_read_frames -count_frames -of csv=p=0 $OUT/$N$G.mkv
