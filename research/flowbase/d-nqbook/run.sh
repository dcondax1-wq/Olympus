#!/bin/bash
# One command: ./run.sh [work folder outside the repo] [--smoke]. Full run about 1 minute plus a 387 MB download. Smoke = checks of the book on 6 of 24 parts.
# Needs: python numpy pandas scipy pyarrow, g++. The raw file and every table stay in the work folder (license: never commit them).
set -e; cd "$(dirname "$0")"; W=${1:-$(mktemp -d)}; [ "$1" = --smoke ] && W=$(mktemp -d); SM=; [[ " $* " == *" --smoke "* ]] && SM=6
mkdir -p "$W/raw" "$W/out"
[ -s "$W/raw/nq.parquet" ] || curl -sSfL --retry 3 -o "$W/raw/nq.parquet" https://huggingface.co/datasets/ticksstart/cme-nq-futures-order-book-mbo-1-day/resolve/main/nq-mbo-2026-08-24.parquet
python -I dump.py "$W/raw/nq.parquet" "$W/nq.bin" NQU6 $SM
g++ -O2 -w -o "$W/book" book.cpp; "$W/book" "$W/nq.bin" "$W/out"
[ -n "$SM" ] && exit 0
# four independent read-only jobs at once; any failure fails the run
P=(); python verify.py "$W/nq.bin" "$W/out" & P+=($!); python check.py "$W/out" & P+=($!)
python describe.py "$W/out" stats_describe.json > /dev/null & P+=($!)
python -W ignore decay.py "$W/out" stats_after.json > /dev/null & P+=($!)
for p in "${P[@]}"; do wait "$p"; done
python -W ignore signals.py "$W/out" stats_signals.json > /dev/null; python mk_findings.py
echo "statistics written"
