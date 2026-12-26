"""step 6: the two sizing cards on an account model of my own, with trades the live bot could really take and the measured slippage"""
import json, pickle, sys
from multiprocessing import Pool
from step1_rules import *
X = pickle.load(open(os.path.join(CACHE, "X.pkl"), "rb"))
LT = [q for q in pickle.load(open(os.path.join(CACHE, "L.pkl"), "rb")) if q["bot"] == "lit"]
SPL = {"2026 Jan-Jun": ("2026-01-01", "2026-06-30"), "2026 Jul-Dec": ("2026-07-01", "2026-12-22"), "2021-25": ("2021-10-18", "2025-12-31")}
START = json.load(open(os.path.join(ROOT, "research/foundry/s-funded/results.json")))["now"]      # the account state lives there, not repeated here
if "bal" not in START: raise SystemExit("start state missing")
def daysof(split, extra, lit=False):
    a, z = SPL[split]; D = {}
    for k in m.rt:
        d = ds(m.days[k])
        if a <= d <= z and not ("2026-10-14" <= d <= "2026-10-25"): D[d] = []
    for q in X + (LT if lit else []):
        if q["day"] in D: D[q["day"]].append((q["t0"], q["risk"], q["usd"] - extra * 0.5 * (q["bot"] == "atlas"), q["bot"]))
    return [sorted(v) for v in D.values()]
def idx(rng, n, H, B): 
    st = rng.integers(0, n, H // B + 1); return ((st[:, None] + np.arange(B)).ravel()[:H]) % n
def funded(days, path, lim, bal=START["bal"], peak=START["peak"], best=START["best"], paid_n=0):
    """funded Builder 25K: $1,000 end-of-day trailing floor to +$100, $600 day pause, first payout $250 at $1,350, then $1,000 at $2,100, best day <= 50%"""
    cash, cyc, last, first, c0 = 0.0, 20, -9, None, 0.0; pr = bal
    for k, i in enumerate(path):
        fl = min(peak - 1000, 100); dp, n = 0.0, 0
        for _, risk, u, _b in days[i]:
            room = bal + dp - fl; one = risk * 2 + FEE + 2
            if room < 100 or dp <= -600 or n >= 2: break
            q = max(1, int(0.2 * room / (risk * 2))) if lim != "20" else int(0.2 * room / one)
            q = min(q, 20, int((room - 1) / one))
            if isinstance(lim, float) and one > lim * room: q = 0
            if q < 1: continue
            dp += q * u; n += 1
        bal += dp; pr += dp; best = max(best, dp); cyc += n > 0
        if bal - fl < 100: return cash, first, k
        peak = max(peak, bal)
        if bal - min(peak - 1000, 100) < 100: return cash, first, k
        if cyc >= 2 and pr > 0 and best <= 0.5 * pr and k - last >= 2:
            ask = 250 if paid_n == 0 and bal >= 1350 else (1000 if paid_n and bal >= 2100 and pr >= 250 else 0)
            if ask:
                bal -= ask; cash += 0.8 * ask; paid_n += 1; pr = best = 0.0; cyc = 0; last = k; first = k if first is None else first
                if paid_n >= 4: return cash, first, None
    return cash, first, None
def rapid(days, path, f, lit):
    """Rapid 25K eval, $1,500 target, $1,000 trailing, $500 day stop, best day <= 30%, 4 days; ATLAS at min($250 x f, 30% of room)"""
    bal = peak = best = 0.0; nd = 0
    for k, i in enumerate(path):
        fl = min(peak - 1000, 100); dp, n = 0.0, 0; cap = 0.3 * 1500 * 0.95
        for _, risk, u, b in days[i]:
            room = bal + dp - fl; su = risk * 2 + FEE
            if room < 100 or dp <= -500 or dp >= cap or n >= 2: break
            r = min(250 * f, 0.3 * room, 500 + dp) if b == "atlas" else 0.4 * room
            q = min(20, int(r / su), int((room - 1) / su)); need = cap - dp
            w = 1.9 * su
            if q * w >= need: q = min(q, math.ceil(need / w))
            if q < 1: continue
            dp += q * u; n += 1
        bal += dp; nd += n > 0; best = max(best, dp)
        if bal <= fl: return "fail", k
        peak = max(peak, bal)
        if bal >= 1500 and best <= 0.3 * bal and nd >= 4: return "pass", k
        if bal - min(peak - 1000, 100) < 100: return "fail", k
    return "open", 60
def job(a):
    kind, split, extra, B, seed, opt = a; rng = np.random.default_rng(seed); N = 1500
    if kind == "funded":
        D = daysof(split, extra); P = [idx(rng, len(D), 126, B) for _ in range(N)]
        o = {}
        for lim in (None, "20", 0.3, 0.4):
            r = [funded(D, p, lim) for p in P]
            o[str(lim)] = {"first18": round(100 * np.mean([x[1] is not None and x[1] < 18 for x in r]), 1), "lost18": round(100 * np.mean([x[2] is not None and x[2] < 18 for x in r]), 1),
                           "lost126": round(100 * np.mean([x[2] is not None for x in r]), 1), "usd126": round(float(np.mean([x[0] - 63 * (x[2] is not None) for x in r])))}
        return a, o
    D = daysof(split, extra, opt); P = [idx(rng, len(D), 60, B) for _ in range(N)]; o = {}
    for f in (0.5, 0.75, 1.0):
        r = [rapid(D, p, f, opt) for p in P]; o[str(f)] = {"pass": round(100 * np.mean([x[0] == "pass" for x in r]), 1), "fail": round(100 * np.mean([x[0] == "fail" for x in r]), 1)}
    return a, o
if __name__ == "__main__":
    J = [("funded", s, e, B, 1, None) for s in SPL for e in (4, 7) for B in (1, 5, 10)] + [("funded", s, 4, 5, sd, None) for s in SPL for sd in (2, 3)]
    J += [("rapid", s, e, B, 1, l) for s in SPL for e in (0, 7) for B in (1, 5) for l in (True, False)] + [("rapid", s, 0, 5, sd, False) for s in SPL for sd in (2, 3)]
    out = {}
    with Pool(4) as p:
        for a, o in p.imap(job, J):
            out["|".join(map(str, a))] = o; print(a, o, flush=True)
    json.dump(out, open("step6.json", "w"), indent=1)
