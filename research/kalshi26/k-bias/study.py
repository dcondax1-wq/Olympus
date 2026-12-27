"""k-bias, step 3.  python study.py pick     -> pick.json (reads the older part only)
                    python study.py check    -> results.json, bets.json (the newer part, once)
Rules: PREREG.md. Only the ask is ever paid; nothing after the decision hour is used except the next hour's opening ask, which can only make the bet worse."""
import bisect, collections, gzip, json, math, sys
from statistics import NormalDist
import numpy as np
from common import *
N = NormalDist(); H = 3600
NOV5 = calendar.timegm((2026, 11, 5, 0, 0, 0))
BANDS = [(.03, .10), (.10, .25), (.25, .50), (.50, .75), (.75, .90), (.90, .9701)]
fee = lambda p, m: math.ceil(.07 * m * p * (1 - p) * 1e4 - 1e-9) / 1e4
norm = lambda w: " ".join(sorted(x.strip().lower() for x in w.replace("(", "/").replace(")", "").split("/") if x.strip()))


def rows(fn):
    try: return [json.loads(l) for l in gzip.open(f"{OUT}/{fn}", "rt")]
    except FileNotFoundError: return []


def load():
    fees = json.load(open(f"{OUT}/fees.json")); K = {}
    for fn in (os.environ.get("KBIAS_HIST", "hist_pick.json.gz"), "candles.json.gz"):
        if os.path.exists(f"{OUT}/{fn}"): K.update(json.load(gzip.open(f"{OUT}/{fn}", "rt")))
    A = {}
    for fn in ("live.jsonl.gz", "hist.jsonl.gz"):
        for m in rows(fn): A.setdefault(m["t"], m)
    return A, K, fees


DEC8 = calendar.timegm((2026, 12, 8, 5, 0, 0))
def part(m): return ("pick" if m["ct"] < NOV5 else "check") if m["k"].startswith("say") else None if m["ct"] < NOV5 else "pick" if m["ct"] < DEC8 else "check"


def quote(k, t):
    """(bid, ask, next hour's opening bid, opening ask) at t"""
    T = sorted(map(int, k)); i = bisect.bisect_right(T, t) - 1
    if i < 0: return None
    b, a = k[str(T[i])][1], k[str(T[i])][3]
    if b is None or a is None or not 0 < b < a < 1 or a - b > .0601: return None
    nb, na = b, a
    if i + 1 < len(T) and T[i + 1] - t <= H + 1: nb, na = k[str(T[i + 1])][0], k[str(T[i + 1])][2]
    return b, a, nb, na, T[i]


def first_book(m, k):
    """the first full hour, at least one hour after the open, with both sides quoted and a spread of 6c or less"""
    for t in sorted(map(int, k)):
        b, a = k[str(t)][1], k[str(t)][3]
        if m["ot"] + H <= t < m["ct"] and b and a and 0 < b < a < 1 and a - b <= .0601: return t


def words(A):
    """each word's own record: series -> word -> [(event closed, said)]"""
    end = {}; W = collections.defaultdict(list)
    for m in A.values():
        if m["k"].startswith("say"): end[m["e"]] = max(end.get(m["e"], 0), max(m["ct"], m["sts"] or 0))
    for m in A.values():
        if m["k"].startswith("say") and m["word"]: W[(m["s"], norm(m["word"]))].append((end[m["e"]], m["res"] == "yes", m["e"]))
    for v in W.values(): v.sort()
    return W


def bets(which):
    A, K, fees = load(); W = words(A); out = []; look = collections.Counter()
    for tk, k in K.items():
        m = A.get(tk)
        if not m or not k or part(m) != which: continue
        look[m["k"]] += 1
        mult = fees.get(m["s"], [0, 1])[1]
        D = dec_times(m); fb = first_book(m, k)
        if fb: D["first hour with a real book"] = fb
        for T, t in D.items():
            if T.endswith("day in its name") and T[:4] != "8 AM" and t > max(map(int, k)) + 30 * H: continue
            q = quote(k, t)
            if not q: continue
            b, a, nb, na, qt = q; mid = (a + b) / 2; y = m["res"] == "yes"
            past = [(r, e) for c, r, e in W.get((m["s"], norm(m["word"])), []) if c <= t and e != m["e"]] if m["k"].startswith("say") else []
            fair = (sum(r for r, _ in past) + 4 * mid) / (len(past) + 4) if len(past) >= 4 else None
            for side, p, won in (("yes", max(a, na) if na else None, y), ("no", max(1 - b, 1 - nb) if nb else None, not y)):
                if p is None or not .03 - 1e-9 <= p < .9701: continue
                p = round(p, 4); fe = fee(p, mult)
                out.append(dict(t=tk, e=m["e"], s=m["s"], k=m["k"], T=T, side=side, at=int(t), p=p, fee=fe, won=int(won), pnl=round(won - p - fe, 4), day=time.strftime("%Y-%m-%d", time.gmtime(m["ct"] - 5 * H)),
                                mid=round(mid, 4), n=len(past), gap=None if fair is None else round((fair if side == "yes" else 1 - fair) - p - fe, 4)))
    return out, look


