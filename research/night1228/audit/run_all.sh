#!/bin/bash
# Reruns the whole lane in under a minute, 4 scripts at a time (numpy + pandas only): bash research/night1228/audit/run_all.sh
cd "$(dirname "$0")" && rm -f results.json && mkdir -p out
printf '%s\n' "funnel.py" "extra.py" "lite.py grid" "checks.py LITE" "nofill.py" "bugs.py" "lite.py core" "checks.py CORE" "checks.py LIT" "checks.py ES" "livegap.py" "newsfile.py" "halfday.py" "verify.py" |
  xargs -P 4 -I{} sh -c 'python -X utf8 $1 > "out/$(echo $1 | tr -d " .").txt" 2>&1 && echo "ok $1" || { echo "FAILED $1"; exit 1; }' _ {}
r=$?; rm -f .lock; exit $r
