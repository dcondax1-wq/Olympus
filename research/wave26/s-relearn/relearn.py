"""s-relearn (PREREG.md): ATLAS with its settings re-picked every quarter, against settings that stay still. -> results.json   (about 2 min)"""
import json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "s-truth"))
import lib as L
import research_search as S

S.KEEP = True
SPL = {"2022-10..2025-12": ("2022-10-01", "2025-12-31"), "2026 Jan-Jun": ("2026-01-01", "2026-06-30"), "2026 Jul-Dec": ("2026-07-01", L.END), "all": ("2022-10-01", L.END)}
LOOK = {"12 months (main)": 12, "6 months": 6, "24 months": 24, "everything so far": 999}


def main():
    G = L.Gen(L.tape())
    got = S.search(G)
    days = np.array(G.d["days"])
    Q = [str(x.date()) for x in pd.date_range("2022-10-01", "2026-10-01", freq="QS")]
    ix = lambda d: int(np.searchsorted(days, d))
    trade_cache = {}

    def tr(m, i, a, z):
        if (m, i) not in trade_cache:
            trade_cache[(m, i)] = got[m][1](got[m][0].all[i][2])
        return [u for u in trade_cache[(m, i)] if a <= u["day"] < z]
    # per version: cumulative n, R, R^2 by session -> any window's t at once
    ns = len(days) + 1
    cum = {}
    for m, (B, _) in got.items():
        V = B.all
        c = np.zeros((3, len(V), ns), np.float32)
        for i, (di, r, _) in enumerate(V):
            c[0, i, di + 1], c[1, i, di + 1], c[2, i, di + 1] = 1, r, r * r
        cum[m] = np.cumsum(c, axis=2, dtype=np.float32)

    def look(m, a, z):
        c = cum[m]
        n, s, q = (c[k][:, z] - c[k][:, a] for k in range(3))
        with np.errstate(all="ignore"):
            mean = s / n
            t = mean / np.sqrt(np.maximum(q / n - mean ** 2, 1e-9) * n / (n - 1)) * np.sqrt(n)
        wk = (z - a) / 5
        t[(n / wk < 1) | (n / wk > 5) | ~np.isfinite(t)] = np.nan
        return t, mean
    first = ix(L.SINCE)
    sel, corr = {k: {m: [] for m in L.MEM} for k in LOOK}, {m: [] for m in L.MEM}
    elig = {m: [] for m in L.MEM}
    for q in Q:
        z = ix(q)
        z1 = min(ix(str((pd.Timestamp(q) + pd.DateOffset(months=3)).date())), ix(L.END) + 1)
        for m in L.MEM:
            for k, mo in LOOK.items():
                a = max(first, ix(str((pd.Timestamp(q) - pd.DateOffset(months=mo)).date())) if mo < 900 else first)
                t, _ = look(m, a, z)
                sel[k][m].append(int(np.nanargmax(t)))
                if mo == 12:
                    e = np.flatnonzero(np.isfinite(t))
                    elig[m].append(e)
                    _, nx = look(m, z, z1)
                    nn = cum[m][0][:, z1] - cum[m][0][:, z]
                    f = np.isfinite(t) & (nn >= 5)
                    corr[m].append(round(float(pd.Series(t[f]).rank().corr(pd.Series(nx[f]).rank())), 2) if f.sum() > 20 else None)
    ends = Q[1:] + ["2027-01-01"]

    def stitch(pick):
        T = {m: [u for i, a, z in zip(pick[m], Q, ends) for u in tr(m, i, a, z)] for m in L.MEM}
        return {**T, "BOOK": L.book(T)}
    tab = lambda T: {k: {c: {p: L.st(U, *z, c) for p, z in SPL.items()} for c in ("C1", "CM")} for k, U in T.items()}
    out = {"quarters": Q, "versions": {m: len(got[m][0].all) for m in L.MEM}, "rows": {}, "past_t_vs_next_quarter_rank_corr": corr}
    for k in LOOK:
        out["rows"]["re-learned, " + k] = tab(stitch(sel[k]))
    out["changes"] = {k: {m: sum(a != b for a, b in zip(sel[k][m], sel[k][m][1:])) for m in L.MEM} for k in LOOK}
    out["rows"]["FIXED-START"] = tab(stitch({m: [sel["12 months (main)"][m][0]] * len(Q) for m in L.MEM}))
    out["picks_main"] = {m: [str(got[m][0].all[i][2][0]) for i in sel["12 months (main)"][m]] for m in L.MEM}
    out["rows"]["LIVE"] = tab({**(T := G.all()), "BOOK": L.book(T)})
    rng = np.random.default_rng(3)
    rnd = [tab(stitch({m: [int(rng.choice(e)) for e in elig[m]] for m in L.MEM})) for _ in range(200)]
    out["AVERAGE"] = {}
    for k in (*L.MEM, "BOOK"):
        for c in ("C1", "CM"):
            for p in SPL:
                x = np.array([r[k][c][p].get("mo", 0) for r in rnd])
                me = out["rows"]["re-learned, 12 months (main)"][k][c][p].get("mo", 0)
                out["AVERAGE"][f"{k} {c} {p}"] = {"mean_mo": round(float(x.mean())), "p95_mo": round(float(np.percentile(x, 95))), "p_main": round((1 + int((x >= me).sum())) / 201, 3)}
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    for k, r in out["rows"].items():
        for m in ("BOOK", *L.MEM):
            print(k, m, {c: {p: (x.get("mo"), x.get("pf"), x.get("dd"), x.get("n")) for p, x in r[m][c].items()} for c in ("C1", "CM")})
    print({k: v for k, v in out["AVERAGE"].items() if k.startswith("BOOK")}); print(out["changes"], corr)


main()
