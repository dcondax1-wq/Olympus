#!/usr/bin/env bash
# Every test of the ONE JARVIS (page, brain, live talk, engine in the phone), two at a time, about 12 minutes.
#   PART=2/3 bash tests/run_jarvis.sh           the second third, for three machines side by side
#   bash tests/run_jarvis.sh [part of a name]     results: one line each, "0" = green; the full text is in $OUT
# Known reds that are older than 12-31: jarvis_visuals 398/401, jarvis_connect 169/170, w26_j-coach 2, w26_j-agent 640/645, jarvis_know 88/92, w26_start_by 21/23, jarvis_bank 373 of 385.
cd "$(dirname "$0")/.." || exit 1
export NODE_PATH=${NODE_PATH:-$(npm root -g)} OUT=${OUT:-$(mktemp -d)}
export PATH="$PWD/tests/fixtures/guard/bin:$PATH"          # no test asks a real AI: a stand-in "claude" that only says no comes first
one() { local f=$1 n; n=$(basename "$f"); case $n in *.py) timeout 600 python3 -X utf8 -m "tests.${n%.py}";; test_breakers_page.cjs|test_breakers_studio.cjs) timeout 1500 node "$f";; *) timeout 600 node "$f";; esac > "$OUT/$n.txt" 2>&1; echo "$? $n | $(grep -v '^$' "$OUT/$n.txt" | tail -1 | cut -c1-140)"; }
export -f one
ls tests/test_p0101_*.mjs tests/test_p0101_*.cjs tests/test_p0101_*.py tests/test_n0102_*.mjs tests/test_n0102_*.cjs tests/test_n0102_*.py tests/test_motion_everywhere.cjs tests/test_first.mjs tests/test_ear.mjs tests/test_jarvis_*.mjs tests/test_live_*.mjs tests/test_n1230_*.mjs tests/test_n1231_*.mjs tests/test_n0101_*.mjs tests/test_w26_j-*.mjs tests/test_live_page.cjs tests/test_n1230_*.cjs tests/test_n1231_*.cjs tests/test_n0101_*.cjs \
   tests/test_jarvis_{page,holo,reactor,october,october_phone,parts,tiles,notes,anywhere,talk}.cjs tests/test_pocket_*.cjs tests/test_pocket_files.py tests/test_jarvis_keyshape.py tests/test_ramble.mjs tests/test_ramble_page.cjs tests/test_jarvis_look.cjs tests/test_jarvis_first_seconds.cjs tests/test_say_heard.cjs tests/test_say.cjs tests/test_few_words.cjs tests/test_short.mjs tests/test_extra.mjs tests/test_breakers_*.cjs tests/test_breakers_*.mjs tests/test_breakers_*.py tests/test_core_*.py tests/test_n0101_*.py tests/test_sw_pages.py tests/test_no_greek_theme.py tests/test_theme_switch.py tests/test_no_blitz_public.py 2>/dev/null \
  | sort -u | grep -- "${1:-.}" | awk -v p="${PART:-1/1}" 'BEGIN{split(p,x,"/")} NR%x[2]==x[1]%x[2]' | xargs -P ${JOBS:-2} -I{} bash -c 'one {}'
echo "full text: $OUT"
