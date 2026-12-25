# draft.sh W H fps spp name [t0 t1] : the film in parallel pieces (4 at a time), joined
cd "$(dirname "$0")"; W=$1;H=$2;F=$3;P=$4;N=$5;T0=${6:-0};T1=${7:-27.9}; rm -rf seg_$N; mkdir seg_$N
python3 -c "
import sys;F=$F;a=int($T0*F);b=int($T1*F);n=max(4,min(48,(b-a)//24));e=[a+(b-a)*i//n for i in range(n+1)]
print('\n'.join(f'{e[i]} {e[i+1]} seg_$N/{i:03d}.mkv' for i in range(n)))" | xargs -P 4 -L1 bash -c 'python3 seg.py '$W' '$H' '$F' '$P' $0 $1 $2'
ls seg_$N/*.mkv | sed "s/^/file '/;s/$/'/" > $N.txt; ffmpeg -v error -y -f concat -safe 0 -i $N.txt -c copy $N.mkv; ffprobe -v error -show_entries format=duration,size -of csv=p=0 $N.mkv
