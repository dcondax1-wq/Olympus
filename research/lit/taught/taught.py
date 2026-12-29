"""LIT as taught (PREREG.md). python -X utf8 taught.py FILE.parquet check|read   Prints totals only; keeps nothing of the file."""
import json, os, sys
import numpy as np, pandas as pd
from numba import njit
HERE = os.path.dirname(os.path.abspath(__file__)); TK = .25; NY = "America/New_York"
VERS = {"V1 as taught": (0, 0, 0, 0), "V2 enter at the break": (1, 0, 0, 0), "V3 + trap check": (0, 1, 0, 0), "V4 any time of day": (0, 0, 1, 0), "V5 + 4-hour direction": (0, 0, 0, 1), "V6 any time + trap + direction": (0, 1, 1, 1)}
SPANS = (("A 2016-21", "2016-06-01", "2021-10-15"), ("B 2021-25", "2021-10-18", "2025-12-31"), ("C 2026", "2026-01-01", "2026-10-20"))


def group(d, key):
    k = np.r_[True, key[1:] != key[:-1]]; a = np.flatnonzero(k); z = np.r_[a[1:], len(key)]; f = lambda c, u: u.reduceat(d[c], a); return a, z, d["o"][a], f("h", np.maximum), f("l", np.minimum), d["c"][z - 1]


