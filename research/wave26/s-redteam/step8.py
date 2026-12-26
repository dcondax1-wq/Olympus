"""step 8: why the book of four rebuild differs from its claim (C6, C7): trade by trade, then whole micros instead of slices of a micro"""
import json
from step1_rules import *
B = list(csv.DictReader(open(os.path.join(ROOT, "research/foundry/s-combo/book_trades.csv"))))
MAP = {"O5": "C7_O5", "S4-5m": "C5_PO3", "ACDC": "ACDC"}
def split(tr, k="usd"):
    t = table(tr, k); return {p: (t[p]["n"], t[p]["net"], t[p]["pf"]) for p in ("A", "B1", "B2", "F", "2026")}
out = {}; whole = []
for mem in sorted({r["member"] for r in B}):
    th = [r for r in B if r["member"] == mem]; o = {}
    T = []
    for r in th:
        rk = float(r["risk_pts"]); one = float(r["usd"]) / (RISK / (rk * 2))        # dollars per micro behind the claim
        q = int(RISK / (rk * 2)); T.append({"d": dn(r["day"]), "e": int(r["entry_t"]), "s": int(r["side"]), "usd": float(r["usd"]), "w": one * min(40, max(1, q)), "slice": q < 1, "rk": rk, "one": one, "why": r["reason"]})
    o["claimed"] = split(T); o["same trades, whole micros (min 1)"] = split(T, "w")
    o["trades_needing_less_than_1_micro"] = sum(t["slice"] for t in T); whole += [dict(t, mem=mem) for t in T]
    if mem in MAP:
        mine = run(m, signals(m, R[MAP[mem]])); my = {(int(m.T[t["e"]]), t["s"]): t for t in mine}; hit = [(t, my[(t["e"], t["s"])]) for t in T if (t["e"], t["s"]) in my]
        o["mine"] = split(mine); dif = np.array([a["one"] - b["usd1"] for a, b in hit]) if hit else np.zeros(1)
        o["matched"] = len(hit); o["only_claim"] = [(ds(t["d"]), t["s"], round(t["usd"]), t["why"], t["rk"]) for t in T if (t["e"], t["s"]) not in my][:12]
        o["n_only_claim"] = len(T) - len(hit); K = {(t["e"], t["s"]) for t in T}; oo = [t for t in mine if (int(m.T[t["e"]]), t["s"]) not in K]
        o["n_only_mine"] = len(oo); o["only_mine"] = [(ds(t["d"]), t["s"], round(t["usd"]), t["why"], t["risk"]) for t in oo][-12:]; o["only_mine_net"] = split(oo)
        o["per_micro_gap"] = {"median": round(float(np.median(dif)), 2), "same_within_1$": int((abs(dif) < 1).sum()), "sum": round(float(dif.sum()), 1), "worst": sorted([(round(float(a["one"] - b["usd1"]), 1), ds(a["d"]), a["why"], b["why"], a["rk"], b["risk"]) for a, b in hit], key=lambda x: -abs(x[0]))[:8]}
    out[mem] = o; print(mem, json.dumps(o, default=str)[:2600], "\n")
for nm, f in (("book of four", lambda t: 1), ("intraday three", lambda t: t["mem"] != "WVB")):
    x = [t for t in whole if f(t)]; out[nm] = {"claimed": table(x), "whole micros": table(x, "w"), "2026 minus best 3 / 5, whole": [drop(x, n, "2026-01-01", "2026-12-17", "w") for n in (3, 5)]}
    print(nm, json.dumps(out[nm]))
json.dump(out, open("step8.json", "w"), indent=1, default=str)
