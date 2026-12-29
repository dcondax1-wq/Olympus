#!/usr/bin/env bash
# Rerun of the whole lane. Public Kalshi data only: no key, no order. Raw data goes to $K1228 (default ~/k1228, about 60 MB), nothing outside this folder is written.
#   bash run_all.sh          everything (about 1.5 hours of downloads the first time, they can be stopped and started again; then about 3 minutes)
#   bash run_all.sh maths    only the maths, on data already downloaded
set -e; cd "$(dirname "$0")"; export K1228="${K1228:-$HOME/k1228}"; mkdir -p "$K1228"
if [ "$1" != maths ]; then
  python3 lists.py "$K1228"; python3 fetch_new.py "$K1228"; python3 fetch_ladder_lists.py "$K1228" KXGOLDD KXSILVERD
  python3 fetch_before.py "$K1228" 2026-03-24 2026-07-31; python3 fetch_before.py "$K1228" 2026-08-10 2026-09-04
  for p in legs hourly ladder; do python3 fetch_k8.py "$K1228" $p; done; python3 rules.py > /dev/null
fi
for p in luck k8hist trades scan drift why index index_price entry before before_months; do echo "== $p"; python3 $p.py; done
python3 sizing.py .642 goes_on; python3 sizing.py .572 cautious; python3 results.py
