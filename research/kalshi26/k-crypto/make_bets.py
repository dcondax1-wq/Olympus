#!/usr/bin/env python3
"""bets.json for the captain's re-check: every bet of the main rules, newest first where a rule has too many. Kalshi price data only."""
import datetime as dt, gzip, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model import DAT, HERE, gz
iso = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
out = []
def take(f, names, cap, left=None):
    p = os.path.join(DAT, f)
    if not os.path.exists(p): return
    D = gz(p)
    for n in names:
        b = sorted(D.get(n, []), key=lambda x: -x["ct"])[:cap]
        for x in b:
            dec = x.get("dec", x["ct"] - (left or 0)); out.append(dict(rule=n, ticker=x["t"], side=x["side"], decided=iso(dec), price=x["p"], fee=x["fee"], result="won" if x["win"] else "lost", pnl=round(x["win"] - x["p"] - x["fee"], 4), day=dt.datetime.fromtimestamp(x["ct"], dt.timezone.utc).strftime("%Y-%m-%d")) | ({"print_time": iso(x["at"]), "size": x["size"]} if "at" in x else {}))
take("bets_a_raw.json.gz", ["A s45 d1 m5", "A s30 d1 m5", "A s20 d1 m5", "A s12 d1 m5", "H s45", "H s30"], 200)
take("bets_b_raw.json.gz", ["B1 6 0.03", "B1 20 0.03"], 250)
take("bets_bx_raw.json.gz", ["both tails 20", "both tails 6"], 200); take("bets_g_raw.json.gz", ["G both tails 6 h"], 200)
take("bets_cd_raw.json.gz", ["C1 10 0.03"], 200, 600); take("bets_cd_raw.json.gz", ["D 25 0.03"], 200, 1500)
out = out[:1500]
with open(os.path.join(HERE, "bets.json"), "w") as fh: fh.write("[\n" + ",\n".join(json.dumps(x, separators=(",", ":")) for x in out) + "\n]\n")
print(len(out), {r: sum(x["rule"] == r for x in out) for r in {x["rule"] for x in out}})
