"""s-redteam: own reader, own calendar, own signals, own fills. Imports nothing from the repo (PREREG.md). Research only."""
import csv, datetime as dt, json, math, os
from zoneinfo import ZoneInfo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
CACHE = os.path.join(HERE, "cache"); os.makedirs(CACHE, exist_ok=True)      # replayed trade lists, never committed
NY = ZoneInfo("America/New_York")
TICK, FEE, RISK = 0.25, 1.90, 250.0
PV = {"NQ": 2.0, "ES": 5.0}
PER = [("A", "2021-10-18", "2025-12-31"), ("B1", "2026-01-01", "2026-06-30"), ("B2", "2026-07-01", "2026-10-16"), ("F", "2026-10-17", "2026-12-17")]


class Mkt:
    """5-minute bars with a New York clock worked out here, per UTC hour (so every clock change is right)."""

    def __init__(self, sym="NQ", tf="5m", arr=None):
        self.sym = sym
        if arr is None:
            arr = np.loadtxt(os.path.join(ROOT, "data", f"{sym}_{tf}.csv"), delimiter=",", skiprows=1)
        self.raw = arr
        self.T = arr[:, 0].astype(np.int64)
        self.O, self.H, self.L, self.C, self.V = arr[:, 1], arr[:, 2], arr[:, 3], arr[:, 4], arr[:, 5]
        hrs = self.T // 3600
        off = {int(h): int(dt.datetime.fromtimestamp(int(h) * 3600, NY).utcoffset().total_seconds()) for h in np.unique(hrs)}
        loc = self.T + np.array([off[int(h)] for h in hrs], np.int64)
        self.M = (loc % 86400) // 60
        self.D = (loc + 6 * 3600) // 86400                       # 18:00 opens the next trade day; days since 1970
        rolls = json.load(open(os.path.join(ROOT, "data", f"{sym}_rolls.json")))["rolls"]
        self.roll_t = np.array(sorted(int(r["switch_t"]) for r in rolls), np.int64)
        self.S = np.searchsorted(self.roll_t, self.T, side="right")
        cut = np.flatnonzero(np.diff(self.D)) + 1
        self.a = np.r_[0, cut]
        self.z = np.r_[cut, len(self.T)]
        self.days = self.D[self.a]
        self._daily()

    def _daily(self):
        n = len(self.a)
        f = lambda: np.full(n, np.nan)
        self.ro, self.rh, self.rl, self.rc, self.onh, self.onl = f(), f(), f(), f(), f(), f()
        self.first = np.full(n, -1)
        for k in range(n):
            a, z = self.a[k], self.z[k]
            m = self.M[a:z]
            r = np.flatnonzero((m >= 570) & (m < 960))
            o = np.flatnonzero((m >= 1080) | (m < 570))
            if len(r):
                self.first[k] = a + r[0]
                self.ro[k], self.rc[k] = self.O[a + r[0]], self.C[a + r[-1]]
                self.rh[k], self.rl[k] = self.H[a + r].max(), self.L[a + r].min()
            if len(o):
                self.onh[k], self.onl[k] = self.H[a + o].max(), self.L[a + o].min()
        self.rt = np.flatnonzero(np.isfinite(self.ro))           # trade days that had a cash session
        self.prev = {int(k): int(p) for p, k in zip(self.rt[:-1], self.rt[1:])}
        self.pos = {int(k): i for i, k in enumerate(self.rt)}
        rng = (self.rh - self.rl)[self.rt]
        pc = np.r_[np.nan, self.rc[self.rt][:-1]]
        tr = np.fmax(self.rh[self.rt], pc) - np.fmin(self.rl[self.rt], pc)
        self.adr = {n: self._mean(rng, n) for n in (20, 30)}
        self.atr14 = self._mean(tr, 14)

    @staticmethod
    def _mean(x, n):
        out = np.full(len(x), np.nan)
        for i in range(n, len(x)):
            out[i] = x[i - n:i].mean()                            # only days before day i
        return out

    def idx(self, k, m0, m1):
        a, z = self.a[k], self.z[k]
        return a + np.flatnonzero((self.M[a:z] >= m0) & (self.M[a:z] < m1))


