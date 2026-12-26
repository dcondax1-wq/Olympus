"""s-orbdeep: the gap opening-range rule taken apart (PREREG.md). rt.py is the red team's own engine (same day, copied). Paper research only.
    python3 deep.py    # results.json, about a minute"""
import json, sys
from multiprocessing import Pool
from rt import *
PERS = [("A1", "2021-10-18", "2023-12-31"), ("A2", "2024-01-01", "2025-12-31"), ("B1", "2026-01-01", "2026-06-30"), ("B2", "2026-07-01", "2026-12-17")]
BASE = dict(rng=60, gap=.10, stop=.5, goal=2.0, last=900, out=955)
m, es, nd = Mkt("NQ"), Mkt("ES"), news_days()


def sig(m, k, p, bars=None):
    """-> (entry bar index, side, stop, goal price, close) or None. bars = [(close, index of the bar to enter on)] replaces the 5-minute closes"""
    q, f = m.prev.get(k), m.first[k]
    if q is None or f < 0 or m.M[f] != 570 or int(m.days[k]) in nd: return None
    adr = m.adr[20][m.pos[k]]; ib = m.idx(k, 570, 570 + p["rng"])
    if len(ib) < p["rng"] // 5 or not np.isfinite(adr) or len(m.idx(k, 570, 960)) < 20: return None
    g = (m.ro[k] - m.rc[q]) / adr; s = 1 if g > 0 else -1
    if abs(g) < p["gap"] or g == 0: return None
    hi, lo = m.H[ib].max(), m.L[ib].min(); st = (hi - p["stop"] * (hi - lo)) if s == 1 else (lo + p["stop"] * (hi - lo))
    seq = bars if bars is not None else [(m.C[i], i + 1, m.M[i]) for i in m.idx(k, 570 + p["rng"], p["last"] + 1)]
    for c, e, mm in seq:
        if mm < 570 + p["rng"] or mm > p["last"]: continue
        if (c > hi) if s == 1 else (c < lo):
            return (k, int(e), s, st, None if p["goal"] is None else c + s * p["goal"] * abs(c - st), c)
    return None


def trade(m, x, p, ein=1, eout=1, shrink=None):
    """1 micro, $; ein / eout = ticks lost on entry / exit; shrink = $ cap that pulls the stop in"""
    k, e, s, st, tg, c = x; n = len(m.T)
    if e + 1 >= n or m.D[e] != m.days[k] or m.S[e + 1] != m.S[e] or m.M[e] >= p["out"]: return None
    ref = m.O[e]; pv = PV[m.sym]
    if (ref - st) * s <= 0: return None
    if shrink and abs(ref - st) * pv > shrink: st = ref - s * int(shrink / pv / TICK) * TICK
    j, px = e, None
    while True:
        if (m.L[j] <= st) if s == 1 else (m.H[j] >= st): px = st if j == e else (min(st, m.O[j]) if s == 1 else max(st, m.O[j])); break
        if tg is not None and ((m.H[j] >= tg) if s == 1 else (m.L[j] <= tg)): px = tg if j == e else (max(tg, m.O[j]) if s == 1 else min(tg, m.O[j])); break
        z = j + 1
        if z >= n or m.D[z] != m.D[e] or m.S[z] != m.S[e] or m.M[z] >= p["out"]: px = m.C[j]; break
        j = z
    return {"d": int(m.D[e]), "e": e, "s": s, "risk": abs(ref - st) * pv, "usd": ((px - ref) * s - (ein + eout) * TICK) * pv - FEE, "t": int(m.T[e])}


def book(m, p, **kw):
    o = (sig(m, int(k), p) for k in m.rt); return [t for t in (trade(m, x, p, **kw) for x in o if x) if t]


def tab(tr, key="usd"):
    o = {}
    for nm, a, z in PERS + [("21-25", "2021-10-18", "2025-12-31"), ("2026", "2026-01-01", "2026-12-17")]:
        x = np.array([t[key] for t in tr if dn(a) <= t["d"] <= dn(z)]); o[nm] = [len(x), round(float(x.sum())), pf(x) if len(x) else None, round(dd(x)) if len(x) else 0]
    return o


def show(nm, t): print(f"{nm:34}", {k: v[:3] for k, v in t.items()}, "dd", t["21-25"][3], t["2026"][3])


