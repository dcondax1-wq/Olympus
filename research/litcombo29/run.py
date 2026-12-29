"""python -X utf8 research/litcombo29/run.py  (PREREG.md)"""
import csv, datetime as D, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); N8 = os.path.join(HERE, "..", "night1228"); sys.path.insert(0, os.path.join(N8, "book"))
sys.dont_write_bytecode = True
from acct import Mkt, NY, SPAN, dayset, dn, sim
m = Mkt()
ep = lambda s: int(D.datetime.strptime(s[:16], "%Y-%m-%d %H:%M").replace(tzinfo=NY).timestamp())
read = lambda *p: list(csv.DictReader(open(os.path.join(N8, *p))))


def norm(rule, tin, tout, side, px, usd):
    a, z = ep(tin), ep(tout); loc = int(D.datetime.fromtimestamp(a, NY).utcoffset().total_seconds())
    return dict(rule=rule, a=a, z=max(z, a + 60), s=1 if side in ("long", "buy", "1") else -1, px=float(px), usd=float(usd), d=(a + loc + 6 * 3600) // 86400)


LIT = [norm("LIT", r["in_et"], r["out_et"], r["side"], r["entry"], r["usd_1mnq_real_fills"]) for r in read("audit", "trades_LIT.csv")]
BK = [norm(r["rule"], r["time_in_et"], r["time_out_et"], r["side"], r["price_in"], r["usd_1mnq"]) for r in read("book", "trades_N3.csv")]
DIP = [norm("DIP", r["time_in_ET"], r["time_out_ET"], r["side"], r["price_in"], r["usd_1MNQ_after_costs"]) for r in read("liquidity", "trades_1_trend_day_dip.csv")]
pick = lambda *k: [t for t in BK if t["rule"] in k]
LINES = {"L": LIT, "N": pick("NOISE"), "N+L": pick("NOISE") + LIT, "C": pick("O5", "IBX"), "C+L": pick("O5", "IBX") + LIT, "B": BK, "B+L": BK + LIT, "NLD": pick("NOISE") + LIT + DIP}


def account(tr):
    """one account: a signal against an open trade is skipped -> taken trades, skipped, {day: (pnl, worst open point on 5m bars, trades)}"""
    by, taken, skip, days = {}, [], 0, {}
    for t in tr: by.setdefault(t["d"], []).append(t)
    for d in sorted(by):
        tk = []
        for t in sorted(by[d], key=lambda t: (t["a"], t["z"])):
            if any(u["z"] > t["a"] and u["s"] != t["s"] for u in tk): skip += 1; continue
            tk.append(t)
        a = min(t["a"] for t in tk) // 300 * 300; z = max(t["z"] for t in tk); i, j = np.searchsorted(m.T, [a, z]); T = m.T[i:j]; eq = np.zeros(j - i + 1)
        for t in tk:
            on = (T + 300 > t["a"]) & (T < t["z"]); w = ((m.L[i:j] - t["px"]) if t["s"] > 0 else (t["px"] - m.H[i:j])) * 2 - 1.9
            w = np.maximum(w, min(t["usd"], 0) if t["usd"] < 0 else w)                       # a stopped trade never showed less than its own loss
            eq[:-1] += np.where(on, w, 0); eq[np.searchsorted(T, t["z"]):] += t["usd"]
        days[d] = (sum(t["usd"] for t in tk), min(0., float(eq.min())), len(tk)); taken += tk
    return taken, skip, days


def stats(tk, a, z, scale=1.):
    x = [t for t in tk if a <= t["d"] <= z]; fd = m.day[m.full]; mo = ((fd >= a) & (fd <= z)).sum() / 21
    u = np.array([t["usd"] for t in x]) * scale; eq = np.r_[0, np.cumsum(u)]; ms = {}
    for t in x: k = (D.date(1970, 1, 1) + D.timedelta(int(t["d"]))).strftime("%Y-%m"); ms[k] = ms.get(k, 0) + t["usd"]
    return dict(n=len(x), week=round(len(x) / mo / 21 * 5, 1), mo=round(u.sum() / mo), total=round(u.sum()), drop=round(float((np.maximum.accumulate(eq) - eq).max())), red=f"{sum(v < 0 for v in ms.values())} of {len(ms)}", win=round((u > 0).mean(), 2))


POOL = {"2021-25": SPAN["2021-25"], "2025-26": (dn("2025-01-01"), dn("2026-12-31")), "2026": SPAN["2026"]}
def fifty(days, pool, edge=1., scale=1.):
    X = dayset(m, days, *POOL[pool], edge=edge) * [scale, scale, 1]; a, b = sim(X, "50K", rebuy=False), sim(X, "50K", rebuy=True)
    return dict(passed=a["passed"], days=a["days_pass"], first_pay=a["first_pay"], net_mo=b["net_mo"])


out = {}
for k, tr in LINES.items():
    tk, sk, dy = account(tr); o = dict(skipped=sk)
    for p in ("2021-25", "2026H1", "2026H2", "2026", "all"): o[p] = stats(tk, *SPAN[p])
    for p in POOL: o["50K " + p] = fifty(dy, p); o["50K half edge " + p] = fifty(dy, p, .5)
    out[k] = o; o["_"] = dy
if abs(out["B"]["all"]["total"] - 45050) > 700 or abs(out["B"]["50K 2021-25"]["passed"] - 75) > 3 or abs(out["B"]["50K 2025-26"]["passed"] - 54) > 3:
    raise SystemExit(f"FIRST CHECK FAILS, nothing read: {out['B']['all']} {out['B']['50K 2021-25']} {out['B']['50K 2025-26']}")
for k, o in out.items():
    print(f"\n{k:4s} skipped {o['skipped']}"); [print(f"   {p:8s}", o[p]) for p in ("2021-25", "2026H1", "2026H2", "2026", "all")]; [print(f"   {p}", o[p]) for p in o if p.startswith("50K")]
print()
for b in "NCB":
    x, y = out[b], out[b + "+L"]; r = lambda o, p: o[p]["drop"] / max(1, o[p]["total"]); sc = y["2026"]["mo"] / max(1, x["2026"]["mo"]); big = fifty(x["_"], "2026", scale=sc)
    c = {"smaller drop per $": r(y, "2021-25") < r(x, "2021-25") and r(y, "2026") < r(x, "2026"), "passes more": all(y["50K " + p]["passed"] > x["50K " + p]["passed"] for p in ("2021-25", "2025-26")),
         "more $ both halves 2026": all(y[p]["mo"] > x[p]["mo"] for p in ("2026H1", "2026H2")), "beats the book made bigger": y["50K 2026"]["passed"] > big["passed"]}
    out[b + "+L"]["checks"] = c; out[b + "+L"]["book scaled"] = dict(x=round(sc, 2), **big); print(b + "+L", c, "| book x", round(sc, 2), big, "vs", y["50K 2026"])
A, B_ = out["L"]["_"], out["B"]["_"]; ds = sorted(set(A) | set(B_))
for p in ("2021-25", "2026"):
    k = [d for d in ds if SPAN[p][0] <= d <= SPAN[p][1]]; print("day-by-day link LIT vs B", p, round(float(np.corrcoef([A.get(d, (0,))[0] for d in k], [B_.get(d, (0,))[0] for d in k])[0, 1]), 3))
for o in out.values(): o.pop("_")
json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