def ds(d):
    return (dt.date(1970, 1, 1) + dt.timedelta(days=int(d))).isoformat()


def dn(s):
    return (dt.date.fromisoformat(s) - dt.date(1970, 1, 1)).days


# ------------------------------------------------------------------ signals: (k day, i = bar whose close decides, side, stop, target)
def news_days():
    with open(os.path.join(ROOT, "data", "news", "events.csv"), encoding="utf-8") as f:
        return {dn(r["date"]) for r in csv.DictReader(f) if r["impact"] == "high"}


def ib_ext(m, k, need_gap=True):
    """first close beyond the 09:30-10:30 range; both sides when need_gap is False"""
    p = m.prev.get(k)
    f = m.first[k]
    if p is None or f < 0 or m.M[f] != 570:
        return []
    adr = m.adr[20][m.pos[k]]
    ib = m.idx(k, 570, 630)
    if len(ib) < 12 or not np.isfinite(adr) or len(m.idx(k, 570, 960)) < 20:
        return []
    hi, lo = m.H[ib].max(), m.L[ib].min()
    mid, gap = (hi + lo) / 2, (m.ro[k] - m.rc[p]) / adr
    out, done = [], set()
    for i in m.idx(k, 630, 901):
        for s in (1, -1):
            if s in done or (need_gap and gap * s < 0.10):
                continue
            c = m.C[i]
            if (s == 1 and c > hi) or (s == -1 and c < lo):
                out.append((k, int(i), s, mid, c + s * 2 * abs(c - mid)))
                done.add(s)
    return out


def open_drive(m, k):
    f = m.first[k]
    if m.prev.get(k) is None or f < 0 or m.M[f] != 570 or len(m.idx(k, 570, 960)) < 20:
        return []
    adr = m.adr[20][m.pos[k]]
    b = m.idx(k, 570, 585)
    if len(b) < 3 or not np.isfinite(adr):
        return []
    o, c, hi, lo = m.ro[k], m.C[b[-1]], m.H[b].max(), m.L[b].min()
    if c - o >= 0.10 * adr and lo >= o - 0.05 * adr:
        s, st = 1, lo - TICK
    elif o - c >= 0.10 * adr and hi <= o + 0.05 * adr:
        s, st = -1, hi + TICK
    else:
        return []
    return [(k, int(b[-1]), s, st, c + s * 2 * abs(c - st))]


def po3(m, k):
    asia, mid, lon = m.idx(k, 1200, 1440), m.idx(k, 0, 5), m.idx(k, 120, 300)
    if min(len(asia), len(mid), len(lon)) == 0:
        return []
    M = m.O[mid[0]]
    up, dn_ = m.H[lon].max() > m.H[asia].max(), m.L[lon].min() < m.L[asia].min()
    if up == dn_:
        return []
    s = 1 if dn_ else -1
    st = m.L[lon].min() - TICK if s == 1 else m.H[lon].max() + TICK
    for i in m.idx(k, 510, 656):
        if (m.C[i] - M) * s > 0:
            return [(k, int(i), s, st, "2R")]
    return []


def o5(m, k):
    p = m.prev.get(k)
    f = m.first[k]
    if p is None or f < 0 or m.M[f] != 570:
        return []
    atr, gap = m.atr14[m.pos[k]], m.ro[k] - m.rc[p]
    b = m.idx(k, 570, 600)
    if not np.isfinite(atr) or len(b) < 6 or abs(gap) < 0.5 * atr or m.C[b[-1]] == m.ro[k]:
        return []
    s = 1 if m.C[b[-1]] > m.ro[k] else -1
    return [(k, int(b[-1]), s, m.L[b].min() - TICK if s == 1 else m.H[b].max() + TICK, None)]