def market(p, cut=None):
    q = pd.read_parquet(p, columns=["ts", "open", "high", "low", "close"]); t = pd.to_datetime(q.ts, utc=True).astype("datetime64[s, UTC]").astype("int64").to_numpy(); o = np.argsort(t, kind="stable"); t = t[o]; keep = np.r_[True, t[1:] != t[:-1]]
    if cut: keep &= t < cut
    d = dict(o=q.open.to_numpy(float)[o][keep], h=q.high.to_numpy(float)[o][keep], l=q.low.to_numpy(float)[o][keep], c=q.close.to_numpy(float)[o][keep]); t = t[keep]; et = pd.DatetimeIndex(pd.to_datetime(t, unit="s", utc=True)).tz_convert(NY); mod = (et.hour * 60 + et.minute).to_numpy(); loc = et.tz_localize(None); day = ((loc + pd.Timedelta(hours=6)).normalize()).to_numpy("datetime64[D]"); n = len(t)
    pools = []                                                                       # (known from this 1m index, price, side)
    a, z, _, H, L, _ = group(d, t // 1800); m = len(a)
    for i in range(2, m - 2):
        if H[i] > max(H[i - 1], H[i - 2]) and H[i] >= max(H[i + 1], H[i + 2]): pools.append((z[i + 2], H[i], 1))
        if L[i] < min(L[i - 1], L[i - 2]) and L[i] <= min(L[i + 1], L[i + 2]): pools.append((z[i + 2], L[i], -1))
    dn = day.astype("int64"); a, z, _, H, L, _ = group(d, dn); sess = np.repeat(np.arange(len(a)), z - a)
    for i in range(len(a)):
        if z[i] < n: pools += [(z[i], H[i], 1), (z[i], L[i], -1)]
        s = slice(a[i], z[i]); w = (mod[s] >= 1080) | (mod[s] < 120); after = np.flatnonzero(~w)
        if w.sum() > 240 and len(after): pools += [(a[i] + after[0], d["h"][s][w].max(), 1), (a[i] + after[0], d["l"][s][w].min(), -1)]
    pools = [p_ for p_ in pools if p_[0] < n]; pools.sort(key=lambda x: x[0]); P = np.array(pools)
    a, z, O3, H3, L3, C3 = group(d, t // 180); of3 = np.repeat(np.arange(len(a)), z - a)
    a4, z4, _, H4, L4, C4 = group(d, dn * 10 + ((mod - 1080) % 1440) // 240); b4 = np.zeros(len(a4), int); hi = lo = np.nan; cur = 0
    for i in range(1, len(a4)):
        if C4[i] > hi: cur = 1
        elif C4[i] < lo: cur = -1
        b4[i] = cur
        if i >= 2:
            if H4[i - 1] > H4[i - 2] and H4[i - 1] >= H4[i]: hi = H4[i - 1]
            if L4[i - 1] < L4[i - 2] and L4[i - 1] <= L4[i]: lo = L4[i - 1]
    bias = np.zeros(n, int)
    for i in range(len(a4) - 1): bias[z4[i]:z4[i + 1]] = b4[i]
    roll = np.zeros(n, bool)
    for y in range(2016, 2027):
        for mo in (3, 6, 9, 12): f = pd.Timestamp(y, mo, 1); f += pd.Timedelta(days=(4 - f.dayofweek) % 7 + 14); r = int((f - pd.Timedelta(days=4) + pd.Timedelta(hours=18)).tz_localize(NY).timestamp()); i = np.searchsorted(t, r); roll[i:i + 1] = True
    cash = (mod >= 570) & (mod < 960); g = pd.DataFrame(dict(d=dn[cash], h=d["h"][cash], l=d["l"][cash])).groupby("d").agg(h=("h", "max"), l=("l", "min"), n=("h", "size")); g = g[g.n >= 380]; sc = ((g.h - g.l).rolling(20).mean().shift(1) / 266).dropna(); scale = pd.Series(dn).map(sc).to_numpy()
    return dict(t=t, mod=mod, day=day, sess=sess, P=P, of3=of3, z3=z, O3=O3, H3=H3, L3=L3, C3=C3, bias=bias, roll=roll, scale=scale, days=sc.index.to_numpy().astype("datetime64[D]"), **d)


@njit(cache=False)
def run(h, l, o, c, mod, sess, roll, scale, bias, PI, PP, PS, of3, z3, O3, H3, L3, C3, enter, trap, anytime, direction):
    n = len(h); ap = np.zeros(3000); asd = np.zeros(3000); ab = np.zeros(3000, np.int64); k = 0; q = 0; out = []
    on = np.zeros(2, np.int64); ext = np.zeros(2); e3 = np.zeros(2, np.int64); t0 = np.zeros(2, np.int64); ref = np.zeros(2)       # one setup a side: 0 = highs swept (sell), 1 = lows swept (buy)
    st = 0; side = 0; lim = 0.; stop = 0.; tgt = 0.; i0 = 0; ent = 0.; s0 = 0                                                       # st 0 flat, 1 order waiting, 2 in a trade
    for i in range(1, n):
        if roll[i]: k = 0; on[:] = 0; st = 0
        while q < len(PI) and PI[q] <= i:
            if k < 3000: ap[k] = PP[q]; asd[k] = PS[q]; ab[k] = sess[i]; k += 1
            q += 1
        # ---- orders and trades first
        if st == 1:
            if sess[i] != s0 or (mod[i] >= 900 and mod[i] < 1080): st = 0
            elif (side == -1 and h[i] >= lim + .25) or (side == 1 and l[i] <= lim - .25):
                ent = max(lim, o[i]) if side == -1 else min(lim, o[i]); st = 2; i0 = i
                if (side == -1 and h[i] >= stop) or (side == 1 and l[i] <= stop): out.append((i0, i, side, ent, stop, stop, tgt, 1)); st = 0
            elif (side == -1 and l[i] <= tgt) or (side == 1 and h[i] >= tgt): st = 0
        elif st == 2:
            if sess[i] != s0: out.append((i0, i - 1, side, ent, c[i - 1], stop, tgt, 3)); st = 0
            elif (side == -1 and h[i] >= stop) or (side == 1 and l[i] <= stop): out.append((i0, i, side, ent, max(stop, o[i]) if side == -1 else min(stop, o[i]), stop, tgt, 1)); st = 0
            elif (side == -1 and l[i] <= tgt - .25) or (side == 1 and h[i] >= tgt + .25): out.append((i0, i, side, ent, tgt, stop, tgt, 2)); st = 0
            elif mod[i] >= 954 and mod[i] < 1080: out.append((i0, i, side, ent, c[i], stop, tgt, 3)); st = 0
        # ---- pools taken by this minute
        win = (mod[i] >= 120 and mod[i] < 900) if anytime else ((mod[i] >= 180 and mod[i] < 240) or (mod[i] >= 570 and mod[i] < 630)); j = of3[i]
        hit0 = False; hit1 = False; w = 0
        for x in range(k):
            dead = sess[i] - ab[x] > 5
            if asd[x] > 0 and h[i] > ap[x]: hit0 = True; dead = True
            elif asd[x] < 0 and l[i] < ap[x]: hit1 = True; dead = True
            if not dead: ap[w] = ap[x]; asd[w] = asd[x]; ab[w] = ab[x]; w += 1
        k = w
        for s in range(2):
            hit = hit0 if s == 0 else hit1; px = h[i] if s == 0 else l[i]; new = False
            if hit and win:
                if on[s] == 0: ext[s] = px; new = True
                on[s] = 1; t0[s] = i
            if on[s] and (new or (s == 0 and px > ext[s]) or (s == 1 and px < ext[s])):
                ext[s] = px; e3[s] = j; f = j - 2; ref[s] = np.nan                                                                # last 3-minute swing that stood before the extreme
                while f > max(1, j - 200):
                    if s == 0 and L3[f] < L3[f - 1] and L3[f] <= L3[f + 1]: ref[s] = L3[f]; break
                    if s == 1 and H3[f] > H3[f - 1] and H3[f] >= H3[f + 1]: ref[s] = H3[f]; break
                    f -= 1
            if on[s] and (i - t0[s] > 60 or sess[i] != sess[t0[s]]): on[s] = 0
        # ---- a 3-minute candle has just closed with this minute
        if i + 1 < n and z3[j] == i + 1:
            for s in range(2):
                if on[s] == 0 or np.isnan(ref[s]): continue
                if not ((s == 0 and C3[j] < ref[s]) or (s == 1 and C3[j] > ref[s])): continue
                on[s] = 0; sd = -1 if s == 0 else 1
                if st != 0 or np.isnan(scale[i]) or sess[i + 1] != sess[i]: continue
                if direction and bias[i] != sd: continue
                g = -1
                for y in range(max(e3[s] + 1, 2), j + 1):
                    if (s == 0 and L3[y - 2] > H3[y]) or (s == 1 and H3[y - 2] < L3[y]): g = y - 2; break
                if g < 0: continue
                b = e3[s]
                for y in range(g, max(e3[s] - 4, 0), -1):
                    if (s == 0 and C3[y] > O3[y]) or (s == 1 and C3[y] < O3[y]): b = y; break
                stp = ext[s] - sd * .25; lm = (L3[b] if s == 0 else H3[b]) if not enter else o[i + 1]; R = (lm - stp) * sd
                if R <= 0: continue
                best = np.nan
                for x in range(k):
                    dist = (ap[x] - lm) * sd
                    if asd[x] == sd and dist >= 2 * R and (np.isnan(best) or dist < (best - lm) * sd): best = ap[x]
                if np.isnan(best): continue
                if trap:
                    bad = False
                    for x in range(k):
                        beyond = (stp - ap[x]) * sd
                        if asd[x] == -sd and beyond >= 0 and beyond <= R: bad = True
                    if bad: continue
                side = sd; stop = stp; tgt = best; s0 = sess[i]; lim = lm
                if enter: st = 2; ent = lm; i0 = i + 1
                else: st = 1
    return out


def trades(M, v):
    r = run(M["h"], M["l"], M["o"], M["c"], M["mod"], M["sess"], M["roll"], M["scale"], M["bias"], M["P"][:, 0].astype(np.int64), M["P"][:, 1], M["P"][:, 2], M["of3"], M["z3"], M["O3"], M["H3"], M["L3"], M["C3"], *v); x = pd.DataFrame(r, columns=["i", "j", "side", "ent", "exit", "stop", "tgt", "why"])
    if not len(x): return x
    s = M["scale"][x.i]; x["day"] = M["day"][x.i]; x["risk"] = (x.ent - x.stop).abs() / s; x["g"] = (x.exit - x.ent) * x.side / s; tick = (4 if v[0] else 0) + x.why.map({1: 2, 2: 0, 3: 1}); x["micro"] = np.clip(np.floor(250 / (x.risk * 2)), 1, 40); x["one"] = (x.g - tick * TK) * 2 - 1.90; x["usd"] = x.one * x.micro; x["R"] = x.g / x.risk; return x


@njit(cache=False)
def twin(h, l, o, c, mod, sess, first, i0, side, dr, dt, scale, draws, seed):
    np.random.seed(seed); n = len(h); m = len(i0); S = np.zeros(draws)
    for a in range(m):
        base = scale[i0[a]]; res = np.full((20, 2), np.nan)
        for u in range(20):
            s = sess[i0[a]] + u + 1
            if s + 1 >= len(first): continue
            i = -1
            for y in range(first[s], first[s + 1]):
                if mod[y] == mod[i0[a]]: i = y; break
            if i < 0 or np.isnan(scale[i]): continue
            for z in range(2):
                sd = 1 if z else -1; f = scale[i] / base; e = o[i]; sp = e - sd * dr[a] * f; tp = e + sd * dt[a] * f; r = 0.; y = i
                while True:
                    if (sd == 1 and l[y] <= sp) or (sd == -1 and h[y] >= sp): r = -1.; break
                    if (sd == 1 and h[y] >= tp) or (sd == -1 and l[y] <= tp): r = dt[a] / dr[a]; break
                    if y + 1 >= first[s + 1] or (mod[y] >= 954 and mod[y] < 1080): r = (c[y] - e) * sd / (dr[a] * f); break
                    y += 1
                res[u, z] = r
        good = [(u, z) for u in range(20) for z in range(2) if not np.isnan(res[u, z])]
        for q in range(draws):
            if len(good): u, z = good[np.random.randint(len(good))]; S[q] += res[u, z]
    return S / m


def judge(M, x):
    days = M["days"]; days = days[(days >= np.datetime64(SPANS[0][1])) & (days <= np.datetime64(SPANS[-1][2]))]; y = x[x.day.isin(days)]; d = y.groupby("day").usd.sum().reindex(days, fill_value=0.0).to_numpy(); J = {}; mon = lambda q: q.mean() * 21
    for n, a, z in SPANS: w = (days >= np.datetime64(a)) & (days <= np.datetime64(z)); t = y[(y.day >= a) & (y.day <= z)]; J[n] = dict(trades=len(t), week=round(len(t) / w.sum() * 5, 2), win=round(float((t.usd > 0).mean() * 100)) if len(t) else None, pf=round(float(t.usd[t.usd > 0].sum() / max(1e-9, -t.usd[t.usd < 0].sum())), 2), month=round(mon(d[w])), net=round(float(d[w].sum())))
    k = len(d) // 5; B = d[:k * 5].reshape(k, 5).mean(1); g = np.random.default_rng(1229); C = B - B.mean(); s = B.mean() / (B.std() / k ** .5); q = C[g.integers(0, k, (10000, k))]; J["luck"] = round(float((1 + (q.mean(1) / (q.std(1) / k ** .5) >= s).sum()) / 10001), 4)
    first = np.r_[np.flatnonzero(np.r_[True, np.diff(M["sess"]) > 0]), len(M["h"])]; T = twin(M["h"], M["l"], M["o"], M["c"], M["mod"], M["sess"], first, y.i.to_numpy(np.int64), y.side.to_numpy(np.int64), (y.ent - y.stop).abs().to_numpy(), (y.tgt - y.ent).abs().to_numpy(), M["scale"], 2000, 7); J["R_before_costs"] = round(float(y.R.mean()), 3); J["twins_R"] = round(float(T.mean()), 3); J["luck_twins"] = round(float((1 + (T >= y.R.mean()).sum()) / 2001), 4)
    e = np.r_[0, np.cumsum(d)]; J["drop"] = round(float((np.maximum.accumulate(e) - e).max())); J["all_month"] = round(mon(d)); J["median_stop_today"] = round(float(y.risk.median()), 1); up = [J[n]["net"] > 0 for n, *_ in SPANS]; J["verdict"] = "PASS" if all(up) and J["luck"] < .05 / 6 and J["luck_twins"] < .05 else "FAIL" if d.sum() <= 0 or sum(up) <= 1 else "NOT PROVEN"; return J


if __name__ == "__main__":
    f, what = sys.argv[1:3]
    if what == "check":                                                             # no result is printed: only whether cutting the file changes the past
        A = market(f)
        for cut in ("2018-05-15 10:07", "2023-02-01 04:11", "2026-06-10 11:33"):
            c = int(pd.Timestamp(cut, tz=NY).timestamp()); B = market(f, c)
            for v in VERS: a, b = trades(A, VERS[v]), trades(B, VERS[v]); lim = np.datetime64(cut[:10]); a, b = a[a.day < lim].reset_index(drop=True), b[b.day < lim].reset_index(drop=True); print(cut, v, "same" if a.equals(b) else "DIFFERENT", len(a) == len(b) and len(a) > 0)
    else:
        M = market(f); J = {}
        for v in VERS: J[v] = judge(M, trades(M, VERS[v])); print(v, json.dumps(J[v]), flush=True)
        json.dump(J, open(os.path.join(HERE, "results.json"), "w"), indent=1)
