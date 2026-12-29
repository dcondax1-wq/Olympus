"""Lane discretion (night 12-28): days, early reads, plain plays, fills, scores. Rules: PREREG.md. Paper research only."""
from __future__ import annotations
import collections, json, math, os, random, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
for p in ("tools", "research/day-1215-amt", "research/discretion"):
    sys.path.insert(0, os.path.join(ROOT, p))
import div_search as S          # noqa: E402  (Days, run_na = the noise-area rule as published)
from amt import profile         # noqa: E402  (5m volume profile: POC, VAH, VAL)

T, PV, COMM, NB = 0.25, 2.0, 1.90, 78
OR, IB, LAST = 6, 12, 53        # first 30 min = cols 0..5, IB = cols 0..11, last signal bar closes 14:00
FILL, WORST = (4, 2), (8, 4)
SPANS = [("2021", "2021", "2021-12-31"), ("2022", "2022", "2022-12-31"), ("2023", "2023", "2023-12-31"), ("2024", "2024", "2024-12-31"),
         ("2025", "2025", "2025-12-31"), ("2021-25", "2021", "2025-12-31"), ("26H1", "2026", "2026-06-30"), ("26H2", "2026-07-01", "2026-12-31"),
         ("all", "2000", "2100")]


def open_type(o, h, l, c):      # word for word research/discretion/atlas.py open_type (first 6 bars)
    hi, lo, op, cl = h.max(), l.min(), o[0], c[-1]; R = hi - lo; k3 = 3
    if R <= 0: return "OA", 0
    if op - lo <= .10 * R and cl >= lo + .75 * R: return "OD", 1
    if hi - op <= .10 * R and cl <= hi - .75 * R: return "OD", -1
    le, he = int(np.argmin(l)) < k3, int(np.argmax(h)) < k3
    if le and op - lo > .10 * R and cl >= lo + .75 * R and cl > op: return "OTD", 1
    if he and hi - op > .10 * R and cl <= hi - .75 * R and cl < op: return "OTD", -1
    if le and op - l[:k3].min() >= .40 * R and cl > op: return "ORR", 1
    if he and h[:k3].max() - op >= .40 * R and cl < op: return "ORR", -1
    return "OA", 0


def day_type(o, h, l, c):
    """Hindsight Dalton day type (PREREG part 1)."""
    H, L = h.max(), l.min(); R = H - L; ih, il = h[:IB].max(), l[:IB].min(); up, dn = H > ih, L < il
    loc = (c[-1] - L) / R if R else .5
    if up and dn: return "neutral-extreme" if loc >= .75 or loc <= .25 else "neutral-center"
    if (max(0, H - ih) + max(0, il - L)) < .15 * R: return "normal"
    nb = 60; ed = np.linspace(L, H, nb + 1); cnt = np.zeros(nb)          # 30-minute TPO profile in 60 bins
    for p in range(13):
        a, b = l[p * 6:p * 6 + 6].min(), h[p * 6:p * 6 + 6].max(); cnt += (ed[1:] > a) & (ed[:-1] < b)
    s = cnt <= 1; i = 0
    while i < nb:
        if s[i]:
            j = i
            while j < nb and s[j]: j += 1
            if (j - i) >= .10 * nb and cnt[:i].sum() >= .2 * cnt.sum() and cnt[j:].sum() >= .2 * cnt.sum(): return "double-dist"
            i = j
        else: i += 1
    if R > 2 * (ih - il) and ((up and loc >= .75) or (dn and loc <= .25)): return "trend"
    return "normal-variation"


FAM = {"trend": "trend", "double-dist": "trend", "normal-variation": "onesided", "normal": "twosided", "neutral-center": "twosided", "neutral-extreme": "twosided"}


