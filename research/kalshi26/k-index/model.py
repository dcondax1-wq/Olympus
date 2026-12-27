"""Five years of futures moves as odds: sigma by clock, last hour, day so far and fear index; shape = the real standardised moves; level = future minus a measured basis.
Everything is fitted on futures bars before 2026-01-01. No Kalshi price is used here. Futures only from data/*.csv.
    python research/kalshi26/k-index/model.py        # picks the basis rule and prints how well the futures-only odds are calibrated in 2026"""
import bisect, csv, datetime as dt, functools, glob, gzip, json, math, os
from zoneinfo import ZoneInfo
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..")); D = os.path.join(REPO, "data"); ET = ZoneInfo("America/New_York")
CUT = "2026-01-01"
FEAR = {"NQ": "VXN_1d.csv", "ES": "VIX_1d.csv"}
SYM = {"KXINX": "ES", "KXINXU": "ES", "KXNASDAQ100": "NQ", "KXNASDAQ100U": "NQ"}


@functools.lru_cache(None)
def bars(sym, step=5):
    a = np.loadtxt(os.path.join(D, f"{sym}_{step}m.csv"), delimiter=",", skiprows=1, usecols=(0, 1, 4)); return a[:, 0].astype(np.int64), a[:, 1], a[:, 2]


@functools.lru_cache(None)
def grid(sym):
    """days, P[day, slot] = price at that New York clock time (open of the 5-minute bar that starts there)"""
    t, o, c = bars(sym); days, P, off = [], [], {}
    d0 = dt.datetime.fromtimestamp(int(t[0]), ET).date(); d1 = dt.datetime.fromtimestamp(int(t[-1]), ET).date(); d = d0; full = {int(x): i for i, x in enumerate(t)}
    while d <= d1:
        if d.weekday() < 5:
            m0 = int(dt.datetime(d.year, d.month, d.day, 12, tzinfo=ET).timestamp()) - 12 * 3600      # noon's offset holds for the whole cash day
            ix = np.array([full.get(m0 + 300 * s, -1) for s in range(288)]); row = np.where(ix >= 0, o[ix], np.nan)
            if np.isfinite(row[114:192]).sum() >= 40: off[d.isoformat()] = (m0, len(days)); days.append(d.isoformat()); P.append(row)
        d += dt.timedelta(1)
    return days, np.array(P), off


@functools.lru_cache(None)
def fear(sym):
    r = [(x["date"], float(x["close"])) for x in csv.DictReader(open(os.path.join(D, FEAR[sym]))) if x.get("close")]; return [a for a, _ in r], [b for _, b in r]


def fear_before(sym, day):
    a, b = fear(sym); i = bisect.bisect_left(a, day) - 1; return b[i] if i >= 0 else np.nan


@functools.lru_cache(None)
def feats(sym, s, c):
    """per day, at slot s for a close at slot c: features known at s, realised variance s..c, move s..c"""
    days, P, _ = grid(sym); L = np.log(P); R2 = np.diff(L, axis=1) ** 2        # R2[:, k] = return from slot k to k + 1
    mean = lambda a, b: np.where(np.isfinite(R2[:, a:b]).mean(1) > .7, np.nanmean(np.where(np.isfinite(R2[:, a:b]), R2[:, a:b], np.nan), 1), np.nan) if b > a else np.full(len(days), np.nan)
    with np.errstate(all="ignore"):
        import warnings; warnings.simplefilter("ignore")
        h = mean(s - 12, s); dd = mean(114, s) if s >= 120 else mean(s - 36, s); w = mean(s, c); u = np.full(len(days), np.nan)
        for i in range(8, len(days)): u[i] = np.nanmean(w[max(0, i - 20):i])
        f = np.array([fear_before(sym, x) for x in days])
        X = np.c_[np.ones(len(days)), np.log(h + 1e-10), np.log(dd + 1e-10), np.log(u + 1e-10), np.log((f / 100) ** 2 / (252 * 78))]
    return X, w * (c - s), L[:, c] - L[:, s]


