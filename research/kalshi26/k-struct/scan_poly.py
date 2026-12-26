"""V10: Polymarket's own one-winner events, as a control. python scan_poly.py poly.jsonl.gz out.json"""
import json
import re
import sys
from collections import Counter
from datetime import date, timedelta

import structlib as s


def rate(m):
    f = m.get("feeSchedule") or {}
    return float(f.get("rate") or 0) if m.get("feesEnabled") else 0.0


def chains(P, n, out):
    """added after the first look at V10 (counted): 'by date' and 'above X' chains inside one Polymarket event"""
    from match import end_day
    for e in P:
        g = {}
        for m in e["markets"]:
            if not m.get("acceptingOrders") or (m.get("outcomes") or "").replace(" ", "") != '["Yes","No"]':
                continue
            t = m["question"]
            d = end_day(t, date.fromisoformat(m["endDate"][:10]) - timedelta(1) if m.get("endDate") else None)
            if d and re.search(r"\b(by|before)\b", t):
                g.setdefault(("d", re.sub(r"\b(by|before|in)\b.*$", "", t)), []).append((d.toordinal(), m))
            elif re.search(r"\b(above|over|at least|exceed|hit|reach)\b", t) and len(s.NUM.findall(re.sub(r"(January|February|March|April|May|June|July|August|September|October|November|December) \d+", "", t))) == 1 and not re.search(r"\d ?[-–] ?\$?\d|between|\(LOW\)|below|dip", t, re.I):
                num = s.NUM.findall(re.sub(r"(January|February|March|April|May|June|July|August|September|October|November|December) \d+", "", t))[0]
                g.setdefault(("n", t.replace(num, "#"), m.get("endDate")), []).append((-float(num.replace(",", "")), m))
        for k, ms in g.items():
            if len({x[0] for x in ms}) < 2:
                continue
            n["chains " + ("by date" if k[0] == "d" else "steps")] += 1
            best = None
            for a, ma in ms:                                      # a = the narrower one (earlier date, higher number)
                for b, mb in ms:
                    if a < b and ma.get("bestBid") and mb.get("bestAsk") and mb["bestAsk"] < 1:
                        n["chain pairs"] += 1
                        ed = ma["bestBid"] - mb["bestAsk"] - s.fee1(ma["bestBid"], 1, rate(ma)) - s.fee1(mb["bestAsk"], 1, rate(mb))
                        if ed > 0 and (best is None or ed > best[0]):
                            best = (ed, ma, mb)
            if best:
                ed, ma, mb = best
                out.append({"v": "V10 chain-" + k[0], "edge": round(ed, 5), "pay": 1, "event": e["slug"], "title": k[1][:90], "end": mb.get("endDate"),
                            "legs": [{"id": mb["id"], "side": "YES", "px": mb["bestAsk"], "rate": rate(mb), "q": mb["question"]}, {"id": ma["id"], "side": "NO", "px": round(1 - ma["bestBid"], 4), "rate": rate(ma), "q": ma["question"]}]})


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
    chains(P, n, out)
    return n, sorted(out, key=lambda x: -x["edge"] / x["pay"])


if __name__ == "__main__":
    P = s.load(sys.argv[1])
    n, out = run(P)
    json.dump({"counts": dict(n), "found": out}, open(sys.argv[2], "w"), indent=1)
    print(dict(n), Counter(x["v"] for x in out), Counter(json.dumps(m.get("feeSchedule")) for e in P for m in e["markets"]).most_common(12))
    for x in out[:25]:
        print(x["v"], x["edge"], x["pay"], x["event"], len(x["legs"]), x["end"], [(l.get("q"), l["px"]) for l in x["legs"]][:2] if "chain" in x["v"] else "")
