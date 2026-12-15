"""F1 score (PREREG.md): the armed K8 live set on the public tape, forward windows only. Same code as the K8-cond study."""
import datetime as dt, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
os.environ["K8_CACHE_DIR"] = os.path.join(HERE, "data", "_no_cache")
sys.path.insert(0, os.path.join(ROOT, "research", "kalshi_k8_monday")); sys.path.insert(0, ROOT)
import k8m_data as D  # noqa: E402
D.CACHE = os.environ["K8_CACHE_DIR"]; D.FRESH = os.path.join(HERE, "data", "k8_tape.jsonl")
LIVE3 = ("gold_0530_down", "gold_1700_up", "silver_1700_up")


def score(a, b):
    rows = [r for r in D.bets(stake=2.5, legs=list(LIVE3), first=a, last=b, cap=0.70) if r.get("n")]
    rows.sort(key=lambda r: r["o"])
    net = sum(r["pnl"] for r in rows); w = sum(1 for r in rows if r["won"])
    eq = pk = dd = 0.0
    for r in rows:
        eq += r["pnl"]; pk = max(pk, eq); dd = max(dd, pk - eq)
    wk = ((b - a).days + 3) / 7.0
    per = {}
    for r in rows:
        p = per.setdefault(r["leg"], [0, 0, 0.0]); p[0] += 1; p[1] += r["won"]; p[2] += r["pnl"]
    return {"span": f"{a} - {b}", "bets": len(rows), "won": w, "won_pct": round(100 * w / len(rows), 1) if rows else None,
            "net": round(net, 2), "usd_bet": round(net / len(rows), 3) if rows else None, "usd_month": round(net / wk * 52 / 12, 2),
            "max_dd": round(dd, 2), "legs": {k: {"bets": v[0], "won": v[1], "net": round(v[2], 2)} for k, v in per.items()}}


out = {"new": score(dt.date(2026, 12, 5), dt.date(2026, 12, 14)), "forward_all": score(dt.date(2026, 11, 19), dt.date(2026, 12, 14)),
       "check_half_again": score(dt.date(2026, 10, 5), dt.date(2026, 12, 4))}
json.dump(out, open(os.path.join(HERE, "f1_result.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