@functools.lru_cache(None)
def fit(sym, s, c):
    days, _, _ = grid(sym); X, V, mv = feats(sym, s, c); tr = np.array([d < CUT for d in days]) & np.isfinite(X).all(1) & np.isfinite(V) & np.isfinite(mv) & (V > 0)
    X0, y = X[tr], np.log(V[tr]); lam = 1e-3 * len(y); mu = X0[:, 1:].mean(0); A = X0[:, 1:] - mu
    if sym == "ES":            # nine months only: lean on the five-year Nasdaq weights (ridge towards them)
        b0, lam = fit("NQ", s, c)[0], 30.0
    else: b0 = np.zeros(4)
    b = b0 + np.linalg.solve(A.T @ A + lam * np.eye(4), A.T @ (y - y.mean() - A @ b0)); a = y.mean() - b @ mu
    sd = np.exp(.5 * (a + X0[:, 1:] @ b)); z = mv[tr] / sd; k = float(np.std(z)); return b, a + 2 * math.log(k), z / k


HB = [(0, 3), (3, 8), (8, 13), (13, 30), (30, 60), (60, 200)]
SETS = [(c - m, c) for c in range(120, 193, 12) for m in (11, 6, 2)] + [(192 - 12 * h, 192) for h in (1, 2, 4, 6)]


@functools.lru_cache(None)
def shape(sym, b):
    z = np.concatenate([fit(sym, s, c)[2] for s, c in SETS if HB[b][0] < c - s <= HB[b][1]]); g = np.linspace(-12, 12, 2401); z = np.sort(z)
    h = .12; k = np.exp(-.5 * (np.arange(-60, 61) * .01 / h) ** 2); k /= k.sum(); cdf = np.searchsorted(z, g, side="right") / len(z)
    return g, np.clip(np.convolve(np.pad(cdf, 60, mode="edge"), k, "valid"), 2e-4, 1 - 2e-4)


def bucket(n): return next(i for i, (a, b) in enumerate(HB) if a < n <= b)


def cdf(sym, n, x): g, F = shape(sym, bucket(n)); return np.interp(x, g, F)


def sigma(sym, day, s, c, m0=None, day_of_move=None):
    """log-move sigma from slot s to slot c on that day, or None. day_of_move: another day's table (placebo)"""
    _, _, off = grid(sym); d = day_of_move or day
    if d not in off: return None
    X, _, _ = feats(sym, s, c); x = X[off[d][1]]
    if not np.isfinite(x).all(): return None
    b, a, _ = fit(sym, s, c); return math.exp(.5 * (a + x[1:] @ b))


@functools.lru_cache(None)
def _ix(sym, step): t, o, c = bars(sym, step); return {int(x): i for i, x in enumerate(t)}


def price(sym, t):
    """futures price at the instant t: the open of the bar that starts there (1-minute Nasdaq bars when it is not a 5-minute mark)"""
    i = _ix(sym, 5).get(int(t))
    if i is not None: return bars(sym)[1][i]
    if sym == "NQ" and (i := _ix("NQ", 1).get(int(t))) is not None: return bars("NQ", 1)[1][i]
    return None


# ---- basis: futures minus the published settle value
def prints(sym):
    out = {}
    h = {"ES": "KXINXU", "NQ": "KXNASDAQ100U"}[sym]; d = {"ES": "KXINX", "NQ": "KXNASDAQ100"}[sym]
    for l in gzip.open(os.path.join(REPO, "research/kalshi_edge_K1/data", f"idxev_{h}.jsonl.gz"), "rt"):
        r = json.loads(l); out[r["ct"]] = r["ev"]
    for l in gzip.open(os.path.join(REPO, "research/kalshi_edge_C/data", f"snap_{d}.jsonl.gz"), "rt"):
        r = json.loads(l)
        if r.get("ev") and r["ct"] % 3600 == 0: out.setdefault(r["ct"], r["ev"])
    p = os.path.join(HERE, "data", "fresh_events.json")
    if os.path.exists(p):
        for ct, v in json.load(open(p)).items():
            for s in (h, d):
                if s in v and v[s][1]: out[int(ct)] = float(v[s][1])
    r = []
    for ct in sorted(out):
        f = price(sym, ct)
        if f and out[ct]: r.append((ct, f - out[ct], out[ct]))
    return r


@functools.lru_cache(None)
def _pr(sym): r = prints(sym); return [x[0] for x in r], [x[1] for x in r]


@functools.lru_cache(None)
def _hr(t): return dt.datetime.fromtimestamp(t, ET).hour


