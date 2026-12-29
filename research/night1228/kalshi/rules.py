"""Which price source did Kalshi's gold ladder settle on, month by month? -> rules.json"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/../../kalshi27-combos"); from kget import get
K = os.environ.get("K1228", os.path.expanduser("~/k1228")); o = {}
want = ["26MAR2417", "26APR1517", "26MAY0717", "26JUN0117", "26JUN2217", "26JUL0117", "26JUL1317", "26JUL2217", "26AUG0317"]; first = {}
for l in open(f"{K}/ld_KXGOLDD.jsonl"): j = json.loads(l); first.setdefault(j[1].split("-")[1], j[0])
for d in want:
    if d not in first: print(d, "no market"); continue
    r = get(f"/historical/markets/{first[d]}"); m = r.get("market", r); t = (m.get("rules_primary") or "") + " || " + (m.get("rules_secondary") or ""); o[d] = t; print(d, first[d], "|", t[:700], "\n")
json.dump(o, open(os.path.dirname(os.path.abspath(__file__)) + "/rules.json", "w"), indent=1)
