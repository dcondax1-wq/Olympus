"""Families A, A2, B, B2 (see PREREG.md).  python study_ab.py [final rule rule ...]"""
import statistics as S
from lib import *
ST = stations(); FINAL = len(sys.argv) > 1 and sys.argv[1] == "final"
HOURS = {"evening": -5, "morning": 8}


def table(ms):
    """one row an event and decision time: the market's centre and width, the blend, the settled value"""
    out = []
    for e, v in events(ms).items():
        m = v[0]; s = ST.get(m["stn"])
        if not s or s.abroad: continue
        val = next((x["val"] for x in v if x["val"] is not None), None); c = s.cli.get(m["day"], (None, None))[m["kind"] == "n"]
        if val is None and isinstance(c, (int, float)): val = float(c)
        if val is None: continue
        for w, h in HOURS.items():
            t = day0(m["stn"], m["day"]) + h * 3600; qs = [quote(x, t, 4 * 3600) for x in v]; c = centre(v, qs); b = s.blend(m["kind"], m["day"], t)
            if c: out.append(dict(ms=v, w=w, t=t, qs=qs, mu=c[0], sd=c[1], p=c[2], b=b, val=val, day=m["day"], k=m["kind"], stn=m["stn"], s=m["s"]))
    return out


def per(B, k=None):
    f = lambda a, z: stat([b for b in B if a <= b["day"] < z])
    if FINAL: return dict(final=f(FINAL_START, "2027"), final_a=f(FINAL_START, "2026-12-05"), final_b=f("2026-12-05", "2027"))
    return dict(fit=f("2026", FIT_END), check=f(FIT_END, FINAL_START), check_a=f(FIT_END, "2026-10-08"), check_b=f("2026-10-08", FINAL_START))


def main():
    R = table(load()); old = R
    if FINAL: R = table(load(True)); print("final rows", len(R))
    par = {}; info = {}
    for w in HOURS:
        r = [x for x in old if x["w"] == w and x["k"] == "x" and x["day"] < FIT_END and x["b"] and x["b"][1] == x["b"][1]]
        e2 = np.array([(x["val"] - x["mu"]) ** 2 for x in r]); x2 = np.array([x["b"][1] ** 2 for x in r]); cap = np.quantile(e2, .98); e2 = np.minimum(e2, cap)
        a1 = max(0, np.cov(e2, x2)[0, 1] / x2.var()); a0 = max(.3, e2.mean() - a1 * x2.mean()); par[w] = (a0, a1)
        info[w] = dict(n=len(r), a0=round(a0, 3), a1=round(a1, 4), corr_err_spread=round(float(np.corrcoef(np.sqrt(e2), np.sqrt(x2))[0, 1]), 3), market_width=round(float(np.mean([x["sd"] for x in r])), 2),
                       true_error=round(float(np.sqrt(e2.mean())), 2), corr_width_spread=round(float(np.corrcoef([x["sd"] for x in r], np.sqrt(x2))[0, 1]), 3), corr_err_width=round(float(np.corrcoef(np.sqrt(e2), [x["sd"] for x in r])[0, 1]), 3),
                       blend_rmse=round(float(np.sqrt(np.mean([(x["val"] - x["b"][0]) ** 2 for x in r]))), 2), market_rmse=round(float(np.sqrt(np.mean([(x["val"] - x["mu"]) ** 2 for x in r]))), 2))
    B = collections.defaultdict(list); hist = collections.defaultdict(list)
    allr = sorted(old + (R if FINAL else []), key=lambda x: x["t"])
    for x in allr: hist[x["s"], x["w"]].append((x["day"], x["mu"] - x["val"], x["b"][1] if x["b"] else float("nan")))
    fitb = {}
    for (s, w), h in hist.items():
        v = [z[1] for z in h if "2026-05" <= z[0] < FIT_END]
        if len(v) >= 30: fitb[s, w] = float(np.mean(v))
    for x in R:
        w, k = x["w"], x["k"]; n = f"{w} {'high' if k == 'x' else 'low'}"; d = str(dt.date.fromisoformat(x["day"]) - dt.timedelta(1 if w == "evening" else 0)); h = [z for z in hist[x["s"], w] if z[0] < d]
        if x["b"] and x["b"][1] == x["b"][1]:
            p = buckets(x["ms"], x["mu"], math.sqrt(par[w][0] + par[w][1] * x["b"][1] ** 2))
            for g in (.03, .06): B[f"A spread {n} gap {g*100:.0f}c"] += pick(x["ms"], p, x["qs"], x["t"], g, "A")
            y = [z[2] for z in h[-60:] if z[2] == z[2]]
            if len(y) >= 15:
                lo, hi = np.quantile(y, [1 / 3, 2 / 3]); z = "calm" if x["b"][1] <= lo else "wild" if x["b"][1] > hi else None; i = int(np.argmax(x["p"]))
                if z:
                    for side in ("yes", "no"):
                        b = bet(x["ms"][i], side, x["qs"][i], x["t"], "A2")
                        if b: B[f"A2 {z} {n} favourite {side}"].append(b)
        for N in (15, 30, 60):
            v = [z[1] for z in h[-N:]]
            for g in (.03, .06):
                key = f"B own bias {N}d {w} gap {g*100:.0f}c"; B[key]
                if len(v) >= max(10, N // 2): B[key] += pick(x["ms"], buckets(x["ms"], x["mu"] - np.mean(v), x["sd"]), x["qs"], x["t"], g, "B")
        if (x["s"], w) in fitb and x["day"] >= FIT_END and x["day"][5:7] in ("09",): B[f"B2 summer bias {w} gap 3c"] += pick(x["ms"], buckets(x["ms"], x["mu"] - fitb[x["s"], w], x["sd"]), x["qs"], x["t"], .03, "B2")
    keep = sys.argv[2:]
    out = {k: per(v) for k, v in B.items() if not keep or k in keep}
    bias = {f"{s} {w}": round(v, 2) for (s, w), v in fitb.items()}
    json.dump(dict(info=info, bias_fit=bias, rules=out), open(f"{HERE}/{'final' if FINAL else 'result'}_ab.json", "w"), indent=0)
    pickle.dump({k: v for k, v in B.items() if not keep or k in keep}, open(f"{W}/bets_ab{'_final' if FINAL else ''}.pkl", "wb"))
    print(json.dumps(info)); print(bias)
    for k, v in sorted(out.items()): print(f"{k:38s}", *(f"{a}: n{z['n']} {z.get('roi', 0)*100:+.1f}% {[round(q*100, 1) for q in z.get('ci', [])]}" for a, z in v.items()))


if __name__ == "__main__": main()
