"""k-ai: journal-trade test (A) and the two simulations (B, C). Rules: PREREG.md.   python -X utf8 run.py [--smoke]"""
import csv, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "research", "structure"))
from bars import load  # noqa: E402
SMOKE = "--smoke" in sys.argv
TICK, USD, COST, STOP, TGT, LAST_ENTRY = 0.25, 2.0, 2.90, 0.11, 0.22, 30  # bars 09:30..11:55 = 30 bars
PER = [("2021-24", "2021", "2025"), ("2025", "2025", "2026"), ("2026 Jan-Jun", "2026", "2026-07"), ("2026 Jul on", "2026-07", "2027")]

def sessions():
    df = load("NQ", "5m"); df = df[(df.mins >= 570) & (df.mins < 960) & (df.day >= "2021-10-18")]
    out = [(d, g[["open", "high", "low", "close"]].to_numpy(float)) for d, g in df.groupby("day", sort=True) if len(g) == 78]
    rows = []
    for i in range(20, len(out)):
        adr = np.mean([b[:, 1].max() - b[:, 2].min() for _, b in out[i-20:i]])
        p = out[i-1][1]; rows.append((out[i][0], out[i][1], adr, p[:, 1].max(), p[:, 2].min()))
    return rows

def trade(b, level, d, adr):
    """d = +1 long / -1 short. The level is touched from the side the open is on; first touch in the window; $ and R."""
    up = b[0, 0] < level
    hit = np.nonzero((b[:LAST_ENTRY, 1] >= level) if up else (b[:LAST_ENTRY, 2] <= level))[0]
    if not len(hit): return None
    i = int(hit[0]); e = level + d*TICK; s = level - d*STOP*adr; t = level + d*TGT*adr; x = None
    lo = lambda k: b[k, 2] if d > 0 else b[k, 1]
    hi = lambda k: b[k, 1] if d > 0 else b[k, 2]
    if d*(lo(i) - s) <= 0: x = s
    for k in range(i+1, 78):
        if x is not None: break
        if k == 77: x = b[76, 3]; break
        if d*(b[k, 0] - s) <= 0: x = b[k, 0]
        elif d*(lo(k) - s) <= 0: x = s
        elif d*(hi(k) - t) >= 0: x = t
    usd = d*(x - e)*USD - COST; return usd, usd/(abs(e - s)*USD + COST), x == t

def setups(rows):
    return [(r[0], r[1], r[2], lv, side) for r in rows for lv, side in ((r[3], 1), (r[4], -1)) if side*(lv - r[1][0, 0]) > 0]

def stats(x):
    if not len(x): return dict(n=0)
    u = np.array([a[0] for a in x]); R = np.array([a[1] for a in x])
    return dict(n=len(x), win=round(float(np.mean([a[2] for a in x]))*100, 1), R=round(R.mean(), 4), se=round(R.std(ddof=1)/len(R)**.5, 4),
                usd=round(u.mean(), 2), total=round(u.sum()), pf=round(u[u > 0].sum()/max(-u[u < 0].sum(), 1e-9), 2))

def test_a():
    rows = sessions(); S = setups(rows); rng = np.random.default_rng(1225); res = dict(sessions=len(rows), first=rows[0][0], last=rows[-1][0])
    for name, sgn in (("A1 fade", -1), ("A2 break", 1)):
        T = [(d, trade(b, lv, side*sgn, adr)) for d, b, adr, lv, side in S]; T = [(d, r) for d, r in T if r]
        out = {"all": stats([r for _, r in T])}
        for p, a, z in PER: out[p] = stats([r for d, r in T if a <= d < z])
        dist = {k: np.array([abs(lv - b[0, 0])/adr for d, b, adr, lv, sd in S if sd == k]) for k in (1, -1)}; null = []
        for _ in range(20 if SMOKE else 500):
            q = [trade(b, round((b[0, 0] + side*rng.choice(dist[side])*adr)*4)/4, side*sgn, adr) for d, b, adr, lv, side in S]
            null.append(np.mean([r[1] for r in q if r]))
        out["placebo_R"] = round(float(np.mean(null)), 4); out["p"] = round((1 + sum(v >= np.mean([r[1] for _, r in T]) for v in null))/(1 + len(null)), 4)
        out["pass"] = bool(all(out[p]["total"] > 0 for p, _, _ in PER) and out["p"] <= .05); res[name] = out
    return res

def shape():
    x = np.array([float(r["R"]) for r in csv.DictReader(open(os.path.join(ROOT, "research/quant/x-blind/graded.csv"))) if r["R"]]); return x - x.mean()

LOOKS = ((100, 2.3), (200, 2.3), (400, 2.3))  # trades, t-value needed for "edge shown"
def sim_b():
    x = shape(); rng = np.random.default_rng(7); sd = x.std(ddof=1); m = 1000 if SMOKE else 20000; out = dict(sd=round(sd, 3), rules={}, need={}, at30={})
    for mu in (0, .05, .1, .2, .3):
        if mu: out["need"][mu] = math.ceil(((1.645 + .8416)*sd/mu)**2)
        d = rng.choice(x, (m, 400)) + mu; c = d.cumsum(1); alive = np.ones(m, bool); proof = stop = 0; row = {}
        dd = (np.maximum.accumulate(np.maximum(c, 0), 1) - c).max(1)
        for n, tc in LOOKS:
            mean = d[:, :n].mean(1); t = mean/(d[:, :n].std(1, ddof=1)/n**.5)
            a = alive & (t >= tc); b = alive & ~a & (mean < 0); proof += a.sum(); stop += b.sum(); alive &= ~(a | b); row[n] = [round(proof/m*100, 1), round(stop/m*100, 1)]
        out["rules"][mu] = row; out["at30"][mu] = dict(net_positive=round((c[:, 29] > 0).mean()*100, 1), median_dd_400=round(float(np.median(dd)), 1))
    return out

def sim_c():
    x = shape(); rng = np.random.default_rng(9); m = 500 if SMOKE else 10000; out = {}
    for mu in (0, .1, .2):
        for risk in (50, 100, 150, 250):
            pnl = (rng.choice(x, (m, 250)) + mu)*risk; bal = np.zeros(m); floor = np.full(m, -1000.); st = np.zeros(m, int); day = np.zeros(m)
            for k in range(250):
                on = st == 0; bal[on] += pnl[on, k]; w = on & (bal >= 1500); f = on & (bal <= floor); st[w] = 1; st[f] = 2; day[w | f] = k + 1
                floor = np.maximum(floor, np.minimum(bal - 1000, 100))
            out[f"edge {mu}R, ${risk}"] = {"pass": round((st == 1).mean()*100, 1), "fail": round((st == 2).mean()*100, 1), "open": round((st == 0).mean()*100, 1), "days": int(np.median(day[st == 1])) if (st == 1).any() else None}
    return out

if __name__ == "__main__":
    r = dict(A=test_a(), B=sim_b(), C=sim_c())
    if not SMOKE: json.dump(r, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    print(json.dumps(r, indent=1))
