#!/bin/sh
# one coin-month of aggTrades: download, bin to minutes, delete the raw file. usage: fetch.sh COIN YYYY-MM   (MC = work folder)
MC=${MC:-/tmp/mc}; c=$1; m=$2; o=$MC/bin/$c-$m; mkdir -p $MC/bin $MC/raw; [ -f $o.ok ] && exit 0
f=$MC/raw/$c-$m.zip; n=0
while [ $n -lt 4 ]; do n=$((n+1))
  curl -sf --retry 5 --retry-all-errors -o $f https://data.binance.vision/data/futures/um/monthly/aggTrades/$c/$c-aggTrades-$m.zip \
    && $MC/ingest $f $MC/tab/$c-$m.txt $o && touch $o.ok && rm -f $f && exit 0
  rm -f $f; sleep 2; done
echo "FAILED $c $m"; exit 1
