#!/bin/sh
# One command. sh run.sh --smoke : BTC + ETH, Feb-Mar 2020, under a minute (code test, numbers mean nothing).  sh run.sh : everything (about 90 GB of trades
# and 70 GB of quotes streamed through $MC, about an hour on 4 CPUs, needs ~15 GB of disk). Nothing in $MC is ever committed.
set -e
cd "$(dirname "$0")"; SM=0; [ "$1" = "--smoke" ] && SM=1
if [ $SM = 1 ]; then export MC=$(mktemp -d /tmp/mc_smoke.XXXX); else export MC=${MC:-/tmp/mc}; fi
mkdir -p $MC/kl $MC/bin $MC/raw $MC/bk $MC/bd; g++ -O3 -march=native -o $MC/ingest ingest.cpp -lz; g++ -O3 -march=native -o $MC/book book.cpp
months() { if [ $SM = 1 ]; then echo 2020-01 2020-02 2020-03; else for y in 2020 2021 2022 2023 2024 2025 2026; do for m in 01 02 03 04 05 06 07 08 09 10 11 12; do echo $y-$m; done; done | grep -v 2026-12; fi; }
for c in BTCUSDT ETHUSDT; do for m in $(months); do echo $c $m; done; done | xargs -P 12 -L1 sh -c 'curl -sf --retry 4 -o $MC/kl/$0-$1.zip https://data.binance.vision/data/futures/um/monthly/klines/$0/1m/$0-1m-$1.zip'
python3 -X utf8 prep.py > $MC/prep.log
for c in BTCUSDT ETHUSDT; do for m in $(months); do [ -f $MC/tab/$c-$m.txt ] && { [ $SM = 0 ] || [ $m != 2020-01 ]; } && echo $c $m; done; done | xargs -P 6 -L1 ./fetch.sh
if [ $SM = 1 ]; then
  for s in US EU; do for c in BTCUSDT ETHUSDT; do echo $c $s 2020; done; done | xargs -P 4 -L1 python3 -X utf8 lab.py job
  python3 -X utf8 -c "import stats; stats.HERE=stats.lab.HERE='$MC'; stats.main(200)" > $MC/stats.log; head -12 $MC/stats.log; python3 -X utf8 test_lab.py; echo "smoke ok"; rm -rf "$MC"; exit 0
fi
python3 fetch_depth.py; python3 -X utf8 check.py
python3 -c "
import pandas as pd
for d in pd.bdate_range('2023-05-16','2024-03-30'):
  for c in ('BTCUSDT','ETHUSDT'): print(c,d.date())" | xargs -P 5 -L1 ./fetch_book.sh || true
python3 -X utf8 repair.py; python3 -X utf8 lab.py all; python3 -X utf8 stats.py; python3 -X utf8 control.py run; python3 -X utf8 control.py show; python3 -X utf8 calib.py; python3 -X utf8 power.py; python3 -X utf8 sibling.py run; python3 -X utf8 sibling.py show; python3 -X utf8 finish.py; python3 -X utf8 findings.py
