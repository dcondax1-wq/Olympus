# homeline.sh W H fps spp name : the loop + 1.5 s of overlap, 4 pieces at a time
cd "$(dirname "$0")"; mkdir -p seg_$5; N=$(( $3 * 19 / 2 )); S=$(( $3 / 3 ))
for a in $(seq 0 $S $((N-1))); do b=$((a+S)); [ $b -gt $N ] && b=$N; [ -s seg_$5/$(printf %04d $a).ok ] || echo "$1 $2 $3 $4 $a $b seg_$5/$(printf %04d $a)"; done | xargs -P 4 -L1 bash -c 'OMP_NUM_THREADS=1 python3 homeline.py seg $0 $1 $2 $3 $4 $5 $6.mkv && echo ok > $6.ok'
echo DONE $(date -u +%H:%M)