def basis(sym, t, rule="trend"):
    """futures minus index as known at t. last: last print; med7: median of 7; prior: median of the last 7 from EARLIER days; trend: line through earlier days' last 28, read at t.
    The futures file is joined additively at the rolls, so the gap runs on smoothly over a roll."""
    T, B = _pr(sym); j = bisect.bisect_left(T, t - 60)
    if rule in ("prior", "trend"):
        d0 = int(dt.datetime.fromtimestamp(t, ET).replace(hour=0, minute=0, second=0).timestamp()); j = bisect.bisect_left(T, d0)
    if rule == "hours7":                       # the 16:00 value holds the closing auction (Nasdaq 8 points of noise, against 4 at the other hours): never a base for the next day
        k = [i for i in range(max(0, j - 14), j) if _hr(T[i]) != 16][-7:]; return None if len(k) < 3 or t - T[k[-1]] > 6 * 86400 else float(np.median([B[i] for i in k]))
    n = {"last": 1, "med7": 7, "prior": 7, "trend": 28}[rule]; tt, b = np.array(T[max(0, j - n):j], float), np.array(B[max(0, j - n):j])
    if len(b) < min(n, 5) or t - tt[-1] > 6 * 86400: return None
    if rule != "trend": return float(np.median(b))
    b_ = np.median(b); ok = np.abs(b - b_) <= 4 * (np.median(np.abs(b - b_)) + 1e-6); tt, b = tt[ok], b[ok]
    if tt[-1] - tt[0] < 86400: return float(np.median(b))
    k = np.polyfit((tt - t) / 86400, b, 1); return float(k[1])


RULE = {"ES": ("hours7", .90, 2.4), "NQ": ("hours7", 3.95, 8.0)}      # rule, noise in points at the hours, noise at 16:00 (official close against the last future)
if os.environ.get("BASIS1"): RULE = {"ES": ("last", .93, .93), "NQ": ("med7", 4.36, 4.36)}      # the first run, kept to repeat it


def level(sym, t):
    p, b = price(sym, t), basis(sym, t, RULE[sym][0]); return None if p is None or b is None else p - b


def slot(t): x = dt.datetime.fromtimestamp(t, ET); return x.date().isoformat(), (x.hour * 60 + x.minute) / 5


def odds(sym, t, ct, lo=None, hi=None, other=None):
    """chance the index settles in [lo, hi) at ct, seen from t; plus (level, sigma in points)"""
    r = state(sym, t, ct, other)
    if r is None: return None
    lv, sg, n = r; F = lambda k: float(cdf(sym, n, (k - lv) / sg)); return (1.0 if hi is None else F(hi)) - (0.0 if lo is None else F(lo)), lv, sg


@functools.lru_cache(200000)
def state(sym, t, ct, other=None):
    lv = level(sym, t); day, s = slot(t); _, c = slot(ct)
    if lv is None or s >= c: return None
    s5 = min(int(s), int(c) - 1); sg = sigma(sym, day, s5, int(c), day_of_move=other)
    if sg is None: return None
    return lv, math.hypot(sg * math.sqrt((c - s) / (c - s5)) * lv, RULE[sym][2 if c == 192 else 1]), c - s5


if __name__ == "__main__":
    res = {}
    for sym in ("ES", "NQ"):
        T, B = _pr(sym); best = None
        for rule in ("last", "med7", "prior", "trend", "hours7"):
            e = [(B[i] - b) for i in range(30, len(T)) if (b := basis(sym, T[i], rule)) is not None]; e = np.array(e); rob = 1.4826 * np.median(np.abs(e - np.median(e)))
            print(sym, rule, "n", len(e), "error median %.2f robust sd %.2f sd %.2f" % (np.median(e), rob, e.std())); best = min(best or (9e9,), (rob, rule))
    for sym in ("NQ", "ES"):
        days, P, off = grid(sym)
        for s, c in SETS[:3] + SETS[9:12] + SETS[18:]:
            X, V, mv = feats(sym, s, c); b, a, z = fit(sym, s, c); ok = np.array([d >= CUT for d in days]) & np.isfinite(X).all(1) & np.isfinite(mv)
            sd = np.exp(.5 * (a + X[ok, 1:] @ b)); zz = mv[ok] / sd; u = cdf(sym, c - s, zz)
            print(sym, s, c, "fit days", len(z), "2026 days", ok.sum(), "z sd %.2f" % zz.std(), "share |z|>1 %.2f vs %.2f, >2 %.3f vs %.3f" % ((abs(zz) > 1).mean(), (abs(z) > 1).mean(), (abs(zz) > 2).mean(), (abs(z) > 2).mean()),
                  "deciles", np.round(np.histogram(u, 5, (0, 1))[0] / len(u), 2), "corr log %.2f" % np.corrcoef(np.log(sd), np.log(abs(mv[ok]) + 1e-5))[0, 1])
