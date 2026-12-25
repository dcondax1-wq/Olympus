#!/bin/sh
# one coin-day of bookTicker -> top-of-book minutes, raw deleted. usage: fetch_book.sh COIN YYYY-MM-DD
MC=${MC:-/tmp/mc}; c=$1; d=$2; o=$MC/bk/$c-$d; mkdir -p $MC/bk $MC/raw; [ -f $o.ok ] && exit 0
f=$MC/raw/b$c-$d.zip; n=0
while [ $n -lt 4 ]; do n=$((n+1))
  if curl -sf --retry 5 --retry-all-errors -o $f https://data.binance.vision/data/futures/um/daily/bookTicker/$c/$c-bookTicker-$d.zip && unzip -tq $f >/dev/null 2>&1; then
    unzip -p $f | $MC/book $MC/tab/$c-$(echo $d | cut -c1-7).txt $o.bk && touch $o.ok && rm -f $f && exit 0; fi
  rm -f $f; sleep 2; done
echo "FAILED book $c $d"; exit 1
