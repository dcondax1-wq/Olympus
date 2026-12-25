"""Addendum C: price-only look-alikes and one-minute-late entry for every main trade. python -X utf8 control.py run | show"""
import glob, os, sys, time, warnings
import numpy as np, pandas as pd
import lab, stats
L, MC = lab.L, lab.MC


def feats(D):
    c, o = D.c, D.o; lag = lambda k: c - np.r_[np.full(min(k, D.n), o[0]), c[:-k]][:D.n]
    hi, lo = np.maximum.accumulate(D.h), np.minimum.accumulate(D.l)
    pos = np.where(hi > lo, (2 * c - hi - lo) / np.maximum(hi - lo, 1e-9), 0.0)      # -1 low .. +1 high; every feature flips sign with side
    return np.c_[c - o, lag(5), lag(30), c - o[0], pos]


def run(p):
    warnings.filterwarnings("ignore"); t0 = time.time(); T = pd.read_pickle(p)["tr"]; T = T[T["var"] == "main"].reset_index(drop=True)
    coin, sess, y = T.coin[0], T.sess[0], int(T.year[0]); lo = pd.Timestamp(f"{y}-01-01") - pd.Timedelta(days=75); hi = pd.Timestamp(f"{y}-12-31") + pd.Timedelta(days=50)
    days = L.guard(lab.load_days(coin, sess, str(lo.date()), str(hi.date()), lab.scale())); ix = {D.date: i for i, D in enumerate(days)}
    X = np.concatenate([feats(D) for D in days]); di = np.repeat(np.arange(len(days)), [D.n for D in days]); row = np.concatenate([np.arange(D.n) for D in days])
    mn = np.concatenate([(D.hm // 100) * 60 + D.hm % 100 for D in days]); dn = pd.to_datetime([D.date for D in days]).to_numpy().astype("datetime64[D]").astype(int)
    st = np.r_[0, np.cumsum([D.n for D in days])]; out = []
    for r in T.itertuples():
        d = ix[r.day]; m0 = (r.hm // 100) * 60 + r.hm % 100; a, b = np.searchsorted(dn, [dn[d] - 45, dn[d] + 46])
        s = slice(st[a], st[b]); q = np.flatnonzero((np.abs(mn[s] - m0) <= 30) & (di[s] != d)) + st[a]
        f = r.side * X[st[d] + r.row]; sd = X[q].std(0) + 1e-9; best = []
        for sg in (1, -1):
            e = (((sg * X[q] - f) / sd) ** 2).sum(1); k = np.argpartition(e, min(25, len(e) - 1))[:25]; best += [(e[z], sg, q[z]) for z in k]
        g, used = [], set()
        for _, sg, z in sorted(best):                                  # 5 closest, one per day
            if di[z] in used:
                continue
            v = lab.replay(days[di[z]], int(row[z]), r, sg)[0]
            if v == v:
                g.append(v); used.add(di[z])
            if len(g) == 5:
                break
        D = days[d]; tk = None if r.tgt_kind is None else (("R", 2.0) if r.tgt_kind == "R" else ("px", r.target))
        x = L.sim(D, r.row + 1, r.side, r.stop, tk, None if r.hold is None or r.hold != r.hold else int(r.hold)) if r.row + 2 < D.n else None
        out.append((np.mean(g) if g else np.nan, np.nan if x is None else lab.gross(x), np.nan if x is None else x["r"]))
    T[["twin", "late_g", "late_r"]] = np.array(out); os.makedirs(f"{MC}/ct", exist_ok=True)
    T[["sid", "coin", "sess", "year", "day", "g", "r", "twin", "late_g", "late_r"]].to_pickle(f"{MC}/ct/{os.path.basename(p)}"); print(os.path.basename(p), len(T), f"{time.time() - t0:.0f}s", flush=True)


def show():
    import json
    from math import erf
    T = pd.concat([pd.read_pickle(p) for p in glob.glob(f"{MC}/ct/*.pkl")]); T = T[(T.sid != "D12") | (T.coin == "ETHUSDT")]; T["k"] = T.day + T.sess; res = {}
    era = lambda x, a, b: f"{x.g[(x.year >= a) & (x.year <= b)].mean():+.3f} / {x.r[(x.year >= a) & (x.year <= b)].mean():+.3f}"
    W = ["| rule | trades (all sessions) | R before, rule | R before, price twins | flow adds (t, p) | flow adds US / EU+ASIA | one minute late, R before / after (US) | 2020-22 | 2023-24 | 2025-26 |", "|" + "---|" * 10]
    order = [r["id"] for r in json.load(open(f"{lab.HERE}/results.json"))["rules"]]
    for sid in order:
        x = T[(T.sid == sid.rstrip("P")) & T.twin.notna()]
        if not len(x): continue
        d = x.g - x.twin; t = d.mean() / stats.cl_se(d, x.k); p = .5 * (1 - erf(t / 2 ** .5)); u = x.sess == "US"
        res[sid] = {"n": len(x), "g": x.g.mean(), "twin": x.twin.mean(), "adds": d.mean(), "t": t, "p": p, "adds_us": d[u].mean(), "adds_rep": d[~u].mean(), "late_g_us": x.late_g[u].mean(), "late_r_us": x.late_r[u].mean(),
                    "eras_g_net": {e: [x.g[(x.year >= a) & (x.year <= b)].mean(), x.r[(x.year >= a) & (x.year <= b)].mean()] for e, a, b in (("2020-22", 2020, 2022), ("2023-24", 2023, 2024), ("2025-26", 2025, 2026))}}
        q = res[sid]; W.append(f"| {sid} | {q['n']} | {q['g']:+.3f} | {q['twin']:+.3f} | {q['adds']:+.3f} ({t:.1f}, {p:.4f}) | {q['adds_us']:+.3f} / {q['adds_rep']:+.3f} | {q['late_g_us']:+.3f} / {q['late_r_us']:+.3f} | {era(x, 2020, 2022)} | {era(x, 2023, 2024)} | {era(x, 2025, 2026)} |")
    json.dump(res, open(f"{lab.HERE}/control.json", "w"), indent=1, default=float); open(f"{lab.HERE}/tables_control.md", "w").write("\n".join(W) + "\n"); print("\n".join(W))


if __name__ == "__main__":
    if sys.argv[1] == "show": show()
    else:
        fs = sys.argv[2:] or sorted(glob.glob(f"{MC}/tr/*.pkl"))
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(3) as ex: list(ex.map(run, [f for f in fs if not os.path.exists(f"{MC}/ct/{os.path.basename(f)}")]))
