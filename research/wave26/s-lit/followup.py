"""s-lit addendum A (post hoc).   python -X utf8 research/wave26/s-lit/followup.py -> followup.json"""
import csv, json, os, sys
from multiprocessing import Pool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import study as S  # noqa: E402


def flags(short, long_, cut):
    """day -> True when the mean full-day range of the last `short` days over the last `long_` days sits above `cut` of its own prior 252 values."""
    rg, hist, out = [], [], {}
    for day, s, e in S.M.days:
        x = float(np.mean(rg[-short:]) / np.mean(rg[-long_:])) if len(rg) >= max(21, long_ + 1) else np.nan
        r = S.pct_rank(hist, x); hist.append(x); out[str(day)] = bool(r > cut)
        h, l = S.M.h[s:e], S.M.l[s:e]
        if len(h) > 200 and h.max() > l.min(): rg.append(float(h.max() - l.min()))
    return out


V = {"base rule 5/20, 67%": (5, 20, 2 / 3), "cut 60%": (5, 20, .6), "cut 75%": (5, 20, .75), "cut 80%": (5, 20, .8), "3/20": (3, 20, 2 / 3), "10/20": (10, 20, 2 / 3), "5/10": (5, 10, 2 / 3), "5/40": (5, 40, 2 / 3)}


def main():
    keys = [S.key(z) for z in S.C]; F = {n: flags(*v) for n, v in V.items()}
    with Pool(3) as p:
        res = dict(p.imap_unordered(S.job, [("LIVE", {})] + [(n, {"skip_keys": [list(k) for k in keys if f[k[0]]]}) for n, f in F.items()]))
    L = res["LIVE"]; days = [t[0] for t in L]; pnl = np.array([t[3] for t in L]); live = {s: S.summ(days, list(pnl), s) for s in S.SPANS}
    out = {"live": live, "A1": {}}
    for n in V:
        st = {s: S.summ([t[0] for t in res[n]], [t[3] for t in res[n]], s) for s in S.SPANS}; out["A1"][n] = {**S.judge(st, live), "stats": st}
    base = "base rule 5/20, 67%"; m = np.array([F[base][d] for d in days]); half = pnl * np.where(m, .5, 1)
    st = {s: S.summ(days, list(half), s) for s in S.SPANS}; out["A1"]["half size"] = {**S.judge(st, live), "stats": st}
    out["evals"] = {n: {s: S.evals(res[n], s) for s in ("H1", "H2", "REF")} for n in ("LIVE", base)}
    sp = np.array([S.span(d) for d in days]); rng = np.random.default_rng(27)
    def two(keep_by):                                            # worse-half kept share and worse-half bad-week cut, trade-level removal
        k, c = [], []
        for h in ("H1", "H2"):
            i = sp == h; q = pnl[i] * keep_by[h]; w = wk[h]; a, b = np.bincount(w, q), np.bincount(w, pnl[i])
            k.append(q.sum() / pnl[i].sum()); c.append(1 - a[a < 0].sum() / b[b < 0].sum())
        return min(k), min(c)
    wk = {h: np.unique([S.week(d) for d, x in zip(days, sp) if x == h], return_inverse=True)[1] for h in ("H1", "H2")}
    real = two({h: ~m[sp == h] for h in wk}); R = np.array([two({h: ~np.roll(m[sp == h], int(rng.integers(1, (sp == h).sum()))) for h in wk}) for _ in range(5000)])
    out["A1_chance"] = {"worse_half_kept": round(100 * real[0]), "worse_half_bad_cut": round(100 * real[1]), "p_alone": round(float(((R[:, 0] >= real[0]) & (R[:, 1] >= real[1])).mean()), 3), "times_37_looks": None}
    out["A1_chance"]["times_37_looks"] = min(1., round(37 * out["A1_chance"]["p_alone"], 2))
    FZ = S.setup_features(S.day_features()); ok = []
    for n, (_, fn) in S.RULES.items():
        s = np.array([fn(FZ[(t[0], t[1], t[2])]) for t in L]); k, c = two({h: np.where(s[sp == h], .5, 1) for h in wk})
        if k >= .8 and c >= 1 / 3: ok.append(n)
    out["A2_half_size_pass"] = ok; g = {}
    for a in (.33, .5, .67, .8):
        for b in (0, .1, .2, .33):
            hit = 0
            for _ in range(2000):
                fl = rng.random(len(pnl)) < np.where(pnl > 0, b, a); k, c = two({h: ~fl[sp == h] for h in wk}); hit += k >= .8 and c >= 1 / 3
            g[f"skips {round(100*a)}% of losers, {round(100*b)}% of winners"] = round(hit / 20, 1)
    out["A3_pass_pct"] = g
    r = np.array([t[4] for t in L]); i = sp != "REF"; sd = float(r[i].std()); out["A4"] = {"sd_R_2026": round(sd, 2), "mean_R_2026": round(float(r[i].mean()), 2), "trades_needed": {f"+{x}R": int(np.ceil((2.487 * sd / x) ** 2)) for x in (.2, .3, .5)}}
    took = {r["day"] for r in csv.DictReader(open("research/discretion/d-review/trades_labeled.csv", encoding="utf-8")) if r["bot"] == "LIT" and r["src"] != "backtest"}; fr = [t for t in L if S.span(t[0]) == "FRESH"]
    out["A5"] = {"replay_trades": len(fr), "bot_or_paper_took": sum(t[0] in took for t in fr), "not_taken_R": round(sum(t[4] for t in fr if t[0] not in took), 1), "taken_R": round(sum(t[4] for t in fr if t[0] in took), 1)}
    json.dump(out, open(os.path.join(HERE, "followup.json"), "w"), indent=1, default=lambda x: x.item()); return out


if __name__ == "__main__":
    o = main()
    for n, r in [("LIVE", {"stats": o["live"], "verdict": "", "lit_rule": 0})] + list(o["A1"].items()):
        print(f"{n:22s}", r["verdict"], int(r["lit_rule"]), {s: (x["n"], x["net"], x["pf"], x["dd"], x["badsum"]) for s, x in r["stats"].items()})
    for k in ("evals", "A1_chance", "A2_half_size_pass", "A3_pass_pct", "A4", "A5"): print(k, json.dumps(o[k]))