class Mkt:
    def __init__(s, sym="NQ"):
        if sym == "NQ": B = S.Days()
        else:
            rd = pd.read_csv; S.pd.read_csv = lambda p, *a, **k: rd(p.replace("NQ_5m", "ES_5m") if isinstance(p, str) else p, *a, **k)
            B = S.Days(); S.pd.read_csv = rd
        s.B, s.sym, s.pv = B, sym, 2.0 if sym == "NQ" else 5.0; n = len(B.days); s.floor = 10.0 if sym == "NQ" else 2.5
        rng = B.H.max(1) - B.L.min(1); s.adr = np.array([rng[k - 20:k].mean() if k >= 20 else np.nan for k in range(n)])
        ibr = B.H[:, :IB].max(1) - B.L[:, :IB].min(1); s.ibx = np.array([ibr[k] / ibr[k - 20:k].mean() if k >= 20 else np.nan for k in range(n)])
        # EMA20 of 5m closes on the whole series (night included)
        d = pd.read_csv(os.path.join(ROOT, "data", f"{sym}_5m.csv")); e = d.close.ewm(span=20, adjust=False).mean().to_numpy()
        m = dict(zip(d.time.to_numpy(np.int64), e)); s.ema = np.array([[m[t] for t in row] for row in B.t])
        s.raw = d
        R = []
        for k in range(n):
            o, h, l, c = B.O[k], B.H[k], B.L[k], B.C[k]; r = dict(k=k, day=B.days[k], adr=s.adr[k])
            r["ot"], r["otd"] = open_type(o[:OR], h[:OR], l[:OR], c[:OR]); r["or"] = (h[:OR].max() - l[:OR].min()) / s.adr[k]
            r["orb"] = "small" if r["or"] < .25 else "mid" if r["or"] <= .5 else "big"
            if k:
                ph, pl = B.H[k - 1].max(), B.L[k - 1].min(); poc, vah, val = profile(B.H[k - 1], B.L[k - 1], B.V[k - 1])
                r.update(pdh=ph, pdl=pl, pdc=B.C[k - 1, -1], poc=poc, vah=vah, val=val)
                r["loc"] = "out" if o[0] > ph or o[0] < pl else "inval" if val <= o[0] <= vah else "inrange"
            r["ibx"] = s.ibx[k]; r["ibw"] = "narrow" if s.ibx[k] < .8 else "wide" if s.ibx[k] > 1.2 else "normal"
            j = IB - 1; q = [np.sign(c[j] - o[0]), np.sign(c[j] - B.VW[k, j]), np.sign(c[j] - s.ema[k, j])]
            r["ai"] = 1 if min(q) > 0 else -1 if max(q) < 0 else 0
            ah, al, bh, bl = h[:6].max(), l[:6].min(), h[6:12].max(), l[6:12].min(); r["otf"] = 1 if bh > ah and bl > al else -1 if bh < ah and bl < al else 0
            r["dt"] = day_type(o, h, l, c); r["fam"] = FAM[r["dt"]]; r["dirday"] = abs(c[-1] - o[0]) >= .5 * (h.max() - l.min())
            r["r10"] = o[NB - 1] - c[OR - 1]; r["r1030"] = o[NB - 1] - c[IB - 1]
            R.append(r)
        s.R = pd.DataFrame(R)

    # one trade: enter at the open after bar j. Returns raw points + what happened (fills are charged in pnl())
    def walk(s, k, j, d, stop, tgt=None, late=0):
        B = s.B; e = j + 1 + late
        if e >= NB - 1: return None
        o, h, l = B.O[k], B.H[k], B.L[k]; ent = o[e]; mn = max(s.floor, .05 * s.adr[k])
        if (ent - stop) * d < mn: stop = ent - d * mn
        if tgt is not None and (tgt - ent) * d <= mn / 2: return None
        mae = 0.0; px = None
        for i in range(e, NB - 1):
            if (l[i] <= stop) if d > 0 else (h[i] >= stop):
                px = min(o[i], stop) if d > 0 else max(o[i], stop); ex = "STOP"; mae = min(mae, (px - ent) * d); break
            mae = min(mae, (l[i] - ent) if d > 0 else (ent - h[i]))
            if tgt is not None and ((h[i] > tgt) if d > 0 else (l[i] < tgt)): px = tgt; ex = "TARGET"; break
        if px is None: i, px, ex = NB - 1, o[NB - 1], "EOD"
        return dict(k=k, day=B.days[k], j=j + late, d=d, entry=ent, stop=stop, tgt=tgt, risk=(ent - stop) * d, exit_px=px, exit=ex, exit_j=i, pts=(px - ent) * d, mae=mae,
                    t_in=int(B.t[k, e]), t_out=int(B.t[k, i]))

    def rngof(s, k, clk):
        n = OR if clk == 10 else IB; return s.B.H[k, :n].max(), s.B.L[k, :n].min(), n

    def brk(s, k, clk, side=0, stopm="mid", ex="hold", last=LAST, late=0):
        hi, lo, n = s.rngof(k, clk); C = s.B.C[k]
        for j in range(n, last + 1):
            d = 1 if C[j] > hi else -1 if C[j] < lo else 0
            if not d: continue
            if side and d != side: continue
            ref = (hi + lo) / 2 if stopm == "mid" else (lo if d > 0 else hi); st = ref - d * T; e = s.B.O[k, min(j + 1, NB - 1)]
            return s.walk(k, j, d, st, e + 2 * d * abs(e - st) if ex == "2R" else None, late)
        return None

    def fade(s, k, clk, last=LAST, late=0, tg="far", side=0):
        hi, lo, n = s.rngof(k, clk); B = s.B; st = {1: None, -1: None}; dead = {1: False, -1: False}
        for j in range(n, last + 1):
            for x in (1, -1):                                   # x = the side price went out on
                if st[x] is None and ((B.H[k, j] > hi) if x > 0 else (B.L[k, j] < lo)): st[x] = j
                if st[x] is None or dead[x]: continue
                if j - st[x] > 6: dead[x] = True; continue
                if lo <= B.C[k, j] <= hi and not (side and -x != side):
                    ext = B.H[k, st[x]:j + 1].max() if x > 0 else B.L[k, st[x]:j + 1].min()
                    return s.walk(k, j, -x, ext + x * T, (lo if x > 0 else hi) if tg == "far" else (hi + lo) / 2, late)
        return None

    def pull(s, k, clk, side, ex="hold", last=LAST, late=0):
        if not side: return None
        B = s.B; n = OR if clk == 10 else IB
        for j in range(n, last + 1):
            v = B.VW[k, j]
            if (B.L[k, j] <= v < B.C[k, j]) if side > 0 else (B.H[k, j] >= v > B.C[k, j]):
                st = (B.L[k, j] - T) if side > 0 else (B.H[k, j] + T); e = B.O[k, min(j + 1, NB - 1)]; r = max(abs(e - st), s.floor, .05 * s.adr[k])
                return s.walk(k, j, side, st, e + 2 * side * r if ex == "2R" else None, late)
        return None

    def drive(s, k, d, stopm="far", ex="hold", late=0):
        hi, lo, n = s.rngof(k, 10); st = ((hi + lo) / 2 if stopm == "mid" else lo if d > 0 else hi) - d * T; e = s.B.O[k, n]
        return s.walk(k, n - 1, d, st, e + 2 * d * abs(e - st) if ex == "2R" else None, late)

    # systems (PREREG part 2)
    def s1(s, k, stopm=None, ex="hold", last=LAST, late=0):
        r = s.R.iloc[k]
        if r.ot == "OD": return s.drive(k, r.otd, stopm or "far", ex, late)
        if r.ot == "OTD": return s.brk(k, 10, r.otd, stopm or "mid", ex, last, late)
        if r.ot == "OA" and r["loc"] == "out": return s.brk(k, 1030, 0, stopm or "mid", ex, last, late)
        return s.fade(k, 1030, last, late)

    def s2(s, k, stopm=None, ex="hold", last=LAST, late=0):
        d = int(s.R.ai.iloc[k])
        if not d: return None
        hi, lo, n = s.rngof(k, 1030); st = ((hi + lo) / 2 if stopm == "mid" else lo if d > 0 else hi) - d * T; e = s.B.O[k, n]
        return s.walk(k, n - 1, d, st, e + 2 * d * abs(e - st) if ex == "2R" else None, late)

    def s3(s, k, stopm=None, ex="hold", last=LAST, late=0):
        r = s.R.iloc[k]
        if r.ot == "OD": return s.drive(k, r.otd, stopm or "far", ex, late)
        return s.brk(k, 1030, int(r.ai), stopm or "mid", ex, last, late) if r.ai else None


