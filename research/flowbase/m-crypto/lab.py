"""m-crypto long lab: feeds BTC / ETH minutes (fetch.sh, ingest.cpp) to the FROZEN rule code of S01-S11 (of_lab.py) and D01-D12 (dflow.py).
Method only: never an NQ result, never a suggestion to trade crypto. Only the loader below is new.
  python -X utf8 lab.py job COIN SESSION YEAR   one chunk -> $MC/tr/*.pkl        python -X utf8 lab.py all   every chunk, 4 at a time"""
import glob, os, sys, time, warnings
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "research", "discretion", "d-flow"))
import dflow as F  # noqa: E402
L = F.L
MC = os.environ.get("MC", "/tmp/mc")
COINS = ("BTCUSDT", "ETHUSDT"); SHIFT = {"US": 0, "EU": 390 * 60, "ASIA": 810 * 60}
M1 = np.dtype([("t", "<i8")] + [(k, "<f8") for k in "o h l c vol buy sell n nb ns vwap v1b v1s v2b v2s ro rh rl rc rv".split()])
FP = np.dtype([("t", "<i8"), ("k", "<i4"), ("a", "<f4"), ("b", "<f4")])
BK = np.dtype([(k, "<f8") for k in "t n imb1 ofi pull_a pull_b stack_a stack_b amax bmax".split()])
S_IDS, D_IDS = list(L.STRATS), list(F.STRATS)
BOOK_TOP = ("S06", "S08", "S09")


class LazyFP:
    """row -> (k, a, b), read from the month file on demand; behaves like of_lab's dict."""
    def __init__(s, mm, a, b): s.mm, s.a, s.b = mm, a, b
    def __contains__(s, i): return s.b[i] > s.a[i]
    def __iter__(s): return (i for i in range(len(s.a)) if s.b[i] > s.a[i])
    def __len__(s): return int((s.b > s.a).sum())
    def __getitem__(s, i):
        x = s.mm[s.a[i]:s.b[i]]
        return x["k"].astype(np.int64), x["a"].astype(float), x["b"].astype(float)


def scale():
    r = pd.read_csv(f"{MC}/scale.csv"); r["coarse"] = r.tau / r.raw > 1.5
    return r


def load_days(coin, sess, lo, hi, sc, big="v1"):
    """Day objects lo..hi (dates). Prices in 'NQ points' (tau = 0.25), volume in scaled lots, clock shifted so the session opens 09:30."""
    r = sc[(sc.coin == coin) & (sc.sess == sess) & (sc.day >= lo) & (sc.day <= hi) & ~sc.coarse]
    days, cache = [], {}
    for x in r.itertuples():
        if x.mo not in cache:
            p = f"{MC}/bin/{coin}-{x.mo}"
            if not os.path.exists(p + ".ok"):
                cache[x.mo] = None
            else:
                fm = np.memmap(p + ".fp", FP, "r") if os.path.getsize(p + ".fp") else np.zeros(0, FP)
                cache[x.mo] = (np.fromfile(p + ".m1", M1), fm, np.array(fm["t"]))
        if cache[x.mo] is None:
            continue
        m, fm, ft = cache[x.mo]
        i, j = np.searchsorted(m["t"], [x.t0, x.t0 + 390 * 60]); m = m[i:j]
        if j - i < 1:
            continue
        t = m["t"] + SHIFT[sess]; hm, dd, _ = L._hm(t)
        assert hm[0] >= 930 and hm[-1] <= 1559 and (dd == x.day).all(), (coin, sess, x.day, hm[0], hm[-1])
        fp = LazyFP(fm, np.searchsorted(ft, m["t"], "left"), np.searchsorted(ft, m["t"], "right"))
        D = L.Day(x.day, "NQ", 1, hm, t, *(m[k].copy() for k in "ohlc"), m["vol"].copy(), m["buy"] - m["sell"], m["vwap"].copy(),
                  m[big + "b"] - m[big + "s"], None, fp)
        D.buy, D.sell, D.ntr, D.has_big, D.es = m["buy"].copy(), m["sell"].copy(), m["n"].copy(), True, None
        days.append(D)
    return days


def attach_book(days, coin, sess):
    for D in days:
        t = D.t - SHIFT[sess]; D.book = {}
        cal = pd.Timestamp(int(t[0]), unit="s").strftime("%Y-%m-%d"); p = f"{MC}/bk/{coin}-{cal}.bk"
        if os.path.exists(p[:-3] + ".ok"):
            b = pd.DataFrame(np.fromfile(p, BK)).drop_duplicates("t").set_index("t").reindex(t.astype(float))
            D.book.update({k: b[k].to_numpy(float) for k in b.columns if k != "n"})
        p = f"{MC}/bd/{coin}-{cal}.csv"
        if os.path.exists(p):
            b = pd.read_csv(p).set_index("t").reindex(t); D.book["imb"] = b["imb"].to_numpy(float)
        D.book = D.book or None


def attach_lead(days, lead):
    es = {E.date: E for E in lead}
    for D in days:
        E = es.get(D.date)
        if E is None:
            continue
        pos = pd.Index(E.t).get_indexer(D.t); ok = pos >= 0
        f = lambda a: np.where(ok, a[np.maximum(pos, 0)], np.nan)
        D.es = {"c": f(E.c), "d": f(E.d), "vol": f(E.vol)}


def gross(tr):
    return (((tr["exit"] - tr["entry"]) * tr["side"]) + 2 * L.TICK) / tr["stop_d"]