def neighbours():
    V = [("rng", v) for v in (30, 45, 50, 55, 65, 70, 75, 90)] + [("gap", v) for v in (0, .05, .15, .20, .30)] + [("stop", v) for v in (.25, .75, 1.0)] + [("goal", v) for v in (1.0, 1.5, 2.5, 3.0, None)] + [("last", v) for v in (720, 780, 840)] + [("out", v) for v in (900, 930)]
    return {f"{a}={v}": tab(book(m, {**BASE, a: v})) for a, v in V}


def shifted():
    o = {}; m1 = Mkt("NQ", "1m")
    for sh in range(5):                                                      # 2026: closes at minute sh of every five
        tr = []
        for k in m1.rt:
            k = int(k); q = m1.prev.get(k)
            if q is None or m1.days[k] < dn("2026-01-01") or m1.days[k] > dn("2026-12-17"): continue
            j = np.flatnonzero(m.days == m1.days[k])
            if not len(j) or m.prev.get(int(j[0])) is None: continue
            k5 = int(j[0]); i = m1.idx(k, 630, 906); seq = [(m1.C[a], a + 1, m1.M[a] - 4) for a in i if (m1.M[a] + 1) % 5 == sh]
            x = sig(m, k5, BASE, seq)                                       # range, gap and day size from the 5m file, closes from 1m
            if x: x = (k, *x[1:]); t = trade(m1, x, BASE); tr += [t] if t else []
        o[f"5m closes shifted {sh} min (2026)"] = tab(tr)
    for w in (2, 3):
        for sh in range(w):
            tr = []
            for k in m.rt:
                k = int(k); i = m.idx(k, 630, 905); seq = [(m.C[a], a + 1, m.M[a] - 5 * (w - 1)) for a in i if ((m.M[a] - 625) // 5) % w == sh]
                x = sig(m, k, BASE, seq); t = trade(m, x, BASE) if x else None; tr += [t] if t else []
            o[f"{5 * w}m closes, offset {5 * sh} min"] = tab(tr)
    return o


AC = {"25K": dict(dd=1000, tgt=1500, day=600, cap=20, buf=1100, first=250, req=1000, fee=63.0), "50K": dict(dd=2000, tgt=3000, day=1000, cap=40, buf=2100, first=500, req=2000, fee=91.80)}


def acct(days, path, a, mode):
    """one eval bought once: pass -> funded from $0 -> payouts (80%, first at the minimum, then the max request, 4 at most)"""
    bal = peak = cash = 0.0; fu = False; passed = paid = 0; best = cyc = 0.0; nd_ = 0
    for i in path:
        fl = min(peak - a["dd"], 100); x = days[i]
        if x is not None:
            r, u, ru, uu = x; room = bal - fl
            if mode == "shrink": r, u = ru, uu
            su = r + FEE + 1; q = 1
            if mode in ("skip", "shrink"): q = int(250 / r) if r <= 250.01 else 0
            elif mode in (.2, .4): q = int(mode * room / su)
            q = min(q, a["cap"], int((room - 1) / su))
            if q > 0: bal += q * u; cyc += q * u; best = max(best, q * u); nd_ += 1
        if bal <= fl: return passed, paid, cash
        peak = max(peak, bal)
        if not fu:
            if bal >= a["tgt"]: fu, passed, bal, peak, best, cyc, nd_ = True, 1, 0.0, 0.0, 0.0, 0.0, 0
        elif nd_ >= 2 and cyc > 0 and best <= .5 * cyc:
            ask = a["first"] if paid == 0 and bal >= a["buf"] + a["first"] else (a["req"] if paid and bal >= a["buf"] + a["req"] else 0)
            if ask: bal -= ask; cash += .8 * ask; paid += 1; best = cyc = 0.0; nd_ = 0
            if paid >= 4: break
    return passed, paid, cash


def evals(z):
    ac, mode, nm, a0, z0 = z; B = {t["d"]: (t["risk"], t["usd"]) for t in book(m, BASE)}; S = {t["d"]: (t["risk"], t["usd"]) for t in book(m, BASE, shrink=250)}
    D = [None if int(d) not in B else (*B[int(d)], *S[int(d)]) for d in m.days[m.rt] if dn(a0) <= d <= dn(z0)]; rng = np.random.default_rng(3); r = []
    for _ in range(2000):
        st = rng.integers(0, len(D), 252 // 5 + 1); r.append(acct(D, ((st[:, None] + np.arange(5)).ravel()[:252]) % len(D), AC[ac], mode))
    r = np.array(r, float); return f"{ac}|{mode}|{nm}", {"pass": round(100 * r[:, 0].mean(), 1), "first_payout": round(100 * (r[:, 1] > 0).mean(), 1), "payout_usd": round(r[:, 2].mean()), "per_fee_dollar": round(r[:, 2].mean() / AC[ac]["fee"], 2)}


def paper(tr):
    """60-session paper test: blocks of 5 sessions; no-edge copy = the same day traded on a random side (stop and goal mirrored)"""
    rt_, rng = m.rt, np.random.default_rng(9); d2 = {int(m.days[k]): i for i, k in enumerate(rt_)}; n = len(rt_); edge = np.zeros(n); flip = np.zeros(n); has = np.zeros(n, bool)
    for t in tr:
        k = int(np.flatnonzero(m.days == t["d"])[0]); x = sig(m, k, BASE); ref = m.O[x[1]]; y = (k, x[1], -x[2], 2 * ref - x[3], 2 * ref - x[4], x[5]); u = trade(m, y, BASE, ein=EIN, eout=EOUT)
        i = d2[t["d"]]; edge[i], flip[i], has[i] = t["usd"], u["usd"], True
    pool = np.array([i for i, k in enumerate(rt_) if dn("2021-10-18") <= m.days[k] <= dn("2025-12-31")]); o = {}
    def draw(H, N=6000):
        st = rng.integers(0, len(pool), (N, H // 5 + 1)); ix = pool[((st[:, :, None] + np.arange(5)).reshape(N, -1)[:, :H]) % len(pool)]
        c = rng.random(ix.shape) < .5; good = edge[ix]; none = np.where(c, edge[ix], flip[ix]); return good, none, has[ix].sum(1)
    for H in (60, 120, 250, 500, 750, 1000):
        g, z, nt = draw(H); cut = float(np.quantile(z.sum(1), .90)); o[H] = {"trades_typical": int(np.median(nt)), "pass_mark_$": round(cut), "no_edge_passes_%": 10, "real_edge_passes_%": round(100 * float((g.sum(1) > cut).mean()), 1),
            "real_edge_loses_%": round(100 * float((g.sum(1) < 0).mean()), 1), "no_edge_makes_money_%": round(100 * float((z.sum(1) > 0).mean()), 1), "real_edge_5%_worst_$": round(float(np.quantile(g.sum(1), .05)))}
    return o


EIN, EOUT = 1, 1
if __name__ == "__main__":
    R = {"base": tab(book(m, BASE)), "ES base": tab(book(es, BASE))}; show("base", R["base"]); show("ES", R["ES base"])
    R["neighbours"] = neighbours(); R["shifted"] = shifted()
    R["slippage"] = {f"{a}+{b} ticks": tab(book(m, BASE, ein=a, eout=b)) for a, b in ((1, 1), (2, 2), (3, 3), (8, 1))}
    R["caps"] = {}
    for c in (100, 150, 250):
        t = book(m, BASE); R["caps"][f"${c} skip"] = tab([x for x in t if x["risk"] <= c]); R["caps"][f"${c} shrink"] = tab(book(m, BASE, shrink=c)); R["caps"][f"${c} shrink, measured fills"] = tab(book(m, BASE, shrink=c, ein=8, eout=1))
    for g in ("neighbours", "shifted", "slippage", "caps"):
        print("--", g)
        for k, v in R[g].items(): show(k, v)
    P = [("21-25", "2021-10-18", "2025-12-31"), ("2026", "2026-01-01", "2026-12-17"), ("Jul-Dec 2026", "2026-07-01", "2026-12-17")]
    with Pool(3) as p: R["evals"] = dict(p.map(evals, [(a, mo, *q) for a in AC for mo in ("1 micro", "skip", "shrink", .2, .4) for q in P]))
    for k, v in R["evals"].items(): print(k, v)
    EIN, EOUT = 8, 1; R["paper"] = paper(book(m, BASE, ein=8, eout=1))
    for k, v in R["paper"].items(): print(k, v)
    json.dump(R, open(os.path.join(HERE, "results.json"), "w"), indent=1)