def pnl(w, f=FILL, pv=PV):
    return (w["pts"] - f[0] * T - (f[1] * T if w["exit"] == "STOP" else T if w["exit"] == "EOD" else 0)) * pv - COMM


def low(w, f=FILL, pv=PV): return min(pnl(w, f, pv), (w["mae"] - f[0] * T - T) * pv - COMM)


def score(W, days, f=FILL, pv=PV, spans=SPANS):
    out = {}
    for n, a, z in spans:
        nd = sum(a <= d <= z for d in days); X = [w for w in W if a <= w["day"] <= z]
        if len(X) < 3 or not nd: continue
        p = np.array([w["usd"] if "usd" in w else pnl(w, f, pv) for w in X]); e = np.concatenate([[0], np.cumsum(p)]); g = -p[p < 0].sum()
        mo = collections.defaultdict(float)
        for d in days:
            if a <= d <= z: mo[d[:7]] += 0
        for w, x in zip(X, p): mo[w["day"][:7]] += x
        out[n] = dict(n=len(X), tpw=round(len(X) / (nd / 5), 2), win=round(100 * float((p > 0).mean()), 1), pf=round(float(p[p > 0].sum() / g), 2) if g else None, net=round(float(p.sum())),
                      mo=round(float(p.sum()) / (nd / 21)), dd=round(float((e - np.maximum.accumulate(e)).min())), avg=round(float(p.mean()), 2),
                      t=round(float(p.mean() / (p.std(ddof=1) / math.sqrt(len(p)))), 2), losing_months=f"{sum(v < 0 for v in mo.values())}/{len(mo)}")
    return out


