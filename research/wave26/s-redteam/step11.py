"""step 11 (extra, after the plan): the flow base's main descriptive claims with my own code. Swept level against a random price; room by the clock.
My control: the level's distance from the price when it went live, taken from another random day (in ADR), nothing excluded."""
import json
from step1_rules import *
rng = np.random.default_rng(11)
tr = np.maximum(m.H[1:], m.C[:-1]) - np.minimum(m.L[1:], m.C[:-1]); atr = np.r_[np.nan, tr]; c = np.cumsum(np.nan_to_num(atr)); at = np.full(len(atr), np.nan); at[14:] = (c[14:] - c[:-14]) / 14
dh = np.array([m.H[a:z].max() for a, z in zip(m.a, m.z)]); dl = np.array([m.L[a:z].min() for a, z in zip(m.a, m.z)]); full = (m.z - m.a) > 200
adr = np.full(len(m.a), np.nan)
for k in range(14, len(m.a)): adr[k] = (dh - dl)[k - 14:k].mean()
def lev(k):
    o = []
    if full[k - 1]: o += [("PD", 1, dh[k - 1], m.a[k]), ("PD", -1, dl[k - 1], m.a[k])]
    f = m.first[k]
    if f >= 0 and np.isfinite(m.onh[k]): o += [("ON", 1, m.onh[k], f), ("ON", -1, m.onl[k], f)]
    l, x = m.idx(k, 120, 300), m.idx(k, 300, 305)
    if len(l) and len(x): o += [("LO", 1, m.H[l].max(), x[0]), ("LO", -1, m.L[l].min(), x[0])]
    return o
def sweep(k, s, p, live):
    z = m.z[k]; e = m.idx(k, 0, 960); e = e[e >= live] if live != m.a[k] else np.arange(m.a[k], z)
    ex = (m.H[e] - p if s == 1 else p - m.L[e]) >= TICK; near = (p - m.O[e]) * s >= 0
    for q in np.flatnonzero(ex & near):
        i = e[q]
        if i + 12 >= z or not np.isfinite(at[i - 1]): return None
        if (m.H[max(m.a[k], i - 12):i].max(initial=-1e9) - p if s == 1 else p - m.L[max(m.a[k], i - 12):i].min(initial=1e9)) >= TICK: continue
        break
    else: return None
    back = np.flatnonzero((m.C[i:i + 7] - p) * s < 0)
    if not len(back): return dict(rec=0)
    r = i + back[0]; e2 = r + 1
    if e2 + 12 >= z: return dict(rec=1)
    ext = m.H[i:r + 1].max() if s == 1 else m.L[i:r + 1].min(); w = slice(e2, e2 + 12); A = at[i - 1]
    far = (m.H[w].max() - ext) if s == 1 else (ext - m.L[w].min())
    return dict(rec=1, hit1=far >= TICK, hit2=far >= TICK + A, atr=A * 2, fade=(m.O[e2] - m.C[e2 + 11]) * s * 2 - 2.9)
Lv = [(k, *x, (x[2] - m.O[x[3]]) / adr[k]) for k in range(15, len(m.a)) if np.isfinite(adr[k]) for x in lev(k)]
by = {}
for x in Lv: by.setdefault((x[1], x[2], m.days[x[0]] >= dn("2026-01-01")), []).append(x[5])
ev = []
for k, t, s, p, lv, d0 in Lv:
    y = "2026" if m.days[k] >= dn("2026-01-01") else "2021-25"; r = sweep(k, s, p, lv)
    if r: ev.append(dict(r, y=y, real=1, k=k))
    for _ in range(3):
        q = round((m.O[lv] + rng.choice(by[(t, s, y == "2026")]) * adr[k]) * 4) / 4
        r = sweep(k, s, q, lv) if (q - m.O[lv]) * s > 0 else None
        if r: ev.append(dict(r, y=y, real=0, k=k))
out = {}
for y in ("2021-25", "2026"):
    for rl in (1, 0):
        E = [e for e in ev if e["y"] == y and e["real"] == rl]; G = [e for e in E if "hit1" in e]; g = np.array([e["fade"] for e in G])
        o = {"sweeps": len(E), "back_in_30min_%": round(100 * np.mean([e["rec"] for e in E]), 1), "stop_1_tick_hit_%": round(100 * np.mean([e["hit1"] for e in G]), 1), "stop_1_ATR_more_hit_%": round(100 * np.mean([e["hit2"] for e in G]), 1),
             "extra_risk_$": round(float(np.mean([e["atr"] for e in G]))), "fade_60min_$_after_cost": round(float(g.mean()), 2), "se": round(float(g.std() / len(g) ** .5), 2)}
        out[f"{y} {'real level' if rl else 'random price'}"] = o; print(y, rl, o)
# room by the clock: range of the next 60 minutes by start time, and a 20-point stop at 10:00
for y, a, z in (("2021-25", "2021-10-18", "2025-12-31"), ("2026", "2026-01-01", "2026-12-17")):
    K = [k for k in m.rt if dn(a) <= m.days[k] <= dn(z)]; md = {}
    for h in (600, 690, 780, 840):
        md[h] = float(np.mean([m.H[w].max() - m.L[w].min() for w in (m.idx(k, h, h + 60) for k in K) if len(w) == 12]))
    ht = [m.O[w[0]] - m.L[w].min() >= 20 for w in (m.idx(k, 600, 660) for k in K) if len(w) == 12] + [m.H[w].max() - m.O[w[0]] >= 20 for w in (m.idx(k, 600, 660) for k in K) if len(w) == 12]
    out["clock " + y] = {"hour range from 10:00 / 11:30 / 13:00 / 14:00, pts": [round(v, 1) for v in md.values()], "20pt stop hit within the hour from 10:00 %": round(100 * float(np.mean(ht)), 1)}; print(y, out["clock " + y])
json.dump(out, open("step11.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
