"""d-itch analysis (PREREG.md). python analyze.py DAYSROOT [--smoke]  -> stats.json + printed tables. Statistics only."""
import sys, os, json, numpy as np, pandas as pd
from scipy import stats
from scipy.optimize import nnls
ROOT = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(HERE + "/../../..")
SYM = "QQQ NVDA AAPL MSFT AVGO AMZN GOOGL GOOG TSLA META PLTR NFLX AMD COST CSCO MU".split()
F = "bid ask bsz asz bd5 ad5 ofi ofi10 buy sell hbuy hsell nbuy nsell swbuy swsell nadd ncxl twimb".split()
CAL = ["S112825-v50", "S120825-v50"]
TEST = ["S120925-v50", "S121025-v50", "S121125-v50", "S121225-v50", "S121625-v50", "S121725-v50", "S121825-v50", "itch50_05_15", "itch50_05_18", "S061226-v50"]
def date(d): return pd.Timestamp("2026-" + d[7:].replace("_", "-")) if d.startswith("itch") else pd.to_datetime(d[1:7], format="%m%d%y")
HS = [1, 5, 30, 60, 300, 900]; O = 1800
def roll(x, L):  # sum of the last L values, axis 0
    c = np.cumsum(np.nan_to_num(x), 0, dtype=float); r = c.copy(); r[L:] = c[L:] - c[:-L]; return r
def rms(x):  # trailing 30 min from 09:30, at least 15 min
    y = np.nan_to_num(x).astype(float) ** 2; y[:O] = 0; s = roll(y, 1800); n = np.clip(np.arange(len(y)) - O + 1, 1, 1800); n = n.reshape(-1, *[1] * (y.ndim - 1))
    r = np.sqrt(s / n); r[r == 0] = np.nan; return r
class Day: pass
def load(d):
    D = Day(); D.name = d; D.date = date(d)
    a = np.fromfile(f"{ROOT}/{d}/sec.bin", "f4").reshape(-1, 16, len(F)); D.a = {f: a[:, :, i] for i, f in enumerate(F)}
    m = pd.DataFrame((D.a["bid"].astype(float) + D.a["ask"]) / 2).ffill().values; D.mid = m; D.lm = np.log(m)
    D.end = 14400 if d == "S112825-v50" else 25200
    D.r1 = np.vstack([np.zeros((1, 16)), np.diff(D.lm, axis=0)]) * 1e4
    D.ofi = D.a["ofi"] * m; D.tr = (D.a["buy"] - D.a["sell"] + D.a["hbuy"] - D.a["hsell"]) * m
    D.s_ofi, D.s_tr, D.sig = rms(D.ofi), rms(D.tr), rms(D.r1[:, 0]); D.sigall = rms(D.r1); return D
def feats(D, w, L):
    z = roll(D.ofi, L) / D.s_ofi / np.sqrt(L); t = roll(D.tr, L) / D.s_tr / np.sqrt(L); im = roll(D.a["twimb"], min(L, 60)) / min(L, 60)
    ret = np.zeros_like(D.lm); ret[L:] = (D.lm[L:] - D.lm[:-L]) * 1e4; W = w / w.sum(); s = D.sig * np.sqrt(L)
    return dict(A=z[:, 1:] @ W, B=t[:, 1:] @ W, C=im[:, 1:] @ W, D=z[:, 0], E=im[:, 0], F=(ret[:, 1:] @ W - ret[:, 0]) / s, G=(roll(D.ofi, L)[:, 1:] > 0).mean(1) - .5, R=ret[:, 0] / s)
def fut(D, H, d=0):
    y = np.full(len(D.lm), np.nan); n = D.end; s = np.arange(O + 900, n - d - H); y[s] = (D.lm[s + d + H, 0] - D.lm[s + d, 0]) * 1e4; return y
def ic(x, y):
    k = np.isfinite(x) & np.isfinite(y); return stats.spearmanr(x[k], y[k])[0] if k.sum() > 20 else np.nan
def tt(v):
    v = np.array([x for x in v if np.isfinite(x)]); 
    if len(v) < 3: return dict(mean=float(v.mean()) if len(v) else None, n=len(v))
    t, p = stats.ttest_1samp(v, 0); return dict(mean=float(v.mean()), se=float(v.std(ddof=1) / len(v) ** .5), t=float(t), p=float(p), n=len(v), up=int((v > 0).sum()))
