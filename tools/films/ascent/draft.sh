# draft.sh W H fps spp name hdr(0/1) : the film in parallel pieces (4 at a time), joined; hdr=1 also makes <name>_hdr.mkv
cd "$(dirname "$0")"; W=$1;H=$2;F=$3;P=$4;N=$5;X=${6:-0}; rm -rf seg_$N; mkdir seg_$N
python3 -c "
F=$F;b=int(round(21.9*F));n=max(4,min(56,b//22));e=[b*i//n for i in range(n+1)]
print('\n'.join(f'{e[i]} {e[i+1]} seg_$N/{i:03d}' for i in range(n)))" | xargs -P 4 -L1 bash -c 'python3 seg.py '$W' '$H' '$F' '$P' $0 $1 $2.mkv 10 $([ '$X' = 1 ] && echo $2.hdr)'
[ $X = 1 ] && for f in seg_$N/*.hdr; do mv $f ${f%.hdr}_h.mkv; done
join(){ ls -1 $1 | sed "s/^/file '/;s/$/'/" > $2.txt; ffmpeg -v error -y -f concat -safe 0 -i $2.txt -c copy $2.mkv; ffprobe -v error -show_entries format=duration,size -of csv=p=0 $2.mkv; }
join "seg_$N/[0-9][0-9][0-9].mkv" $N; [ $X = 1 ] && join "seg_$N/*_h.mkv" ${N}_hdr; true
