# finals.sh name look... : every scheme's finished films (HDR + standard) with the song
cd "$(dirname "$0")"; N=$1; shift; SONG=/home/user/olympus/tools/web_public/renaissance/assets/olympus-song.m4a; mkdir -p fin
while [ "$(ls seg_$N/[0-9][0-9][0-9].mkv 2>/dev/null | wc -l)" -lt "$(grep -c . seg_$N/list.txt)" ]; do sleep 10; done
for L in "$@"; do rm -f fin/$L.[0-9]*; T=$(grep -c . seg_$N/list.txt)
 for a in $(seq 0 4 $((T-1))); do printf '%s %s %s %s fin/%s.%03d\n' $N $L $a $((a+4)) $L $a; done | xargs -P 4 -L1 nice -n 3 python3 finseg.py || echo "FAIL $L"
 for k in s h; do ls fin/$L.[0-9]*_$k.mp4 | sed "s#^fin/#file '#;s/$/'/" > fin/$L.$k.txt; T2=""; [ $k = h ] && T2="-tag:v hvc1"
  ffmpeg -v error -y -f concat -safe 0 -i fin/$L.$k.txt -ss 5.1992 -i $SONG -map 0:v -map 1:a -t 21.9 -c:v copy $T2 -af "afade=t=in:st=0:d=1.6:curve=hsin,afade=t=out:st=19.9:d=2" -c:a aac -b:a 192k -movflags +faststart fin/olympus-intro-$L$([ $k = h ] && echo -hdr).mp4; done
 rm -f fin/$L.[0-9]*; echo "DONE $L $(date -u +%H:%M:%S) $(ls -la fin/olympus-intro-$L*.mp4 | awk '{print $5}' | tr '\n' ' ')"; done; echo "ALL FINALS DONE"
