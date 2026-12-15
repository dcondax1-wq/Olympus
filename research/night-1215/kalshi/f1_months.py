"""K8 live set by month (Aug 3 - Dec 14): won %, avg price paid, $ a bet, at $2.50. Is the edge fading or getting copied?"""
import datetime as dt, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import f1_score as F  # noqa: E402  (sets up the tape; prints its own result once)
rows = [r for r in F.D.bets(stake=2.5, legs=list(F.LIVE3), first=dt.date(2026, 8, 3), last=dt.date(2026, 12, 14), cap=0.70) if r.get("n")]
by = {}
for r in rows:
    k = str(r["day"])[:7]
    v = by.setdefault(k, []); v.append(r)
out = {}
for k, v in sorted(by.items()):
    n = len(v); w = sum(x["won"] for x in v); net = sum(x["pnl"] for x in v)
    px = sum(x["price"] for x in v) / n
    out[k] = {"bets": n, "won_pct": round(100 * w / n, 1), "avg_price_c": round(100 * px, 1), "usd_bet": round(net / n, 3), "net": round(net, 2),
              "breakeven_won_pct": round(100 * px + 1.5, 1)}
json.dump(out, open(os.path.join(HERE, "f1_months.json"), "w"), indent=1)
for k, v in out.items():
    print(k, v)
