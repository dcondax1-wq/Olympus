"""Lane book: bars, the 16 rules, fills, one account's book. PREREG.md fixes every number. Research on paper only."""
import csv, datetime as dt, json, os, sys
from zoneinfo import ZoneInfo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
NY = ZoneInfo("America/New_York")
T = 0.25
FEE = 1.90
PV = {"NQ": 2.0, "ES": 5.0}
MID, WORST = (4, 2), (8, 4)                       # ticks worse: entry, stop (a time exit is 1 tick worse, a target 0)
FLAT = 955
PER = [("2021", "2021-01-01", "2021-12-31"), ("2022", "2022-01-01", "2022-12-31"), ("2023", "2023-01-01", "2023-12-31"),
       ("2024", "2024-01-01", "2024-12-31"), ("2025", "2025-01-01", "2025-12-31"), ("2021-25", "2021-01-01", "2025-12-31"),
       ("2026H1", "2026-01-01", "2026-06-30"), ("2026H2", "2026-07-01", "2026-12-31"), ("2026", "2026-01-01", "2026-12-31"),
       ("all", "2021-01-01", "2026-12-31")]
dn = lambda s: (dt.date.fromisoformat(s) - dt.date(1970, 1, 1)).days
ds = lambda d: (dt.date(1970, 1, 1) + dt.timedelta(days=int(d))).isoformat()
SPAN = {n: (dn(a), dn(z)) for n, a, z in PER}


class Mkt:
    def __init__(s, sym="NQ", arr=None):
        s.sym = sym
        a = np.loadtxt(os.path.join(ROOT, "data", f"{sym}_5m.csv"), delimiter=",", skiprows=1) if arr is None else arr
        s.raw = a
        s.T = a[:, 0].astype(np.int64)
        s.O, s.H, s.L, s.C, s.V = (a[:, i] for i in range(1, 6))
        h = s.T // 3600
        off = {int(x): int(dt.datetime.fromtimestamp(int(x) * 3600, NY).utcoffset().total_seconds()) for x in np.unique(h)}
        loc = s.T + np.array([off[int(x)] for x in h], np.int64)
        s.M = (loc % 86400) // 60
        s.D = (loc + 6 * 3600) // 86400                         # 18:00 opens the next trade day
        r = json.load(open(os.path.join(ROOT, "data", f"{sym}_rolls.json")))["rolls"]
        s.S = np.searchsorted(np.array(sorted(int(x["switch_t"]) for x in r), np.int64), s.T, side="right")
        cut = np.flatnonzero(np.diff(s.D)) + 1
        s.a, s.z = np.r_[0, cut], np.r_[cut, len(s.T)]
        s.day = s.D[s.a]
        n = len(s.a)
        s.f = np.full(n, -1)                                    # index of the 09:30 bar
        s.full = np.zeros(n, bool)
        s.ro, s.rh, s.rl, s.rc = (np.full(n, np.nan) for _ in range(4))
        for k in range(n):
            m = s.M[s.a[k]:s.z[k]]
            q = s.a[k] + np.flatnonzero((m >= 570) & (m < 960))
            if not len(q):
                continue
            s.ro[k], s.rc[k], s.rh[k], s.rl[k] = s.O[q[0]], s.C[q[-1]], s.H[q].max(), s.L[q].min()
            if len(q) == 78 and s.M[q[0]] == 570 and s.M[q[-1]] == 955:
                s.f[k], s.full[k] = q[0], True
        s.rt = np.flatnonzero(np.isfinite(s.ro))
        s.prev = {int(k): int(p) for p, k in zip(s.rt[:-1], s.rt[1:])}
        pos = {int(k): i for i, k in enumerate(s.rt)}
        rg = (s.rh - s.rl)[s.rt]
        pc = np.r_[np.nan, s.rc[s.rt][:-1]]
        tr = np.fmax(s.rh[s.rt], pc) - np.fmin(s.rl[s.rt], pc)
        mean = lambda x, w: np.array([x[i - w:i].mean() if i >= w else np.nan for i in range(len(x) + 1)])
        A20, A30, AT = mean(rg, 20), mean(rg, 30), mean(tr, 14)
        s.adr20 = {k: A20[i] for k, i in pos.items()}
        s.adr30 = {k: A30[i] for k, i in pos.items()}
        s.atr = {k: AT[i] for k, i in pos.items()}
        s.tix = {int(t): i for i, t in enumerate(s.T)}

    def idx(s, k, m0, m1):
        m = s.M[s.a[k]:s.z[k]]
        return s.a[k] + np.flatnonzero((m >= m0) & (m < m1))