def se(R, key):
    p = np.array([r["pnl"] for r in R]); u, ix = np.unique([r[key] for r in R], return_inverse=True); g = np.bincount(ix, p - p.mean())
    return math.sqrt(float((g ** 2).sum()) * len(u) / max(1, len(u) - 1)) / len(p)


def stat(R):
    if not R: return {"n": 0}
    p = np.array([r["pnl"] for r in R]); c = np.array([r["p"] + r["fee"] for r in R]); w = np.array([r["won"] for r in R]); q = np.array([r["p"] for r in R])
    s = max(se(R, "e"), se(R, "day"), math.sqrt(float((q * (1 - q)).sum())) / len(p))
    u, ix = np.unique([r["e"] for r in R], return_inverse=True); P, C = np.bincount(ix, p), np.bincount(ix, c); j = np.random.default_rng(26).integers(0, len(u), (4000, len(u))); b = P[j].sum(1) / C[j].sum(1)
    x = np.cumsum(p[np.argsort([r["at"] for r in R], kind="stable")]); streak = mx = 0
    for r in sorted(R, key=lambda r: r["at"]): streak = 0 if r["won"] else streak + 1; mx = max(mx, streak)
    return dict(n=len(R), events=len(u), days=len({r["day"] for r in R}), won=round(float(w.mean()), 4), price=round(float(q.mean()), 4), cents=round(float(p.mean()) * 100, 2), per1=round(float(p.sum() / c.sum()), 4),
                lo=round(float(np.percentile(b, 2.5)), 4), hi=round(float(np.percentile(b, 97.5)), 4), t=round(float(p.mean() / s), 2), streak=mx, fall=round(float((np.maximum.accumulate(np.r_[0, x]) - np.r_[0, x]).max()), 2))


def cells(B):
    C = collections.defaultdict(list)
    for r in B:
        bd = next(f"{round(a*100)}-{round(b*100)}c" for a, b in BANDS if a - 1e-9 <= r["p"] < b)
        C[f"{r['k']} | {r['T']} | buy {r['side'].upper()} | {bd}"].append(r); C[f"{r['k']} | {r['T']} | buy {r['side'].upper()} | all prices"].append(r)
        if r["k"].startswith("say"): C[f"say: all four | {r['T']} | buy {r['side'].upper()} | {bd}"].append(r); C[f"say: all four | {r['T']} | buy {r['side'].upper()} | all prices"].append(r)
        if r["gap"] is not None:
            for th in (.05, .10, .20):
                if r["gap"] >= th: C[f"word record says {round(th*100)}c+ cheap | {r['T']} | buy {r['side'].upper()}"].append(r)
    return C


def family(C):
    el = {k: stat(v) for k, v in C.items() if len(v) >= 40 and len({r["e"] for r in v}) >= 12}
    bar = N.inv_cdf(1 - .05 / max(1, len(el)))
    return el, bar


def placebo(B, runs=200, rho=.2):
    """made-up results from the mid price, one shared luck factor an event: how often would anything be carried?"""
    rng = np.random.default_rng(26); ev = {e: i for i, e in enumerate(sorted({r["e"] for r in B}))}; tk = {t: i for i, t in enumerate(sorted({r["t"] for r in B}))}; hits = tops = 0; top = []
    C = [[i for i in v] for v in ([r["_i"] for r in v] for v in cells(B).values()) if len(v) >= 40 and len({B[i]["e"] for i in v}) >= 12]
    p = np.array([r["p"] for r in B]); fe = np.array([r["fee"] for r in B]); mid = np.array([r["mid"] for r in B]); yes = np.array([r["side"] == "yes" for r in B]); E = np.array([ev[r["e"]] for r in B]); K = np.array([tk[r["t"]] for r in B])
    z = np.array([N.inv_cdf(min(.999, max(.001, m))) for m in mid]); bar = N.inv_cdf(1 - .05 / max(1, len(C)))
    for _ in range(runs):
        x = math.sqrt(rho) * rng.standard_normal(len(ev))[E] + math.sqrt(1 - rho) * rng.standard_normal(len(tk))[K]; y = x < z; w = np.where(yes, y, ~y); pnl = w - p - fe; best = -9
        for ix in C:
            ix = np.asarray(ix); d = pnl[ix]; u, g = np.unique(E[ix], return_inverse=True); q = p[ix]
            s = max(math.sqrt(float((np.bincount(g, d - d.mean()) ** 2).sum()) * len(u) / (len(u) - 1)), math.sqrt(float((q * (1 - q)).sum()))) / len(ix); best = max(best, d.mean() / s)
        top.append(best)
    return dict(runs=runs, share_with_a_false_find=round(float(np.mean(np.array(top) > bar)), 3), best_t_middle=round(float(np.median(top)), 2), best_t_95=round(float(np.percentile(top, 95)), 2))


