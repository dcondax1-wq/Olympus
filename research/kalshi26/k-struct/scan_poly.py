"""V10: Polymarket's own one-winner events, as a control. python scan_poly.py poly.jsonl.gz out.json"""
import json
import sys
from collections import Counter

import structlib as s


def rate(m):
    f = m.get("feeSchedule") or {}
    return float(f.get("rate") or 0) if m.get("feesEnabled") else 0.0


def run(P):
    n, out = Counter(), []
    for e in P:
        ms = [m for m in e["markets"] if m.get("acceptingOrders")]
        n["events"] += 1
        n["markets"] += len(ms)
        if not e.get("negRisk") or len(ms) < 2:
            continue
        n["one-winner events"] += 1
        g = [(float(m["bestBid"]), m) for m in ms if (m.get("bestBid") or 0) > 0]
        no = sum(b - s.fee1(b, 1, rate(m)) for b, m in g) - 1
        if len(g) > 1:
            n["every-NO sets"] += 1
            if no > 0:
                out.append({"v": "V10 every-NO", "edge": round(no, 5), "pay": len(g) - 1, "event": e["slug"], "title": e["title"], "legs": [{"id": m["id"], "side": "NO", "px": round(1 - b, 4), "rate": rate(m)} for b, m in g], "end": e["endDate"]})
        # every-YES is only complete when no outcome is missing and new names cannot be added
        if not e.get("negRiskAugmented") and len(ms) == e["nall"] and all((m.get("bestAsk") or 1) < 1 for m in ms):
            n["every-YES sets"] += 1
            y = 1 - sum(float(m["bestAsk"]) + s.fee1(float(m["bestAsk"]), 1, rate(m)) for m in ms)
            if y > 0:
                out.append({"v": "V10 every-YES", "edge": round(y, 5), "pay": 1, "event": e["slug"], "title": e["title"], "legs": [{"id": m["id"], "side": "YES", "px": m["bestAsk"], "rate": rate(m)} for m in ms], "end": e["endDate"]})
    return n, sorted(out, key=lambda x: -x["edge"] / x["pay"])


if __name__ == "__main__":
    P = s.load(sys.argv[1])
    n, out = run(P)
    json.dump({"counts": dict(n), "found": out}, open(sys.argv[2], "w"), indent=1)
    print(dict(n), Counter(x["v"] for x in out), Counter(json.dumps(m.get("feeSchedule")) for e in P for m in e["markets"]).most_common(12))
    for x in out[:25]:
        print(x["v"], x["edge"], x["pay"], x["event"], len(x["legs"]), x["end"])
