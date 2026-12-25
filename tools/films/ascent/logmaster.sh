# logmaster.sh W H fps spp name : the log master in pieces, 4 at a time
cd "$(dirname "$0")"; W=$1;H=$2;F=$3;P=$4;N=$5; mkdir -p seg_$N; echo "START $(date -u +%H:%M:%S)"
python3 -c "
F=$F;b=int(round(21.9*F));n=max(4,min(60,b//11));e=[b*i//n for i in range(n+1)]
print('\n'.join(f'{e[i]} {e[i+1]} seg_$N/{i:03d}.mkv' for i in range(n)))" > seg_$N/list.txt
xargs -P 4 -L1 nice -n 5 python3 seglog.py $W $H $F $P < seg_$N/list.txt; ls seg_$N/[0-9][0-9][0-9].mkv | wc -l; echo "LOG DONE $(date -u +%H:%M:%S)"