def replay(D, row, r, side):
    """Same trade geometry at another row / side (as of_lab.placebo does)."""
    if row + 1 >= D.n:
        return np.nan, np.nan
    ref = D.o[row + 1]; k = r.tgt_kind
    tgt = None if k is None or k != k else (("R", 2.0) if k == "R" else ("px", ref + side * r.tgt_d))
    hold = None if r.hold is None or r.hold != r.hold else int(r.hold)
    x = L.sim(D, row, side, ref - side * r.stop_d, tgt, hold)
    return (np.nan, np.nan) if x is None else (gross(x), x["r"])


def enrich(tr, days):
    """gross R, drift, the mirrored side, and the same trade on every other day within +-20 calendar days."""
    if not len(tr):
        return tr
    dates = pd.to_datetime([D.date for D in days]); rowof = [{int(h): i for i, h in enumerate(D.hm)} for D in days]
    tr["g"] = [gross(x) for _, x in tr.iterrows()]
    mir, alt, dr, px = [], [], [], []
    for r in tr.itertuples():
        D = days[r.di]; j = r.row + 1; mir.append(replay(D, r.row, r, -r.side)[0]); px.append(D.o[j])
        dr.append([r.side * ((D.o[j + h] if j + h < D.n else D.c[-1]) - D.o[j]) for h in (5, 15, 60)])
        a = np.full(40, np.nan)
        for q, k in enumerate([*range(-20, 0), *range(1, 21)]):
            tgt = dates[r.di] + pd.Timedelta(days=k); dj = int(np.searchsorted(dates, tgt))
            if dj < len(days) and dj != r.di and abs((dates[dj] - tgt).days) <= 3 and int(r.hm) in rowof[dj]:
                a[q] = replay(days[dj], rowof[dj][int(r.hm)], r, r.side)[1]
        alt.append(a)
    tr["g_mir"] = mir; tr["px"] = px; tr[["d5", "d15", "d60"]] = np.array(dr)
    return pd.concat([tr.reset_index(drop=True), pd.DataFrame(np.array(alt), columns=[f"a{q}" for q in range(40)])], axis=1)


def job(coin, sess, year, ids=None, tag=""):
    warnings.filterwarnings("ignore"); t0 = time.time(); sc = scale()
    lo = str((pd.Timestamp(f"{year}-01-01") - pd.Timedelta(days=45)).date()); hi = str((pd.Timestamp(f"{year}-12-31") + pd.Timedelta(days=25)).date())
    days = L.guard(load_days(coin, sess, lo, hi, sc)); ys = str(year)
    first = next((i for i, D in enumerate(days) if D.date[:4] == ys), None)
    if first is None:
        return
    end = max(i for i, D in enumerate(days) if D.date[:4] == ys) + 1
    attach_book(days, coin, sess); other = COINS[1 - COINS.index(coin)]
    attach_lead(days, load_days(other, sess, lo, hi, sc))
    b2 = {D.date: D.net_big for D in load_days(coin, sess, lo, hi, sc, "v2")}
    s0 = max(0, first - 5); run = days[s0:end]; out = []
    for sid in ids or S_IDS + D_IDS:
        M = L if sid in L.STRATS else F
        _, _, _, main, nb, _, _ = M.STRATS[sid]
        for v, var in [(main, "main"), (nb[0], "nb0"), (nb[1], "nb1")] + ([(main, "v2")] if sid in ("S10", "D04") else []):
            use = run
            if sid == "S07" or sid in BOOK_TOP:
                key = "imb" if sid == "S07" else "ofi"
                use = [D for D in run if D.book and key in D.book]
            keep = [D.net_big for D in use]
            if var == "v2":
                for D in use: D.net_big = b2[D.date]
            tr = M.run_strategy(use, sid, v)
            for D, k in zip(use, keep): D.net_big = k
            if not len(tr):
                continue
            pos = {D.date: i for i, D in enumerate(days)}
            tr = tr[tr.day.str[:4] == ys].copy(); tr["di"] = tr.day.map(pos)
            if not len(tr):
                continue
            if var == "main":
                tr = enrich(tr, days)
            else:
                tr["g"] = [gross(x) for _, x in tr.iterrows()]
            tr.insert(0, "sid", sid); tr["var"] = var; out.append(tr)
        for D in days: D._fp5 = D._fp5 if sid in ("S03", "S04") else None
    nd = {k: sum(1 for D in days[first:end] if k is None or (D.book and k in D.book)) for k in (None, "ofi", "imb")}
    x = pd.concat(out); x["coin"], x["sess"], x["year"] = coin, sess, year
    os.makedirs(f"{MC}/tr", exist_ok=True)
    pd.to_pickle({"tr": x, "days": nd[None], "days_book": nd["ofi"], "days_depth": nd["imb"], "dates": [D.date for D in days[first:end]],
                  "vol": sum(D.vol.sum() for D in days[first:end])}, f"{MC}/tr/{coin}-{sess}-{year}{tag}.pkl")
    print(coin, sess, year, "days", nd, "trades", len(x), f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "job":
        job(sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5].split(",") if len(sys.argv) > 5 else None, "-" + sys.argv[6] if len(sys.argv) > 6 else "")
    else:
        from concurrent.futures import ProcessPoolExecutor
        js = [(c, s, y) for y in range(2020, 2027) for s in ("US", "EU", "ASIA") for c in COINS]
        with ProcessPoolExecutor(4) as ex:
            for f in [ex.submit(job, *j) for j in js]: f.result()