def show(k, r): print(f"{k:34s}", " ".join(f"{a}={b:.4g}" if isinstance(b, float) else f"{a}={b}" for a, b in r.items()), flush=True)
def nq(tf):
    n = pd.read_csv(f"{REPO}/data/NQ_{tf}.csv"); n["et"] = pd.to_datetime(n.time, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None); return n.drop_duplicates("et").set_index("et")
def main():
    have = [d for d in CAL + TEST if os.path.exists(f"{ROOT}/{d}/meta.json")]; days = {d: load(d) for d in have}; cal = [days[d] for d in CAL if d in days]; te = [days[d] for d in TEST if d in days]
    out = dict(cal=[str(D.date.date()) for D in cal], test=[str(D.date.date()) for D in te], meta={d: json.load(open(f"{ROOT}/{d}/meta.json")) for d in have}); T = {}
    X, y = [], []
    for D in cal: i = np.arange(O + 10, D.end, 10); R = (D.lm[i] - D.lm[i - 10]) * 1e4; X.append(R[:, 1:]); y.append(R[:, 0])
    X, y = np.vstack(X), np.concatenate(y); w, _ = nnls(X, y); out["weights"] = {s: round(float(v), 4) for s, v in zip(SYM[1:], w)}
    out["basket_r2_10s_cal"] = float(1 - ((y - X @ w) ** 2).sum() / (y ** 2).sum()); print("weights", out["weights"], "R2", out["basket_r2_10s_cal"])
    if not te: te = cal
    N5, N1 = nq("5m"), nq("1m"); cache = {}
    for D in cal + te:
        for L in sorted({min(h, 300) for h in HS}): cache[D.name, L] = feats(D, w, L)
    # context: does the clock line up; tape facts
    ctx = []
    for D in te + cal:
        t0 = D.date + pd.Timedelta(hours=9); b = N5.loc[D.date + pd.Timedelta("9:30:00"):D.date + pd.Timedelta(seconds=9 * 3600 + D.end - 1)]; s = ((b.index - t0).total_seconds()).astype(int).values
        nr = np.log(b.close / b.open).values * 1e4; D.nqpx = float(b.open.iloc[3]); a = D.a; sl = slice(O, D.end); c = {}
        for lag in (-300, -60, 0, 60, 300): qs = np.clip(s + lag, O, D.end - 301); c[lag] = round(float(np.corrcoef(nr, D.lm[qs + 299, 0] - D.lm[qs - 1, 0])[0, 1]), 3)
        f5 = cache[D.name, 300]; e = s + 299
        ctx.append(dict(day=str(D.date.date()), nq=D.nqpx, bars=len(b), corr_nq_qqq_by_shift=c, qqq_spread_bps=float(np.nanmedian((a["ask"] - a["bid"])[sl, 0] / D.mid[sl, 0]) * 1e4), qqq_vol_1s_bps=float(D.r1[sl, 0].std()),
            hidden_share_qqq=float((a["hbuy"] + a["hsell"])[sl, 0].sum() / (a["hbuy"] + a["hsell"] + a["buy"] + a["sell"])[sl, 0].sum()), hidden_share_stocks=float((a["hbuy"] + a["hsell"])[sl, 1:].sum() / (a["hbuy"] + a["hsell"] + a["buy"] + a["sell"])[sl, 1:].sum()),
            samebar_A=ic(f5["A"][e[3:]], nr[3:]), samebar_B=ic(f5["B"][e[3:]], nr[3:]), samebar_D=ic(f5["D"][e[3:]], nr[3:])))
    out["context"] = ctx; print(pd.DataFrame(ctx).drop(columns="corr_nq_qqq_by_shift").round(3).to_string()); print([c["corr_nq_qqq_by_shift"] for c in ctx])
    # Q1
    dl = {}; perday = {}
    for H in HS:
        L = min(H, 300)
        for f in "ABCDEFG":
            v = [ic(cache[D.name, L][f], fut(D, H)) for D in te]; T[f"Q1 {f} H{H}"] = tt(v); perday[f"{f} H{H}"] = [round(float(x), 4) for x in v]
            hi = []
            for D in te:
                x, yy = cache[D.name, L][f], fut(D, H); k = np.isfinite(x) & np.isfinite(yy); q = np.quantile(x[k], [.05, .95]); hi.append((yy[k][x[k] >= q[1]].mean() - yy[k][x[k] <= q[0]].mean()) / 2)
            T[f"Q1 {f} H{H}"]["top5_bps"] = float(np.mean(hi)); dl[f"{f} H{H}"] = {str(d): round(float(np.mean([ic(cache[D.name, L][f], fut(D, H, d)) for D in te])), 4) for d in (1, 2, 5)}; T[f"Q1 {f} H{H}"]["delay"] = dl[f"{f} H{H}"]
            show(f"Q1 {f} H{H}", T[f"Q1 {f} H{H}"])
    out["q1_perday"] = perday
    # Q2 + Q4
    own, full = ["D", "E", "R"], ["D", "E", "R", "A", "B", "C", "F"]; R2 = {}; q4 = {}
    def mat(D, L, cols): c = cache[D.name, L]; return np.clip(np.nan_to_num(np.column_stack([c[k] for k in cols])), -6, 6)
    for H in HS:
        L = min(H, 300); co = {}
        for nm, cols in (("own", own), ("full", full)):
            XX, YY = [], []
            for D in cal: Y = fut(D, H) / D.sig / np.sqrt(H); k = np.isfinite(Y); XX.append(mat(D, L, cols)[k]); YY.append(np.clip(Y[k], -6, 6))
            co[nm] = np.linalg.lstsq(np.vstack(XX), np.concatenate(YY), rcond=None)[0]
        rr = {"own": [], "full": []}
        for D in te:
            Y = fut(D, H) / D.sig / np.sqrt(H); k = np.isfinite(Y); Yc = np.clip(Y[k], -6, 6)
            for nm, cols in (("own", own), ("full", full)): rr[nm].append(1 - ((Yc - mat(D, L, cols)[k] @ co[nm]) ** 2).sum() / (Yc ** 2).sum())
        T[f"Q2 H{H}"] = {**tt(np.array(rr["full"]) - np.array(rr["own"])), "r2_own": float(np.mean(rr["own"])), "r2_full": float(np.mean(rr["full"])), "coef_full": {c: round(float(b), 4) for c, b in zip(full, co["full"])}}; show(f"Q2 H{H}", T[f"Q2 H{H}"])
        fc = lambda D: mat(D, L, full) @ co["full"] * D.sig * np.sqrt(H)
        allc = np.concatenate([np.abs(fc(D)[O + 900:D.end - H]) for D in cal])
        for q in (.95, .99):
            th = np.nanquantile(allc, q); dayn, tr = [], []
            for D in te:
                f = fc(D); s = O + 900; g = []; idx = np.where(np.abs(np.nan_to_num(f)) > th)[0]
                for i in idx:
                    if i < s or i + 2 + H >= D.end: continue
                    g.append(np.sign(f[i]) * (D.lm[i + 2 + H, 0] - D.lm[i + 2, 0]) * D.nqpx * 2); s = i + 2 + H
                dayn.append(sum(x - 2.9 for x in g)); tr += g
            tr = np.array(tr); r = {**tt(dayn), "trades": len(tr), "gross_per_trade": float(tr.mean()) if len(tr) else None, "net_per_trade": float(tr.mean() - 2.9) if len(tr) else None, "win_net": float((tr > 2.9).mean()) if len(tr) else None, "threshold_bps": float(th), "days_net": [round(float(x)) for x in dayn]}
            q4[f"H{H} q{q}"] = r
            if H >= 30: T[f"Q4 H{H} q{q}"] = r; show(f"Q4 H{H} q{q}", r)
    out["q4_short_described"] = {k: v for k, v in q4.items() if k.startswith(("H1 ", "H5 "))}; [show("(desc) " + k, v) for k, v in out["q4_short_described"].items()]
    # Q3
    def q3(N, step, L, Hm, ds, tag):
        for f in "ABCF":
            for h in Hm:
                v, sl = [], []
                for D in ds:
                    t0 = D.date + pd.Timedelta(hours=9); s = np.arange(O + 900, D.end - h * 60 + 1, step * 60); op = N.open.reindex(t0 + pd.to_timedelta(s, unit="s")).values; cl = N.close.reindex(t0 + pd.to_timedelta(s + (h - step) * 60, unit="s")).values
                    x = cache[D.name, L][f][s - 1]; yy = cl - op; v.append(ic(x, yy)); k = np.isfinite(x) & np.isfinite(yy); sl.append(np.polyfit(x[k] / x[k].std(), yy[k], 1)[0])
                T[f"{tag} {f} +{h}m"] = {**tt(v), "pts_per_sd": float(np.mean(sl)), "obs": int(len(s) * len(ds)), "days": [round(float(z), 3) for z in v]}; show(f"{tag} {f} +{h}m", T[f"{tag} {f} +{h}m"])
    q3(N5, 5, 300, (5, 15), te, "Q3a"); t26 = [D for D in te if D.date.year == 2026]
    if t26: q3(N1, 1, 60, (1, 5), t26, "Q3b")
    # Q5
    for h in (300, 900):
        dif, wi, ag = [], [], []
        for D in te:
            m = pd.Series(D.lm[:, 0]); hh, ll = m.shift(1).rolling(1800).max().values, m.shift(1).rolling(1800).min().values; last = {1: -9999, -1: -9999}; A = cache[D.name, 60]["A"]; g = {1: [], -1: []}
            for s in range(O + 1800, D.end - h):
                sd = 1 if D.lm[s, 0] > hh[s] else -1 if D.lm[s, 0] < ll[s] else 0
                if sd:
                    if s - last[sd] > 600 and np.isfinite(A[s]): g[1 if A[s] * sd > 0 else -1].append(sd * (D.lm[s + h, 0] - D.lm[s, 0]) * 1e4)
                    last[sd] = s
            wi += g[1]; ag += g[-1]; dif.append(np.mean(g[1]) - np.mean(g[-1]) if g[1] and g[-1] else np.nan)
        T[f"Q5 +{h//60}m"] = {**tt(dif), "with_bps": float(np.mean(wi)), "n_with": len(wi), "against_bps": float(np.mean(ag)) if ag else None, "n_against": len(ag)}; show(f"Q5 +{h//60}m", T[f"Q5 +{h//60}m"])
    # placebo: Q1 with days rotated
    if len(te) > 3:
        pl = {}
        for f in "ABDF":
            for H in (1, 30, 300):
                L = min(H, 300); z = [abs(tt([ic(cache[te[i].name, L][f], fut(te[(i + k) % len(te)], H)) for i in range(len(te))])["t"]) for k in range(1, len(te))]; pl[f"{f} H{H}"] = [round(float(np.mean(z)), 2), round(float(max(z)), 2)]
        out["placebo_abs_t_mean_max"] = pl; print("placebo |t| mean,max", pl)
    # described: per-stock same-second and next-second link, 100 ms lead and lag, sweeps
    st = {}
    for j, s in enumerate(SYM):
        st[s] = dict(same_s_ofi=np.mean([ic(D.ofi[O + 900:D.end, j], D.r1[O + 900:D.end, 0]) for D in te]), next_s_ofi=np.mean([ic(D.ofi[O + 900:D.end - 1, j], D.r1[O + 901:D.end, 0]) for D in te]), next10_ofi10s=np.mean([ic(roll(D.ofi, 10)[:, j], fut(D, 10)) for D in te]),
            lead_ret_1s=np.mean([np.corrcoef(D.r1[O + 900:D.end - 1, j], D.r1[O + 901:D.end, 0])[0, 1] for D in te]), lag_ret_1s=np.mean([np.corrcoef(D.r1[O + 901:D.end, j], D.r1[O + 900:D.end - 1, 0])[0, 1] for D in te]))
    out["per_stock"] = {k: {a: round(float(b), 4) for a, b in v.items()} for k, v in st.items()}; print(pd.DataFrame(st).T.round(3).to_string())
    xc = {}
    for D in te:
        m = np.fromfile(f"{ROOT}/{D.name}/mid100.bin", "f4").reshape(-1, 16)[O * 10 - 1:D.end * 10].astype(float); r = np.diff(np.log(pd.DataFrame(m).ffill().values), axis=0); b = r[:, 1:] @ w; q = r[:, 0]
        for k in range(-20, 21): xc.setdefault(k, []).append(np.corrcoef(b[20:-20], q[20 + k:len(q) - 20 + k])[0, 1])
    out["xcorr_100ms_basket_then_qqq"] = {str(k): round(float(np.mean(v)), 4) for k, v in xc.items()}; print({k: v for k, v in out["xcorr_100ms_basket_then_qqq"].items() if abs(int(k)) <= 10})
    ps = {k: v["p"] for k, v in T.items() if "p" in v and np.isfinite(v["p"]) and not k.startswith("Q3b")}; o = sorted(ps, key=ps.get); m = len(o); cut = max([i + 1 for i, k in enumerate(o) if ps[k] <= .05 * (i + 1) / m], default=0)
    for i, k in enumerate(o): T[k]["bh_pass"] = i < cut
    out["tests"] = T; out["n_tests_bh"] = m; out["bh_pass"] = o[:cut]; print("BH pass", cut, "of", m, o[:cut])
    json.dump(out, open(ROOT + "/stats.json", "w"), indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x))
main()