def news():
    """Fed decision, CPI and jobs days only, Oct 2021 - Dec 2027 (own list: data/news/events.csv lacks 49 of them and marks others high, see PREREG Addendum 2)"""
    with open(os.path.join(HERE, "news_days.csv"), encoding="utf-8") as f:
        return {dn(r["date"]) for r in csv.DictReader(f)}


NEWS = news()
# ---------------------------------------------------------------- rules: k -> list of (entry bar, side, stop, target or None or ("R", x), exit minute)


def brk(m, k, n, last, side_ok=lambda s: True):
    """first 5m close beyond the first n bars' range"""
    f = m.f[k]
    hi, lo = m.H[f:f + n].max(), m.L[f:f + n].min()
    for i in range(f + n, f + (last - 570) // 5 + 1):
        s = 1 if m.C[i] > hi else -1 if m.C[i] < lo else 0
        if s and side_ok(s):
            return i, s, hi, lo
    return None


def r_ibx(m, k, gap=0.10, tr=2.0, n=12, nonews=True):
    p = m.prev.get(k)
    if p is None or not np.isfinite(m.adr20[k]) or (nonews and int(m.day[k]) in NEWS):
        return []
    g = (m.ro[k] - m.rc[p]) / m.adr20[k]
    if abs(g) < gap:
        return []
    b = brk(m, k, n, 900, lambda s: s * g > 0)
    if not b:
        return []
    i, s, hi, lo = b
    mid = (hi + lo) / 2
    return [(i + 1, s, mid, m.C[i] + s * tr * abs(m.C[i] - mid), FLAT)]


def r_ib60(m, k, n=12, last=900, stop="mid"):
    b = brk(m, k, n, last)
    if not b:
        return []
    i, s, hi, lo = b
    st = (hi + lo) / 2 if stop == "mid" else (lo - T if s > 0 else hi + T)
    return [(i + 1, s, st, None, FLAT)]


def r_orb30(m, k, n=6, last=715):
    return r_ib60(m, k, n, last, "far")


def r_orb5(m, k, tr=10.0, n=1):
    f = m.f[k]
    c, o = m.C[f + n - 1], m.O[f]
    if c == o:
        return []
    s = 1 if c > o else -1
    return [(f + n, s, m.L[f:f + n].min() if s > 0 else m.H[f:f + n].max(), ("R", tr), FLAT)]


def acd(m, k, kind, A=0.10):
    f, adr = m.f[k], m.adr30[k]
    if not np.isfinite(adr):
        return []
    hi, lo = m.H[f:f + 3].max(), m.L[f:f + 3].min()
    first = 0
    for i in range(f + 3, f + 67):
        s = 1 if m.C[i] > hi + A * adr else -1 if m.C[i] < lo - A * adr else 0
        if not s or s == first:
            continue
        if kind == "C" and not first:
            first = s
            continue
        return [(i + 1, s, lo - T if s > 0 else hi + T, None, FLAT)]
    return []


r_acda = lambda m, k, A=0.10: acd(m, k, "A", A)
r_acdc = lambda m, k, A=0.10: acd(m, k, "C", A)


def r_od(m, k, mv=0.10, bk=0.05, tr=2.0):
    f, adr = m.f[k], m.adr20[k]
    if not np.isfinite(adr):
        return []
    o, c, hi, lo = m.O[f], m.C[f + 2], m.H[f:f + 3].max(), m.L[f:f + 3].min()
    if c - o >= mv * adr and lo >= o - bk * adr:
        return [(f + 3, 1, lo - T, ("R", tr), FLAT)]
    if o - c >= mv * adr and hi <= o + bk * adr:
        return [(f + 3, -1, hi + T, ("R", tr), FLAT)]
    return []


def r_o5(m, k, g=0.5):
    p, f = m.prev.get(k), m.f[k]
    if p is None or not np.isfinite(m.atr[k]) or abs(m.ro[k] - m.rc[p]) < g * m.atr[k] or m.C[f + 5] == m.O[f]:
        return []
    s = 1 if m.C[f + 5] > m.O[f] else -1
    return [(f + 6, s, m.L[f:f + 6].min() - T if s > 0 else m.H[f:f + 6].max() + T, None, FLAT)]


def r_po3(m, k, tr=2.0, end=655):
    asia, mid, lon = m.idx(k, 1200, 1440), m.idx(k, 0, 5), m.idx(k, 120, 300)
    if min(len(asia), len(mid), len(lon)) == 0:
        return []
    M = m.O[mid[0]]
    up, down = m.H[lon].max() > m.H[asia].max(), m.L[lon].min() < m.L[asia].min()
    if up == down:
        return []
    s = 1 if down else -1
    st = m.L[lon].min() - T if s > 0 else m.H[lon].max() + T
    for i in m.idx(k, 510, end + 1):
        if (m.C[i] - M) * s > 0:
            return [(int(i) + 1, s, st, ("R", tr), FLAT)]
    return []


def r_lon(m, k, g=0.25):
    q = m.idx(k, 180, 570)
    if len(q) < 60 or not np.isfinite(m.atr[k]) or m.M[q[0]] != 180:
        return []
    mv = m.C[q[-1]] - m.O[q[0]]
    if abs(mv) < g * m.atr[k]:
        return []
    s = 1 if mv > 0 else -1
    return [(m.f[k], s, m.L[q].min() - T if s > 0 else m.H[q].max() + T, None, FLAT)]


def r_lun(m, k, end=805, ms=0.10):
    f = m.f[k]
    if not np.isfinite(m.atr[k]):
        return []
    for i in range(f + 30, f + (end - 570) // 5 + 1):
        s = 1 if m.C[i] > m.H[f:i].max() else -1 if m.C[i] < m.L[f:i].min() else 0
        if s:
            e = i + 1
            st = m.L[i - 11:i + 1].min() - T if s > 0 else m.H[i - 11:i + 1].max() + T
            d = max((m.O[e] - st) * s, ms * m.atr[k])
            return [(e, s, m.O[e] - s * d, None, FLAT)]
    return []


def r_pm14(m, k, at=840, ms=0.10):
    e = m.f[k] + (at - 570) // 5
    if not np.isfinite(m.atr[k]) or m.C[e - 1] == m.ro[k]:
        return []
    s = 1 if m.C[e - 1] > m.ro[k] else -1
    st = m.L[e - 12:e].min() - T if s > 0 else m.H[e - 12:e].max() + T
    d = max((m.O[e] - st) * s, ms * m.atr[k])
    return [(e, s, m.O[e] - s * d, None, FLAT)]


def r_night(m, k, st=0.5, cond=True):
    p = m.prev.get(k)
    e = m.a[k]
    if p is None or not np.isfinite(m.atr[k]) or m.M[e] != 1080 or not (m.rc[p] < m.ro[p] if cond else True):
        return []
    return [(int(e), 1, m.O[e] - st * m.atr[k], None, 570)]


def r_swp(m, k, within=6, tr=2.0):
    p, f = m.prev.get(k), m.f[k]
    if p is None:
        return []
    out = []
    for lv, s in ((m.rh[p], -1), (m.rl[p], 1)):
        for b in range(f, f + 67):
            if (m.H[b] > lv) if s < 0 else (m.L[b] < lv):
                for i in range(b, min(b + within, f + 67)):
                    if (m.C[i] - lv) * s > 0:
                        x = m.H[b:i + 1].max() + T if s < 0 else m.L[b:i + 1].min() - T
                        out.append((i + 1, s, x, ("R", tr), FLAT))
                        break
                break
    return sorted(out)


def r_gapf(m, k, mg=0.10):
    p, f = m.prev.get(k), m.f[k]
    if p is None or not np.isfinite(m.atr[k]):
        return []
    g = m.ro[k] - m.rc[p]
    if abs(g) < mg * m.atr[k] or not (m.rl[p] <= m.ro[k] <= m.rh[p]):
        return []
    s = -1 if g > 0 else 1
    return [(f, s, m.ro[k] + g, m.rc[p], FLAT)]


RULES = {"IBX": r_ibx, "IB60": r_ib60, "ORB30": r_orb30, "ORB5": r_orb5, "ACDA": r_acda, "ACDC": r_acdc, "OD": r_od, "O5": r_o5, "PO3": r_po3,
         "LON": r_lon, "LUN": r_lun, "PM14": r_pm14, "NIGHT": r_night, "SWP": r_swp, "GAPF": r_gapf}
# one step each side of every setting (sensitivity only, never a pick)
NEAR = {"IBX": [dict(gap=.05), dict(gap=.15), dict(tr=1.5), dict(tr=2.5), dict(nonews=False)], "IB60": [dict(n=9), dict(n=15), dict(stop="far")],
        "ORB30": [dict(n=4), dict(n=9)], "ORB5": [dict(tr=5.), dict(n=2)], "ACDA": [dict(A=.05), dict(A=.15)], "ACDC": [dict(A=.05), dict(A=.15)],
        "OD": [dict(mv=.05), dict(mv=.15), dict(tr=1.5), dict(tr=2.5)], "O5": [dict(g=.4), dict(g=.6)], "PO3": [dict(tr=1.5), dict(tr=2.5), dict(end=625), dict(end=685)],
        "LON": [dict(g=.15), dict(g=.35)], "LUN": [dict(end=775), dict(end=835)], "PM14": [dict(at=810), dict(at=870)],
        "NIGHT": [dict(st=.4), dict(st=.6), dict(cond=False)], "SWP": [dict(within=3), dict(within=12), dict(tr=1.5), dict(tr=3.)], "GAPF": [dict(mg=.05), dict(mg=.20)]}


def fill(m, e, s, st, tg, xm, late=0):
    """walk one signal on 5m bars -> trade dict at raw prices (costs are added later) or None"""
    e = int(e) + late
    n = len(m.T)
    if e + 1 >= n or m.S[e + 1] != m.S[e] or (e and m.S[e - 1] != m.S[e]):
        return None
    ref = m.O[e]
    if (ref - st) * s <= 0:
        return None
    risk = abs(ref - st)
    if isinstance(tg, tuple):
        tg = ref + s * tg[1] * risk
    if tg is not None and (tg - ref) * s <= 0:
        return None
    # last bar we may still be in: up to the bar that opens at xm
    j = e
    while True:
        if m.D[j] != m.D[e] or m.S[j] != m.S[e]:                        # data hole before the exit time: out at the last close seen
            j -= 1
            return dict(e=e, x=j, s=s, ref=ref, st=st, risk=risk, px=m.C[j], why="LAST", d=int(m.D[e]), tg=tg)
        if j > e and ((m.M[j] >= xm and m.M[j] < 1080) if m.M[e] < 1080 or xm >= m.M[e] else (xm <= m.M[j] < 1080)):
            return dict(e=e, x=j, s=s, ref=ref, st=st, risk=risk, px=m.O[j], why="TIME", d=int(m.D[e]), tg=tg)
        if (m.L[j] <= st) if s > 0 else (m.H[j] >= st):
            px = min(st, m.O[j]) if s > 0 else max(st, m.O[j])
            return dict(e=e, x=j, s=s, ref=ref, st=st, risk=risk, px=px, why="STOP", d=int(m.D[e]), tg=tg)
        if tg is not None and ((m.H[j] > tg) if s > 0 else (m.L[j] < tg)):
            return dict(e=e, x=j, s=s, ref=ref, st=st, risk=risk, px=tg, why="TARGET", d=int(m.D[e]), tg=tg)
        j += 1
        if j >= n:
            return None


def cost(m, t, c=MID):
    """$ of 1 micro after costs"""
    pts = (t["px"] - t["ref"]) * t["s"] - c[0] * T - {"STOP": c[1], "TIME": 1, "LAST": 1, "TARGET": 0}[t["why"]] * T
    return pts * PV[m.sym] - FEE


def run_rule(m, rid, late=0, **kw):
    if rid == "NOISE":
        return run_noise(m, late=late, **kw)
    out = []
    for k in m.rt:
        k = int(k)
        if not m.full[k] and rid != "NIGHT":
            continue
        for sg in RULES[rid](m, k, **kw):
            t = fill(m, *sg, late=late)
            if t:
                t.update(rule=rid, k=k)
                out.append(t)
    return out


# ---------------------------------------------------------------- the noise-area rule: levels and walk exactly as tools/div_search.py (noise27 rule P)
_DS = {}


def _days(m):
    if m.sym not in _DS:
        import div_search as S
        rd = S.pd.read_csv
        if m.sym == "ES":
            S.pd.read_csv = lambda p, *a, **k: rd(p.replace("NQ_5m", "ES_5m") if isinstance(p, str) else p, *a, **k)
        try:
            _DS[m.sym] = (S, S.Days())
        finally:
            S.pd.read_csv = rd
    return _DS[m.sym]


def run_noise(m, late=0, vm=1.0, start=(10, 0), exit="trail", maxn=99, lb=14):
    S, B = _days(m)
    S._D["d"] = B
    if m.sym == "ES" and "run_na_es" not in S.__dict__:
        import inspect
        exec(inspect.getsource(S.run_na).replace("def run_na(", "def run_na_es(").replace("max(10.0, 0.25 * sg)", "max(2.5, 0.25 * sg)"), S.__dict__)
    W = (S.run_na_es if m.sym == "ES" else S.run_na)(dict(fam="NA", vm=vm, start=start, maxn=maxn, exit=exit, upd="check", lb=lb), B=B)
    out = []
    for w in W:
        if late:
            w = S.walk(B, w["k"], w["j"] + late, w["dir"], w["stop0"], "trail" if exit == "trail" else "fixed", trail=S.na_trail(B, vm, lb, w["dir"]), upd="check") 
            if w is None:
                continue
        out.append(noise_trade(m, B, w))
    return out


def noise_trade(m, B, w):
    k, s = w["k"], w["dir"]
    e, x = m.tix[int(B.t[k, w["j"] + 1])], m.tix[int(B.t[k, w["exit_j"]])]
    why = "STOP" if w["exit"] == "STOP" else "TIME"
    ref = w["entry"] - s * T
    px = w["exit_px"] + s * T                                             # walk() already took 1 tick off each side
    return dict(e=e, x=x, s=s, ref=ref, st=w["stop0"], risk=abs(ref - w["stop0"]), px=px, why=why, d=int(m.D[e]), tg=None, rule="NOISE",
                k=int(np.searchsorted(m.day, m.D[e])))


# ---------------------------------------------------------------- one account: all signals in time order, no long and short at once
def book(m, trades, c=MID, size=1, loss=None, gain=None, maxn=None, cap=None, hedge=False):
    """-> list of taken trades with usd, skipped count, {day: (pnl, low, n)}; low = worst open + closed result inside the day on 5m bars"""
    pv = PV[m.sym]
    byday = {}
    for t in trades:
        byday.setdefault(t["d"], []).append(t)
    taken, skipped, days = [], 0, {}
    for d in sorted(byday):
        L = sorted(byday[d], key=lambda t: (t["e"], t["x"]))
        tk = []
        for t in L:
            op = [u for u in tk if u["x"] > t["e"] or (u["x"] == t["e"] and u["why"] != "TIME")]
            done = sum(u["usd"] for u in tk if u not in op) if (loss or gain) else 0.0
            if (not hedge and any(u["s"] != t["s"] for u in op)):
                skipped += 1
                continue
            if (loss and done <= -loss) or (gain and done >= gain) or (maxn and len(tk) >= maxn) or (cap and t["risk"] * pv > cap):
                continue
            u = dict(t)
            u["usd"] = cost(m, t, c) * size
            tk.append(u)
        if not tk:
            continue
        lo, a, z = 0.0, min(u["e"] for u in tk), max(u["x"] for u in tk)
        eq = np.zeros(z - a + 1)
        for u in tk:
            i, j = u["e"] - a, u["x"] - a
            ent = u["ref"] + u["s"] * c[0] * T
            w = ((m.L[u["e"]:u["x"]] - ent) if u["s"] > 0 else (ent - m.H[u["e"]:u["x"]])) * pv * size - FEE * size
            eq[i:j] += w
            eq[j:] += u["usd"]
        days[d] = (sum(u["usd"] for u in tk), min(0.0, float(eq.min())), len(tk))
        taken += tk
    return taken, skipped, days


# ---------------------------------------------------------------- numbers
def stats(m, tr, key="usd"):
    """per period: trades, per week, win %, PF, net, $ a month, worst drop, losing months, share of days with a trade"""
    fd = m.day[m.full]
    out = {}
    for n, (a, z) in SPAN.items():
        nd = int(((fd >= a) & (fd <= z)).sum())
        x = np.array([t[key] for t in tr if a <= t["d"] <= z])
        if len(x) < 5 or not nd:
            continue
        g, l = x[x > 0].sum(), -x[x < 0].sum()
        eq = np.r_[0, np.cumsum([t[key] for t in sorted((t for t in tr if a <= t["d"] <= z), key=lambda t: t["x"])])]
        mo = {}
        for d in fd[(fd >= a) & (fd <= z)]:
            mo.setdefault(ds(d)[:7], 0.0)
        for t in tr:
            if a <= t["d"] <= z:
                mo[ds(t["d"])[:7]] = mo.get(ds(t["d"])[:7], 0.0) + t[key]
        v = np.array(list(mo.values()))
        out[n] = dict(n=len(x), wk=round(len(x) / nd * 5, 2), win=round(100 * (x > 0).mean()), pf=round(g / l, 2) if l else None, net=round(x.sum()),
                      mo=round(x.sum() / nd * 21), dd=round(float((np.maximum.accumulate(eq) - eq).max())), median_month=round(float(np.median(v))),
                      losing_months=f"{int((v < 0).sum())}/{len(v)}", worst_month=round(float(v.min())),
                      days_traded=round(100 * len({t['d'] for t in tr if a <= t['d'] <= z}) / nd))
    return out


def daily(m, tr, key="usd"):
    """vector over all cash days (zero days in); a trade on a day without a full session is put on that day only if the day is listed"""
    dd = m.day[m.rt]
    pos = {int(d): i for i, d in enumerate(dd)}
    v = np.zeros(len(dd))
    for t in tr:
        if t["d"] in pos:
            v[pos[t["d"]]] += t[key]
    return dd, v