def acd(m, k, kind="A"):
    f = m.first[k]
    if f < 0 or m.M[f] != 570 or not np.isfinite(m.adr[30][m.pos[k]]):
        return []
    b = m.idx(k, 570, 585)
    if len(b) < 3:
        return []
    hi, lo, A = m.H[b].max(), m.L[b].min(), 0.10 * m.adr[30][m.pos[k]]
    first = 0
    for i in m.idx(k, 585, 900):
        s = 1 if m.C[i] > hi + A else (-1 if m.C[i] < lo - A else 0)
        if not s:
            continue
        if not first:
            first = s
            if kind == "A":
                break
        elif s == -first:
            break
    else:
        return []
    return [(k, int(i), s, lo - TICK if s == 1 else hi + TICK, None)]


def signals(m, fn, ks=None):
    out = []
    for k in (m.rt if ks is None else ks):
        out += fn(m, int(k))
    return out


# ------------------------------------------------------------------ fills
def fill(m, sig, slip=1, delay=0, side=None, flat=955):
    """one trade per signal: dict or None"""
    k, i, s, st, tg = sig
    e = i + 1 + delay
    if e + 1 >= len(m.T) or m.D[e] != m.D[i] or m.S[e] != m.S[i] or m.S[e + 1] != m.S[e] or m.M[e] >= flat:
        return None
    ref = m.O[e]
    dist = abs((m.C[i] if delay == 0 else ref) - st)
    if (ref - st) * s <= 0:
        return None
    if tg == "2R":
        tg = ref + 2 * s * abs(ref - st)
    if side is not None and side != s:                              # placebo: mirror stop and target around the entry
        st, tg, s = 2 * ref - st, (None if tg is None else 2 * ref - tg), side
    px, why, j = None, "FLAT", e
    while True:
        if (m.L[j] <= st) if s == 1 else (m.H[j] >= st):
            px, why = (st if j == e else (min(st, m.O[j]) if s == 1 else max(st, m.O[j]))), "STOP"
            break
        if tg is not None and ((m.H[j] >= tg) if s == 1 else (m.L[j] <= tg)):
            px, why = (tg if j == e else (max(tg, m.O[j]) if s == 1 else min(tg, m.O[j]))), "TARGET"
            break
        n = j + 1
        if n >= len(m.T) or m.D[n] != m.D[e] or m.S[n] != m.S[e] or 1080 > m.M[n] >= flat:
            px = m.C[j]
            break
        j = n
    pv = PV[m.sym]
    pts = (px - ref) * s - 2 * slip * TICK
    one = pts * pv - FEE
    risk = abs(ref - st)
    q = min(40, max(1, int(RISK / (risk * pv))))
    return {"d": int(m.D[e]), "e": e, "j": j, "s": s, "ref": ref, "st": st, "risk": risk, "why": why, "usd1": one, "q": q, "usd": one * q,
            "i": i, "qs": min(40, max(1, int(RISK / (dist * pv))))}


def run(m, sigs, **kw):
    return [t for t in (fill(m, x, **kw) for x in sigs) if t]


# ------------------------------------------------------------------ measures
def pf(x):
    g, l = x[x > 0].sum(), -x[x < 0].sum()
    return round(float(g / l), 2) if l > 0 else None


def dd(x):
    c = np.r_[0, np.cumsum(x)]
    return float((np.maximum.accumulate(c) - c).max())


def table(tr, key="usd"):
    out = {}
    for nm, a, z in PER + [("2026", "2026-01-01", "2026-12-17"), ("ALL", "2021-10-18", "2026-12-17")]:
        x = np.array([t[key] for t in tr if dn(a) <= t["d"] <= dn(z)])
        mo = (dn(z) - dn(a) + 1) / 30.44
        out[nm] = {"n": len(x), "net": round(float(x.sum())), "pf": pf(x) if len(x) else None, "mo": round(float(x.sum()) / mo),
                   "dd": round(dd(x)) if len(x) else 0}
    return out


def drop(tr, n, a, z, key="usd"):
    x = np.sort([t[key] for t in tr if dn(a) <= t["d"] <= dn(z)])
    return round(float(x[:len(x) - n].sum())) if n else round(float(x.sum()))
