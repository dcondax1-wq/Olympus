#!/bin/bash
# Reruns the whole lane in about 3 minutes (needs only numpy + pandas): bash research/night1228/audit/run_all.sh
cd "$(dirname "$0")" && rm -f results.json
for c in "funnel.py" "nofill.py" "bugs.py" "lite.py grid" "lite.py core" "checks.py LITE" "checks.py CORE" "checks.py LIT" "checks.py ES" "livegap.py" "verify.py"; do echo "=== $c"; python -X utf8 $c || exit 1; done
