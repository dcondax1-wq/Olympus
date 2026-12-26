"""Attack 1 on the gold / silver clock, offline, from the committed trade tapes (Aug 3 - Dec 18 2026): which days carry it, how many separate bets it really is,
how the price depends on the second you arrive, bank holidays, the week the clocks differ. Same fill rule as the bot: $2.50 walked through public trades of our side, 70c cap."""
import collections, datetime as dt, json, os, sys
from zoneinfo import ZoneInfo
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); sys.path[:0] = [ROOT, "/home/user/kshare"]
from tools.kalshi_k8_feed import walk_from
from kx import boot, fee
ET, LD = ZoneInfo("America/New_York"), ZoneInfo("Europe/London")
T = {}
for p in ("kalshi_k8_live", "kalshi_k8_cond", "kalshi_k8_day"):
    for l in open(f"{ROOT}/research/{p}/data/tape.jsonl"):
        r = json.loads(l); T[r["t"]] = r


def leg(r):
    e, u = (dt.datetime.fromtimestamp(r["o"], z) for z in (ET, LD)); m = "gold" if "GOLD" in r["t"] else "silver"
    if (u.hour, u.minute) == (10, 15): return m + "_am", "no"
    if (e.hour, e.minute) == (16, 45): return m + "_pm", "yes"
    if (e.hour, e.minute) == (16, 0): return m + "_1615", "no"
    return m + "_other", "no"


def bets(t0=20.0, stake=2.5, until=45.0, live=("gold_am", "gold_pm", "silver_pm"), slip=0.0):
    B = []
    for r in sorted(T.values(), key=lambda r: (r["o"], r["t"])):
        l, side = leg(r)
        if l not in live: continue
        n, p, _ = walk_from(r["tr"], side, t0, stake, until=until)
        if not n or n * p < stake / 2: continue
        p = min(.99, p + slip); w = r["res"] == side; d = dt.datetime.fromtimestamp(r["o"], ET).date()
        B.append(dict(t=r["t"], leg=l, day=str(d), win=w, p=p, n=n, pnl=n * (w - p) - fee(p, n), cost=n * p, o=r["o"]))
    return B


def st(B):
    if not B: return {"n": 0}
    e, lo, hi, z = boot([b["pnl"] for b in B], [b["cost"] for b in B], [b["day"] for b in B])
    return dict(n=len(B), days=len({b["day"] for b in B}), won=round(float(np.mean([b["win"] for b in B])), 3), price=round(float(np.mean([b["p"] for b in B])), 3),
                per1=round(e, 3), lo=round(lo, 3), hi=round(hi, 3), p0=round(z, 4))


if __name__ == "__main__":
    P = {"find Aug 3-Nov 18": ("2026-08-03", "2026-11-18"), "after Nov 19-Dec 18": ("2026-11-19", "2026-12-18")}
    B = bets(); cut = lambda B, k: [b for b in B if P[k][0] <= b["day"] <= P[k][1]]
    out = {"base": {k: st(cut(B, k)) for k in P}}
    out["by leg"] = {k: {l: st([b for b in cut(B, k) if b["leg"] == l]) for l in ("gold_am", "gold_pm", "silver_pm", )} for k in P}
    out["paper-only legs"] = {k: {l: st(cut(bets(live=(l,)), k)) for l in ("silver_am", "silver_1615")} for k in P}
    out["arrive at second"] = {k: {s: st(cut(bets(t0=s, until=max(45, s + 1)), k)) for s in (0, 5, 10, 20, 30, 40)} for k in P}
    out["bet size"] = {k: {s: st(cut(bets(stake=s), k)) for s in (2.5, 15, 50, 200)} for k in P}
    out["1c / 2c worse"] = {k: {s: st(cut(bets(slip=s), k)) for s in (.01, .02, .04)} for k in P}
    # how many separate bets: gold and silver at 16:45 end the same way how often?
    by = collections.defaultdict(dict)
    for b in B: by[b["day"]][b["leg"]] = b
    both = [d for d in by.values() if "gold_pm" in d and "silver_pm" in d]
    out["pm pair"] = {"days with both": len(both), "same result": round(float(np.mean([d["gold_pm"]["win"] == d["silver_pm"]["win"] for d in both])), 3)}
    # days that carry it
    for k in P:
        D = collections.Counter()
        for b in cut(B, k): D[b["day"]] += b["pnl"]
        s = sorted(D.values(), reverse=True); out.setdefault("days", {})[k] = {"days": len(s), "net": round(sum(s), 2), "without best 3": round(sum(s[3:]), 2), "without best 5": round(sum(s[5:]), 2), "up days": sum(x > 0 for x in s)}
    out["by month"] = {m: st([b for b in B if b["day"][:7] == m]) for m in ("2026-08", "2026-09", "2026-10", "2026-11", "2026-12")}
    out["by weekday"] = {w: st([b for b in B if dt.date.fromisoformat(b["day"]).weekday() == i]) for i, w in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri"))}
    hol = {"2026-09-07", "2026-10-12", "2026-11-11", "2026-11-26", "2026-11-27", "2026-08-31"}
    out["bank holidays US / UK"] = st([b for b in B if b["day"] in hol]); out["no holidays"] = st([b for b in B if b["day"] not in hol])
    g = lambda hhmm, m: [(r["res"] == "no") for r in T.values() if m in r["t"] and dt.datetime.fromtimestamp(r["o"], ET).strftime("%Y-%m-%d") in ("2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30") and dt.datetime.fromtimestamp(r["o"], ET).strftime("%H:%M") == hhmm]
    out["clock change week, fell"] = {f"{m} {h}": [int(sum(g(h, m))), len(g(h, m))] for m in ("GOLD", "SILVER") for h in ("05:15", "06:15")}
    # is anybody else already doing it? share of all early buying that is on our side, and how much of it comes before the bot's second 20
    M = collections.defaultdict(list)
    for r in T.values():
        l, side = leg(r)
        if l not in ("gold_am", "gold_pm", "silver_pm") or not r["tr"]: continue
        a = [(float(x[0]), float(x[3])) for x in r["tr"] if x[1] == side]; M[dt.datetime.fromtimestamp(r["o"], ET).strftime("%Y-%m")].append((sum(c for _, c in a), sum(float(x[3]) for x in r["tr"]), sum(c for s, c in a if s < 20)))
    out["the crowd"] = {m: {"windows": len(v), "share of the first 45 s on our side": round(float(np.mean([a / b for a, b, _ in v])), 3), "contracts on our side before second 20, middle": round(float(np.median([c for *_, c in v])))} for m, v in sorted(M.items())}
    json.dump(out, open(f"{HERE}/clock_tape.json", "w"), indent=1)
    for k, v in out.items(): print("##", k); [print("  ", a, b) for a, b in v.items()] if isinstance(v, dict) else print(v)