def calib(B):
    out = {}
    for k in sorted({r["k"] for r in B}):
        R = {}
        for r in sorted((r for r in B if r["k"] == k and r["side"] == "yes"), key=lambda r: r["at"]): R.setdefault(r["t"], r)      # first quote of a market only
        L = []
        for a, b in zip([0, .1, .25, .5, .75, .9], [.1, .25, .5, .75, .9, 1]):
            z = [r for r in R.values() if a <= r["mid"] < b]
            if len(z) >= 15: L.append(dict(band=f"{round(a*100)}-{round(b*100)}c", n=len(z), events=len({r['e'] for r in z}), price=round(float(np.mean([r["mid"] for r in z])), 3), happened=round(float(np.mean([r["won"] for r in z])), 3)))
        out[k] = L
    return out


if __name__ == "__main__":
    B, look = bets("pick")
    for i, r in enumerate(B): r["_i"] = i
    if sys.argv[1] == "pick":
        C = cells(B); el, bar = family(C)
        T = sorted(({"cell": k, **v, "carried": v["t"] > bar and v["cents"] > 0} for k, v in el.items()), key=lambda x: -x["t"])
        json.dump(dict(at=time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()), markets=dict(look), bets=len(B), defined=len(C), counted=len(el), bar=round(bar, 2), carried=[x["cell"] for x in T if x["carried"]], placebo=placebo(B), calibration=calib(B), cells=T), open(f"{HERE}/pick.json", "w"), indent=1)
        print("markets", dict(look), "bets", len(B), "cells", len(C), "counted", len(el), "bar", round(bar, 2))
        for x in T[:14] + T[-8:]: print(x["cell"], {k: x[k] for k in ("n", "events", "won", "price", "cents", "t", "lo", "hi")}, "CARRIED" if x["carried"] else "")
        print(json.load(open(f"{HERE}/pick.json"))["placebo"])
    if sys.argv[1] == "check":
        P = json.load(open(f"{HERE}/pick.json")); V, look2 = bets("check"); C1, C2 = cells(B), cells(V); best = P["carried"] or [P["cells"][0]["cell"]]
        both = [dict(cell=x["cell"], pick=x, check=stat(C2.get(x["cell"], []))) for x in P["cells"]]
        for x in both: x["survives"] = bool(x["pick"]["carried"] and x["check"].get("lo", -1) > 0)
        def pool(R, side): return stat([r for r in R if r["side"] == side and r["k"].startswith("say")])
        res = dict(at=time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()), pick_markets=P["markets"], check_markets=dict(look2), bets=[len(B), len(V)], defined=P["defined"], counted=P["counted"], bar=P["bar"], carried=P["carried"],
                   survive=[x["cell"] for x in both if x["survives"]], same_sign=sum(1 for x in both if x["check"].get("n", 0) >= 10 and x["check"]["cents"] > 0 and x["pick"]["cents"] > 0),
                   pick_positive=sum(x["pick"]["cents"] > 0 for x in both), placebo=P["placebo"], calibration_pick=P["calibration"], calibration_check=calib(V),
                   blind={w: {s: pool(R, s) for s in ("yes", "no")} for w, R in (("pick", B), ("check", V))}, cells=both)
        json.dump(res, open(f"{HERE}/results.json", "w"), indent=1)
        cell = best[0]; rows_ = sorted([(r, "pick") for r in C1[cell]] + [(r, "check") for r in C2.get(cell, [])], key=lambda x: x[0]["at"])[-1500:]
        json.dump(dict(cell=cell, carried=bool(P["carried"]), note="paper study, one contract a bet; price = the worse of the ask at the decision and the next hour's opening ask",
                       rows=[dict(ticker=r["t"], side=r["side"].upper(), at=time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime(r["at"])), price=r["p"], fee=r["fee"], result=r["won"], day=r["day"], event=r["e"], part=w) for r, w in rows_]), open(f"{HERE}/bets.json", "w"), separators=(",", ":"))
        print("check markets", dict(look2), "bets", len(V), "survive", res["survive"], "same sign", res["same_sign"], "of", res["pick_positive"])
        for x in both[:16]: print(x["cell"], "| PICK", {k: x["pick"][k] for k in ("n", "events", "cents", "t")}, "| CHECK", {k: x["check"].get(k) for k in ("n", "events", "won", "price", "cents", "t", "lo", "hi")})
        print(json.dumps(res["blind"]))
