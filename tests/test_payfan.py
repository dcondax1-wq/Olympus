"""PAYOUT FAN CHART (team-payfan): tools/web_public/nq/payfan.js renders payfan.json (built by tools/payfan_build.py). Node only, ~1 s.
    python -X utf8 -m tests.test_payfan
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NQ = os.path.join(ROOT, "tools", "web_public", "nq")
RES = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  -> {str(info)[:800]}"))


def main():
    data = json.load(open(os.path.join(NQ, "payfan.json"), encoding="utf-8"))
    check("json: 3 accounts, 60 sessions, label", len(data["accounts"]) == 3 and data["horizon"] == 60 and "2026-like" in data["market"])
    for k, a in data["accounts"].items():
        f = a["fan"]
        check(f"{k}: fan 10<=50<=90 and 60 long", len(f["p50"]) == 60 and all(x <= y <= z for x, y, z in zip(f["p10"], f["p50"], f["p90"])))
        check(f"{k}: blow-up is a percent", 0 <= a["blowup_pct"] <= 100)
    at = data["accounts"]["ATLAS 25K"]
    check("ATLAS: median first payout late Dec / early Jan (research/writeups/payout-ready ~Dec 21-28)", "2026-12-15" <= at["first_median_session_date"] <= "2027-01-08", at["first_median_session_date"])
    js = os.path.join(NQ, "payfan.js").replace("\\", "/")
    code = f"import('file://{js}').then(m=>{{const d=JSON.parse(require('fs').readFileSync('{os.path.join(NQ, 'payfan.json').replace(chr(92), '/')}','utf8'));" \
           "const h=m.cards(d);console.log(JSON.stringify({h,n:m.nice('2026-12-23'),u:m.usd(-1234.4),e:m.cards(null)}))}).catch(e=>{console.log('ERR '+e.stack);process.exit(1)})"
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=60)
    check("node renders", r.returncode == 0, r.stdout + r.stderr)
    o = json.loads(r.stdout.strip().splitlines()[-1])
    h = o["h"]
    check("3 cards, 3 svgs", h.count("class=\"pf-card\"") == 3 and h.count("<svg") == 3)
    check("helpers", o["n"] == "Dec 23" and o["u"] == "-$1,234" and o["e"] == "")
    check("honest label", "2026-like market" in h and "not a promise" in h)
    check("no NaN/undefined in the page", "NaN" not in h and "undefined" not in h and "null" not in h)
    css = open(os.path.join(NQ, "payfan.css"), encoding="utf-8").read()
    sizes = [float(x) for x in re.findall(r"font(?:-size)?:\s*(?:\d{3}\s+)?(\d+(?:\.\d+)?)px", css)]
    check("every font >= 12 px", sizes and min(sizes) >= 12, sizes)
    check("OLYMPUS NIGHT: no brown/olive", not re.search(r"#(8b4513|556b2f|6b8e23|a0522d)", css, re.I))
    print(f"{sum(RES)}/{len(RES)}")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
