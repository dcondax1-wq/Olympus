"""K8's full bet list at the real +20 s price (public trades Aug 3 - Dec 24, the cloud paper record for Dec 28), and what is left after honest cuts. -> k8_bets.csv, k8hist.json"""
import csv, json, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import *
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); sys.path.insert(0, ROOT)
from tools import kalshi_k8_feed as KF
from engine import kalshi_adapt as KA
LIVE = ("gold_0530_down", "gold_1700_up", "silver_1700_up")
def table():
    T = KF.tape(); T.update(KA.read_tape(os.path.join(ROOT, "research/kalshi_k8_cond/data/tape.jsonl"))); R = []
    for b in KF.bets(T, last=D.date(2026, 12, 24)):
        leg = b.get("leg") or b.get("id"); R.append(dict(day=str(b["day"]), leg=leg, price=b["price"], n=b["n"], won=bool(b["won"]), src="tape"))
    have = {(r["day"], r["leg"]) for r in R}; L = json.load(open(os.path.join(ROOT, "research/kalshi_cloud/ledger.json")))["rows"]; res = {x["of"]: x for x in L if x["kind"] == "result"}
    for x in L:
        if x["kind"] == "bet" and (x["day"], x["leg"]) not in have and x["key"] in res and res[x["key"]]["result"] in ("won", "lost"): R.append(dict(day=x["day"], leg=x["leg"], price=x["price"], n=x["n"], won=res[x["key"]]["result"] == "won", src="cloud paper"))
    for r in R: r["pnl"] = round((r["n"] if r["won"] else 0) - r["n"] * r["price"] - feec(r["price"], r["n"]), 2); r["live"] = r["leg"] in LIVE
    return sorted(R, key=lambda r: (r["day"], r["leg"]))
def S(R):
    if not R: return dict(n=0)
    b = boot([r["pnl"] for r in R], [r["n"] * r["price"] + feec(r["price"], r["n"]) for r in R], [r["day"] for r in R]); eq = np.cumsum([r["pnl"] for r in R]); dd = float((np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]).max())
    m = max(1, (D.date.fromisoformat(R[-1]["day"]) - D.date.fromisoformat(R[0]["day"])).days + 1) / 30.44
    return dict(b, won=round(float(np.mean([r["won"] for r in R])), 4), price=round(float(np.mean([r["price"] for r in R])), 4), net=round(float(eq[-1]), 2), month=round(float(eq[-1]) / m, 2), worst_drop=round(dd, 2))
if __name__ == "__main__":
    R = table(); L = [r for r in R if r["live"]]; blk = lambda R, a, b: [r for r in R if a <= r["day"] <= b]; out = {}
    with open(HERE + "/k8_bets.csv", "w", newline="") as fh: w = csv.DictWriter(fh, ["day", "leg", "live", "price", "n", "won", "pnl", "src"]); w.writeheader(); w.writerows(R)
    N = blk(L, *NEW); out["live 3 FIND"], out["live 3 NEW"], out["live 3 all"] = S(blk(L, *FIND)), S(N), S(L)
    for a, b in (("2026-08", "2026-08-31"), ("2026-09", "2026-09-30"), ("2026-10", "2026-10-31"), ("2026-11", "2026-11-30"), ("2026-12", "2026-12-31")): out["live 3 " + a] = S(blk(L, a, b))
    for l in sorted({r["leg"] for r in R}): out[l + " FIND"], out[l + " NEW"] = S([r for r in blk(R, *FIND) if r["leg"] == l]), S([r for r in blk(R, *NEW) if r["leg"] == l])
    day = {}
    for r in N: day[r["day"]] = day.get(r["day"], 0) + r["pnl"]
    best = sorted(day, key=lambda d: -day[d])[:5]; out["NEW without its 5 best days"] = S([r for r in N if r["day"] not in best])
    ev = {}
    for r in N:
        if "1700" in r["leg"] and (r["day"] not in ev or r["price"] < ev[r["day"]]["price"]): ev[r["day"]] = r
    out["NEW, one bet an evening (the cheaper of gold and silver)"] = S(sorted([r for r in N if "0530" in r["leg"]] + list(ev.values()), key=lambda r: r["day"]))
    g = np.random.default_rng(1); obs = sum(r["pnl"] for r in N); ds = sorted({r["day"] for r in N}); sim = np.zeros(20000)          # no edge: wins as often as the price says, gold and silver in one evening share the draw
    for d in ds:
        for grp in ([r for r in N if r["day"] == d and "0530" in r["leg"]], [r for r in N if r["day"] == d and "1700" in r["leg"]]):
            u = g.random(20000)
            for r in grp: sim += np.where(u < r["price"], r["n"], 0) - r["n"] * r["price"] - feec(r["price"], r["n"])
    out["NEW: how often does a clock with no edge do as well"] = round(float((sim >= obs).mean()), 4)
    json.dump(out, open(HERE + "/k8hist.json", "w"), indent=1)
    for k, v in out.items(): print(k, v)
