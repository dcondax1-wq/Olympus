"""Claude's odds, scored. Paper research.   python -X utf8 odds.py table | base PRICE ADR LEVEL [LEVEL..] | score | days | selftest

A daily plan may carry an extra key (tools/discretion/plan.py ignores unknown keys with a warning, the grader is not affected):
 "odds": [{"q": "touch", "level": 28333.0, "base": 0.46, "p": 0.46}, {"q": "close_up", "base": 0.5, "p": 0.5}, {"q": "range_over", "level": 480, "base": 0.5, "p": 0.55}]
touch = the 09:30-16:00 session trades at the level; close_up = it closes above its open; range_over = its high minus low is above `level` points.
base = the formula's number, written before any opinion; p = Claude's final number."""
import glob, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "research", "structure"))
from bars import load  # noqa: E402
CUTS = [0, .1, .2, .3, .45, .6, .8, 1.0, 1.4, 99]

def table():
    df = load("NQ", "5m"); df = df[df.day >= "2021-10-18"]; r = df[(df.mins >= 570) & (df.mins < 960)]
    px = df[df.mins == 515].set_index("day")["close"]                       # the bar 08:35-08:40
    S = [(d, g.high.max(), g.low.min(), g.close.iloc[-1]) for d, g in r.groupby("day", sort=True) if len(g) == 78]; X = []
    for i in range(20, len(S)):
        d, h, l, _ = S[i]
        if d not in px.index: continue
        adr = np.mean([s[1] - s[2] for s in S[i-20:i]])
        X += [(d, abs(lv - px[d])/adr, float(l <= lv <= h)) for lv in S[i-1][1:]]
    day = np.array([x[0] for x in X]); D = np.array([x[1] for x in X]); y = np.array([x[2] for x in X]); L = day < "2025"; out = []; p = np.zeros(len(y))
    for a, b in zip(CUTS, CUTS[1:]):
        m = (D >= a) & (D < b); v = y[m & L].mean(); p[m] = v
        out.append(dict(lo=a, hi=b, p=round(v, 3), n=int((m & L).sum()), check=round(y[m & ~L].mean(), 3), n_check=int((m & ~L).sum())))
    bs = np.mean((p[~L] - y[~L])**2); b0 = np.mean((y[L].mean() - y[~L])**2)
    return dict(cut="08:40 ET", rows=out, brier_check=round(bs, 4), brier_average=round(b0, 4), skill_check=round(1 - bs/b0, 3))

def base(price, adr, levels, t):
    return {lv: next(r["p"] for r in t["rows"] if r["lo"] <= abs(lv - price)/adr < r["hi"]) for lv in levels}

def outcome(o, s):
    if o["q"] == "touch": return float(s["rth_low"] <= o["level"] <= s["rth_high"])
    if o["q"] == "close_up": return float(s["rth_close"] > s["rth_open"])
    if o["q"] == "range_over": return float(s["rth_high"] - s["rth_low"] > o["level"])
    raise ValueError(o["q"])

def summary(rows):
    """rows = (day, base, p, y). The day is the unit: questions of one day move together."""
    if not rows: return dict(days=0, questions=0, note="no scored odds yet")
    d, b, p, y = map(np.array, zip(*[(r[0], r[1], r[2], r[3]) for r in rows])); g = (b - y)**2 - (p - y)**2
    daily = np.array([g[d == k].mean() for k in np.unique(d)]); n = len(daily); se = daily.std(ddof=1)/n**.5 if n > 1 else float("nan")
    cal = [dict(said=f"{a:.0%}-{a+.2:.0%}", n=int(m.sum()), said_avg=round(float(p[m].mean()), 3), happened=round(float(y[m].mean()), 3))
           for a in (0, .2, .4, .6, .8) if (m := (p >= a) & (p < a + .2 + (a == .8))).any()]
    return dict(days=n, questions=len(y), brier=round(float(np.mean((p - y)**2)), 4), brier_base=round(float(np.mean((b - y)**2)), 4), gain_per_day=round(float(daily.mean()), 5),
                t=round(float(daily.mean()/se), 2) if se and se == se else None, calibration=cal)

def score(journal=os.path.join(ROOT, "research", "discretion", "journal")):
    rows = []
    for f in sorted(glob.glob(os.path.join(journal, "20*.plan.json"))):
        g = f.replace(".plan.json", ".result.json"); plan = json.load(open(f, encoding="utf-8"))
        if not plan.get("odds") or not os.path.exists(g): continue
        res = json.load(open(g, encoding="utf-8"))
        if (res.get("proof") or {}).get("state") != "ok": continue
        rows += [(plan["date"], o["base"], o["p"], outcome(o, res["session"])) for o in plan["odds"]]
    return summary(rows)

def days(m=400, q=5, grid=(30, 60, 125, 250, 500)):
    """truth = formula + a real move z; Claude sees z only partly: skill 1 = all signal, 0 = all noise. Moves of 0.4 logit (about 10 points)."""
    rng = np.random.default_rng(3); out = {}
    for skill in (0, .5, 1):
        hit = {n: 0 for n in grid}; bad = dict(hit)
        for _ in range(m):
            N = max(grid)*q; h = rng.normal(0, .9, N); z = rng.normal(0, .4, N); e = rng.normal(0, .4, N); sg = lambda v: 1/(1 + np.exp(-v))
            y = (rng.random(N) < sg(h + z)); p = sg(h + skill*z + math.sqrt(1 - skill**2)*e); g = ((sg(h) - y)**2 - (p - y)**2).reshape(-1, q).mean(1)
            for n in grid:
                t = g[:n].mean()/(g[:n].std(ddof=1)/n**.5); hit[n] += t >= 1.645; bad[n] += t <= -1.645
        out[skill] = {n: dict(better=round(hit[n]/m*100), worse=round(bad[n]/m*100)) for n in grid}
    return out

def selftest():
    s = dict(rth_open=100, rth_high=110, rth_low=90, rth_close=95)
    assert outcome(dict(q="touch", level=110), s) == 1 and outcome(dict(q="touch", level=111), s) == 0 and outcome(dict(q="close_up"), s) == 0 and outcome(dict(q="range_over", level=19), s) == 1
    r = summary([("a", .5, .9, 1), ("a", .5, .9, 1), ("b", .5, .9, 0)]); assert r["days"] == 2 and r["brier"] > r["brier_base"] and r["calibration"][0]["n"] == 3
    r = summary([("a", .5, 1.0, 1)]); assert r["t"] is None and r["brier"] == 0 and r["calibration"][0]["happened"] == 1
    assert summary([])["days"] == 0; print("selftest ok")

if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else "score"; T = os.path.join(HERE, "odds_table.json")
    if c == "table": t = table(); json.dump(t, open(T, "w"), indent=1); print(json.dumps(t, indent=1))
    elif c == "base": print(base(float(sys.argv[2]), float(sys.argv[3]), [float(x) for x in sys.argv[4:]], json.load(open(T))))
    elif c == "days": r = days(); json.dump(r, open(os.path.join(HERE, "days.json"), "w"), indent=1); print(json.dumps(r, indent=1))
    elif c == "selftest": selftest()
    else: print(json.dumps(score(), indent=1))