def line(sc, spans=("2021-25", "26H1", "26H2", "all")):
    return " | ".join(f"{s}: {sc[s]['n']}t {sc[s]['tpw']}/wk w{sc[s]['win']:.0f}% PF {sc[s]['pf']} ${sc[s]['net']:+,} ({sc[s]['mo']:+}/mo) dd {sc[s]['dd']:,} t{sc[s]['t']}" for s in spans if s in sc)


def noise(M):
    out = []
    for w in S.run_na(dict(fam="NA", vm=1.0, start=(10, 0), maxn=99, exit="trail", upd="check"), B=M.B):
        ti, to = FILL; x = (w["pts"] - (ti - 1) * T - ((to - 1) * T if w["exit"] == "STOP" else 0)) * M.pv - COMM
        x8 = (w["pts"] - 7 * T - (3 * T if w["exit"] == "STOP" else 0)) * M.pv - COMM
        out.append(dict(k=w["k"], day=M.B.days[w["k"]], j=w["j"], d=w["dir"], entry=w["entry"], stop=w["stop0"], risk=w["risk"], exit_px=w["exit_px"], exit=w["exit"], exit_j=w["exit_j"], pts=w["pts"],
                        mae=w["mae"], usd=x, usd8=x8, nth=w["nth"], t_in=int(M.B.t[w["k"], w["j"] + 1]), t_out=int(M.B.t[w["k"], w["exit_j"]])))
    return out


def evalsim(W, days, a, z, flat=False, N=2000, H=252, seed=3, pv=PV):
    """Fresh Builder 50K eval at 1 MNQ: +$3,000 before the $2,000 end-of-day trailing floor (stops at +$100). 5-day blocks, one year."""
    D = collections.defaultdict(list)
    for w in W: D[w["day"]].append(((w["usd"] if "usd" in w else pnl(w, pv=pv)), min(w["usd"], (w["mae"] * pv - COMM - 1.5)) if "usd" in w else low(w, pv=pv)))
    ds = [d for d in days if a <= d <= z]; m = np.mean([p for d in ds for p, _ in D[d]]) if flat else 0.; pool = []
    for d in ds:
        c = lo = 0.
        for p, q in D[d]: lo = min(lo, c + q); c += p - m
        pool.append((c, min(lo, c)))
    rnd = random.Random(seed); T_ = []; fail = 0
    for _ in range(N):
        x, fl, t = 0., -2000., 0; done = False
        while t < H and not done:
            i = rnd.randrange(len(pool) - 5)
            for c, lo in pool[i:i + 5]:
                t += 1
                if x + lo <= fl: fail += 1; done = True; break
                x += c; fl = min(100., max(fl, x - 2000.))
                if x >= 3000: T_.append(t); done = True; break
    return dict(pass_=round(100 * len(T_) / N), fail=round(100 * fail / N), days=int(np.median(T_)) if T_ else None)


def held():
    """The 60 practice days. Outside the repo (DISC_SECRET) until all rounds are graded, then practice/key.json."""
    for p in (os.path.join(HERE, "practice", "key.json"), os.path.join(os.environ.get("DISC_SECRET", "/nope"), "key.json")):
        if os.path.exists(p): return {v["day"] for v in json.load(open(p)).values()}
    raise SystemExit("no practice key: set DISC_SECRET")
