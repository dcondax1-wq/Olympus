#!/bin/bash
# One day: stream, filter, forget. Usage: fetch.sh OUTDIR FILE...   (files one after the other; run at most two of these at once)
here=$(cd "$(dirname "$0")"; pwd); out=$1; shift; mkdir -p "$out"
[ -x "$out/itch" ] || g++ -O2 -o "$out/itch" "$here/itch_auction.cpp" || exit 1
SY="QQQ NVDA AAPL MSFT AVGO AMZN GOOGL GOOG META FB TSLA NFLX PLTR COST AMD MU CSCO"
for f in "$@"; do n=$(basename "$f"); n=${n%%.*}; [ -f "$out/$n.ok" ] && continue
  curl -sS --retry 5 "https://emi.nasdaq.com/ITCH/Nasdaq%20ITCH/$f" 2>"$out/$n.curl" | gunzip -c 2>/dev/null | "$out/itch" "$out/$n" $SY 2>"$out/$n.log"
  if grep -q "OK\|END" "$out/$n.log" && ! grep -q TRUNC "$out/$n.log"; then touch "$out/$n.ok"; fi
  echo "$(date +%T) $(tail -1 "$out/$n.log") noii=$(wc -l <"$out/$n.noii.csv") $(head -c 200 "$out/$n.curl")"
done
