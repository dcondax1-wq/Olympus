"""Checks: (1) S2 and S3 re-counted from the raw file with separate plain code; (2) no signal changes when every bar after the entry bar is scrambled."""
from lane import *
M = Mkt(); K = [int(k) for k, a, l in zip(M.R.k, M.R.adr, M.R["loc"]) if a == a and l == l]; ok = set(K)
d = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv")); t = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York"); d["day"] = t.dt.strftime("%Y-%m-%d"); d["m"] = t.dt.hour * 60 + t.dt.minute
e = []; v = None
for c in d.close.tolist(): v = c if v is None else v + (c - v) * 2 / 21; e.append(v)
d["e"] = e; g = d[(d.m >= 570) & (d.m < 960)]; hist = []; tot = collections.Counter(); n = collections.Counter()
for day, x in g.groupby("day"):
    if len(x) != 78: continue
    r = x.high.max() - x.low.min(); adr = sum(hist[-20:]) / 20 if len(hist) >= 20 else None; hist.append(r)
    if adr is None: continue
    o, h, l, c = (x[q].tolist() for q in ("open", "high", "low", "close")); vol = x.volume.tolist(); vw = sum((h[i] + l[i] + c[i]) / 3 * vol[i] for i in range(12)) / sum(vol[:12]); em = x.e.tolist()[11]
    side = 1 if c[11] > o[0] and c[11] > vw and c[11] > em else -1 if c[11] < o[0] and c[11] < vw and c[11] < em else 0; H, L_ = max(h[:12]), min(l[:12]); H6, L6 = max(h[:6]), min(l[:6]); R6 = H6 - L6
    od = 1 if o[0] - L6 <= .1 * R6 and c[5] >= L6 + .75 * R6 else -1 if H6 - o[0] <= .1 * R6 and c[5] <= H6 - .75 * R6 else 0
    def trade(i, s, st):
        en = o[i]
        if (en - st) * s < max(10, .05 * adr): st = en - s * max(10, .05 * adr)
        for j in range(i, 77):
            if (s > 0 and l[j] <= st) or (s < 0 and h[j] >= st): return ((min(o[j], st) if s > 0 else max(o[j], st)) - en) * s * 2 - 3 - 1.9
        return ((o[77] - en) * s - 1.25) * 2 - 1.9
    if side: tot["s2"] += trade(12, side, L_ - .25 if side > 0 else H + .25); n["s2"] += 1
    if od: tot["s3"] += trade(6, od, L6 - .25 if od > 0 else H6 + .25); n["s3"] += 1
    elif side:
        for j in range(12, 54):
            if (side > 0 and c[j] > H) or (side < 0 and c[j] < L_): tot["s3"] += trade(j + 1, side, (H + L_) / 2 - side * .25); n["s3"] += 1; break
for s in ("s1", "s2", "s3"):
    W = {k: getattr(M, s)(k) for k in K}
    if s != "s1":
        a = sum(pnl(w) for w in W.values() if w); m = sum(1 for w in W.values() if w); print(s, "lane", m, round(a), "| separate count", n[s], round(tot[s])); assert m == n[s] and abs(a - tot[s]) < 1
    rng = np.random.default_rng(0); bad = 0; B = M.B
    for k in K:
        w = W[k]; cut = (w["j"] + 2) if w else None
        if not w: continue
        sv = {q: getattr(B, q)[k].copy() for q in "OHLC"}
        for q in "HLC": getattr(B, q)[k, cut - 1:] = sv[q][cut - 1:] + rng.normal(0, 80)
        B.O[k, cut:] = sv["O"][cut:] + rng.normal(0, 80); z = getattr(M, s)(k); bad += not z or (z["j"], z["d"], round(z["entry"], 2), round(z["stop"], 2)) != (w["j"], w["d"], round(w["entry"], 2), round(w["stop"], 2))
        for q in "OHLC": getattr(B, q)[k] = sv[q]
    print(s, "signals changed by scrambling the future:", bad); assert bad == 0
print("ok")
