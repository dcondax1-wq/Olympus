"""The 48 tests of PREREG.md plus impact and the 20-point pictures. python signals.py <outdir> <stats.json>"""
from common import *
from scipy.stats import rankdata
rng = np.random.default_rng(1225); d = sys.argv[1]; st = {}; tests = []
def out(k, v): st[k] = v; print(k, json.dumps(v, default=float))
g = load(d, "grid", G); t = load(d, "trades", T); h = load(d, "hits", H); K_ = load(d, "bigs", K)
n = len(g); sec = g["t"] // S; bid, ask = g["bid"] / 4., g["ask"] / 4.; ok = (g["bid"] > 0) & (ask > bid); mid = np.where(ok, (bid + ask) / 2, np.nan)
rth = (g["t"] > RTH0) & (g["t"] <= RTH1); blk = (sec - RTH0 // S - 1) // 300; b30 = blk // 6   # 30-minute blocks: for every horizon of 60 s or more
cs = lambda x: np.concatenate([[0], np.cumsum(x, dtype=float)])
def roll(x, w): c = cs(x); i = np.arange(1, n + 1); return c[i] - c[np.maximum(i - w, 0)]
def fwd(a, k): r = np.full(n, np.nan); r[:n - k] = a[k:]; return r
net = (g["buy"] - g["sell"]).astype(float); vol = (g["buy"] + g["sell"]).astype(float); stp = (g["sbuy"] - g["ssell"]).astype(float)
sig = {"1 queue imbalance": (g["bs"] - g["as_"]) / np.maximum(g["bs"] + g["as_"], 1), "2 depth imbalance 10 levels": (g["d10b"] - g["d10a"]) / np.maximum(g["d10b"] + g["d10a"], 1),
       "3 order flow imbalance 10s": roll(g["ofi"], 10), "4 signed trades 1s": net, "5 signed trades 10s": roll(net, 10), "6 signed trades 60s": roll(net, 60),
       "7 large aggressors 10s": roll(g["lbuy"] - g["lsell"], 10), "8 triggered stops 10s": roll(stp, 10), "9 cancels against pulled side 10s": roll(g["cana"] - g["canb"], 10),
       "10 iceberg refills 60s": roll(g["refb"] - g["refa"], 60)}
def boot(x, b, B=4000):
    """two-sided p that the mean is 0: whole 5-minute blocks redrawn"""
    u, i = np.unique(b, return_inverse=True); s = np.bincount(i, x); c = np.bincount(i).astype(float); m = s.sum() / c.sum()
    w = rng.multinomial(len(u), np.ones(len(u)) / len(u), B); z = (w @ s) / np.maximum(w @ c, 1) - m
    return float(m), float((1 + (np.abs(z) >= abs(m)).sum()) / (B + 1)), float(z.std())
def boot2(x, i):
    """5-minute and 30-minute blocks; the larger p and the larger error bar count (30-minute blocks: only 13 in one day, so they can be too kind)"""
    m, p5, s5 = boot(x, blk[i]); _, p30, s30 = boot(x, b30[i]); return m, max(p5, p30), max(s5, s30), dict(p_5min_blocks=round(p5, 4), p_30min_blocks=round(p30, 4))
curves = {}
for nm, s in sig.items():
    s = np.asarray(s, float); a = pd.Series(np.abs(s)).rolling(1800, min_periods=600).quantile(.9).shift(1).values
    # strongest tenth: size of the signal above the 90th percentile of the trailing 30 minutes
    on = rth & (np.abs(s) >= a) & (s != 0) & ok; dr = np.sign(s); row = dict(share=round(float(on.sum() / rth.sum()), 3))
    for k in HZ:
        m0, m1 = fwd(mid, 1), fwd(mid, 1 + k); mv = dr * (m1 - m0); mv0 = dr * (fwd(mid, k) - mid)
        rt = np.where(dr > 0, fwd(bid, 1 + k) - fwd(ask, 1), fwd(bid, 1) - fwd(ask, 1 + k)) - FEE
        v = on & np.isfinite(mv) & (g["t"] + (1 + k) * S <= RTH1); m, p, se, both = boot2(mv[v], np.where(v)[0]) if k in (5, 60, 300) else (float(mv[v].mean()), None, None, {})
        ic = np.corrcoef(rankdata(s[rth & np.isfinite(mv)]), rankdata((m1 - m0)[rth & np.isfinite(mv)]))[0, 1]
        row[k] = dict(gross=round(m, 3), now=round(float(np.nanmean(mv0[v])), 3), se=se and round(se, 3), net_measured=round(float(rt[v].mean()), 3), net_brief=round(m - BRIEF, 3), ic=round(float(ic), 4))
        if p is not None: tests.append(dict(id=f"T{len(tests)+1:02d}", what=f"{nm}, {k}s", n=int(v.sum()), blocks=int(len(np.unique(blk[v]))), effect_pts=round(m, 3), net_measured=row[k]["net_measured"], p=round(p, 4), **both))
    curves[nm] = row; print(nm, row["share"], [(k, row[k]["gross"], row[k]["now"], row[k]["net_measured"], row[k]["ic"]) for k in HZ])
st["curves"] = curves
# impact: how far does net buying move price while it happens
imp = {}
for w in (1, 10, 60, 300):
    i = np.where(rth & ((sec - RTH0 // S) % w == 0) & (g["t"] >= RTH0 + w * S))[0]; x = roll(net, w)[i]; of = roll(g["ofi"], w)[i]; y = mid[i] - mid[i - w]; dep = ((g["d10b"] + g["d10a"]) / 2.)[i - w]
    r = lambda a: round(float(np.corrcoef(a, y)[0, 1] ** 2), 3); ax = np.abs(x); bk = {}
    for lo, hi in ((1, 5), (5, 10), (10, 25), (25, 50), (50, 100), (100, 200), (200, 400), (400, 1e9)):
        m = (ax >= lo) & (ax < hi)
        if m.sum() >= 10: bk[f"{lo}-{hi:.0f}"] = [int(m.sum()), round(float((np.sign(x) * y)[m].mean()), 2), round(float(((np.sign(x) * y)[m] > 0).mean()), 2)]
    imp[w] = dict(n=len(i), pts_per_100=round(float(np.polyfit(x, y, 1)[0] * 100), 2), r2_trades=r(x), r2_sign_sqrt=r(np.sign(x) * np.sqrt(ax)), r2_ofi=r(of), r2_trades_over_depth=r(x / np.maximum(dep, 1)), buckets=bk)
out("impact_while_it_happens", imp)
# single aggressor orders: price path
tr = t[(t["t"] > RTH0) & (t["t"] < RTH1 - 301 * S) & (t["side"] != 0)]; o0 = OPEN // S
def at(ts): return mid[np.clip((ts + S - 1) // S - o0 - 1, 0, n - 1)]
pre = (tr["bid"] + tr["ask"]) / 8.; one = {}
for nm, m in (("1", tr["vol"] == 1), ("2-4", (tr["vol"] > 1) & (tr["vol"] < 5)), ("5-9", (tr["vol"] > 4) & (tr["vol"] < 10)), ("10-24", (tr["vol"] > 9) & (tr["vol"] < 25)), ("25-49", (tr["vol"] > 24) & (tr["vol"] < 50)), ("50+", tr["vol"] >= 50)):
    x = tr[m]; now = x["side"] * ((x["bid1"] + x["ask1"]) / 8. - pre[m]); one[nm] = dict(n=len(x), at_once=round(float(now.mean()), 3), **{f"{k}s": round(float((x["side"] * (at(x["t"] + k * S) - pre[m])).mean()), 3) for k in (1, 5, 60, 300)})
out("impact_one_order", one)
# events -----------------------------------------------------------------
hi, lo = np.where(g["hi2"] > 0, g["hi2"] / 8., np.nan), np.where(g["lo2"] < 1 << 30, g["lo2"] / 8., np.nan)
def marks(size, quiet):
    ev, i = [], np.where(rth)[0][0] + 60
    last = np.where(rth)[0][-1]
    while i <= last:
        z = mid[i] - mid[i - 60]
        if abs(z) >= size:
            sd = 1 if z > 0 else -1; w = mid[i - 60:i + 1] * sd; s0 = i - 60 + (len(w) - 1 - int(np.argmin(w[::-1]))); ev.append((i, s0, sd)); i += quiet
        else: i += 1
    return ev
def flip(x, b, B=4000):
    u, i = np.unique(b, return_inverse=True); s = np.bincount(i, x); m = abs(s.sum()); z = np.abs(rng.choice([-1, 1], (B, len(u))) @ s); return float((1 + (z >= m - 1e-9).sum()) / (B + 1))
def flip2(x, i): a, c = flip(x, blk[i]), flip(x, b30[i]); return dict(p=round(max(a, c), 4), p_5min_blocks=round(a, 4), p_30min_blocks=round(c, 4))
def after(ix, sd, what, hs=(60, 300)):
    ix, sd = np.asarray(ix), np.asarray(sd); c = {}
    for k in HZ:
        v = ix + 1 + k <= np.where(rth)[0][-1]; mv = sd[v] * (mid[ix[v] + 1 + k] - mid[ix[v] + 1]); rt = np.where(sd[v] > 0, bid[ix[v] + 1 + k] - ask[ix[v] + 1], bid[ix[v] + 1] - ask[ix[v] + 1 + k]) - FEE
        c[k] = [round(float(mv.mean()), 2), round(float((mv > 0).mean()), 2), round(float(rt.mean()), 2)]
        if k in hs: tests.append(dict(id=f"T{len(tests)+1:02d}", what=f"{what}, {k}s", n=int(v.sum()), blocks=int(len(np.unique(blk[ix[v]]))), effect_pts=c[k][0], net_measured=c[k][2], **flip2(mv, ix[v])))
    return dict(n=len(ix), mean_hit_net=c)
idx = np.arange(n); add_a = {1: g["adda"], -1: g["addb"]}; can_a = {1: g["cana"], -1: g["canb"]}; d_a = {1: g["d10a"], -1: g["d10b"]}
# 8-point mark
last = np.where(rth)[0][-1]; ev, i = [], np.where(rth)[0][0] + 60
while i <= last:
    z = mid[i] - mid[i - 60]
    if abs(z) >= 8:
        sd = 1 if z > 0 else -1; w = mid[i - 60:i + 1] * sd; s0 = i - 60 + (len(w) - 1 - int(np.argmin(w[::-1]))); start = mid[s0]; tgt = start + sd * 20; res = None
        if (tgt - mid[i]) * sd <= 0: i += 1; continue
        for j in range(i + 1, last + 1):
            up, dn = (hi[j], lo[j]) if sd > 0 else (-lo[j], -hi[j])
            if not np.isfinite(up): continue
            a, b = up >= tgt * sd, dn <= (mid[i] - sd * 8) * sd
            if a or b: res = (None if a and b else int(a)); break
        else: break
        if res is not None: ev.append((i, s0, sd, res, (tgt - mid[i]) * sd))
        i = j + 1
    else: i += 1
e = np.array(ev); y = e[:, 3] == 1; f8 = {}
fe = dict(volume=[], net_share=[], stop_share=[], spread=[], depth_ahead=[], depth_behind=[], seconds=[], cancels_ahead=[])
for i, s0, sd, r, left in ev:
    a = slice(s0 + 1, i + 1); v = vol[a].sum(); fe["volume"].append(v); fe["net_share"].append(sd * net[a].sum() / max(v, 1)); fe["stop_share"].append((g["sbuy"] if sd > 0 else g["ssell"])[a].sum() / max(v, 1))
    fe["spread"].append(ask[i] - bid[i]); fe["depth_ahead"].append(d_a[sd][i]); fe["depth_behind"].append(d_a[-sd][i]); fe["seconds"].append(i - s0); fe["cancels_ahead"].append(can_a[sd][a].sum() / max(add_a[sd][a].sum(), 1))
hr = (e[:, 0].astype(int) - np.where(rth)[0][0]) // 1800
for nm, x in fe.items():
    r = rankdata(x); obs = r[y].mean() - r[~y].mean(); z = np.array([(lambda q_: r[q_].mean() - r[~q_].mean())(rng.permutation(y)) for _ in range(4000)]); p = (1 + (abs(z) >= abs(obs)).sum()) / 4001
    auc = (r[y].sum() - y.sum() * (y.sum() + 1) / 2) / (y.sum() * (~y).sum()); rs = pd.Series(x).groupby(hr).rank(pct=True).values
    f8[nm] = dict(went=round(float(np.median(np.array(x)[y])), 3), failed=round(float(np.median(np.array(x)[~y])), 3), auc=round(float(auc), 3), same_half_hour_rank_gap=round(float(rs[y].mean() - rs[~y].mean()), 3)); tests.append(dict(id=f"T{len(tests)+1:02d}", what=f"8-point mark: {nm}", n=len(y), effect_pts=None, auc=f8[nm]["auc"], p=round(float(p), 4)))
out("mark8", dict(n=len(y), reached_20=round(float(y.mean()), 3), random_walk=round(float((8 / (8 + e[:, 4])).mean()), 3), features=f8))
# 20-point moves
m20 = marks(20, 300); ix = [a for a, _, _ in m20]; s0 = [b for _, b, _ in m20]; sd = [c for _, _, c in m20]
out("after_20", dict(after(ix, sd, "after a 20-point move, with it"), seconds_from_start=q(np.array(ix) - np.array(s0)), by_half_hour=np.bincount((np.array(ix) - np.where(rth)[0][0]) // 1800, minlength=13).tolist()))
pic = {}; W = {"-60..-30s": (-60, -30), "-30..-10s": (-30, -10), "-10..-3s": (-10, -3), "-3..0s": (-3, 0), "0..3s": (0, 3), "3..10s": (3, 10), "10..30s": (10, 30)}
sp = ask - bid; ok20 = [(i, s, z) for i, s, z in m20 if s > np.where(rth)[0][0] + 360]
for nm, (a, b) in W.items():
    c = {k: [] for k in "volume net_with_move stops_with_move depth_ahead depth_behind spread cancel_add_ahead cancel_add_behind".split()}
    for i, s, z in ok20:
        w = slice(s + a + 1, s + b + 1); bs_ = slice(s - 360, s - 60); L_ = b - a; bv = vol[bs_].mean()
        c["volume"].append(vol[w].mean() / bv); c["net_with_move"].append(z * net[w].sum() / max(vol[w].sum(), 1)); c["stops_with_move"].append((g["sbuy"] if z > 0 else g["ssell"])[w].sum() / max(vol[w].sum(), 1))
        c["depth_ahead"].append(d_a[z][w].mean() / d_a[z][bs_].mean()); c["depth_behind"].append(d_a[-z][w].mean() / d_a[-z][bs_].mean()); c["spread"].append(sp[w].mean() / sp[bs_].mean())
        c["cancel_add_ahead"].append(can_a[z][w].sum() / max(add_a[z][w].sum(), 1)); c["cancel_add_behind"].append(can_a[-z][w].sum() / max(add_a[-z][w].sum(), 1))
    pic[nm] = {k: round(float(np.median(v)), 3) for k, v in c.items()}
out("picture_20", dict(n=len(ok20), windows=pic))
# level absorption
R_ = (h["t"] > RTH0) & (h["t"] < RTH1); ab = {}
def race(i, m, z, B=4.0):                                  # does price go B points with z before B points against it
    for j in range(i + 1, last + 1):
        if not np.isfinite(hi[j]): continue
        a, b = (hi[j] - m >= B, m - lo[j] >= B) if z > 0 else (m - lo[j] >= B, hi[j] - m >= B)
        if a or b: return None if a and b else int(a)
for V in (5, 10, 20, 50, 100):
    r, bb = [], []
    for x in h[R_ & (h["V"] == V) & (h["left"] > 0)]:
        i = int((x["t"] + S - 1) // S - o0 - 1); 
        if i >= last: continue
        z = race(i, mid[i], -x["side"])
        if z is not None: r.append(z); bb.append(i)
    if not r: continue
    r = np.array(r); ab[V] = dict(n=len(r), all_hits=int((R_ & (h["V"] == V)).sum()), still_standing=round(float((h["left"][R_ & (h["V"] == V)] > 0).mean()), 3), goes_back=round(float(r.mean()), 3), se=round(float(boot2(r - .5, np.array(bb))[2]), 3))
    if V in (20, 50): tests.append(dict(id=f"T{len(tests)+1:02d}", what=f"level absorption V={V}: share that goes back", n=len(r), effect_pts=None, share=ab[V]["goes_back"], p=round(boot2(r - .5, np.array(bb))[1], 4), **boot2(r - .5, np.array(bb))[3]))
out("absorb_level", ab)
# zone absorption: net 60 s in its top tenth, price not moved with it; 60 s silence between events
n60 = roll(net, 60); cut = pd.Series(np.abs(n60)).rolling(1800, min_periods=600).quantile(.9).shift(1).values; mv60 = mid - np.concatenate([np.full(60, np.nan), mid[:-60]]); z = np.where(rth & (np.abs(n60) >= cut) & (np.sign(n60) * mv60 <= 0))[0]
def quiet(ix, w): 
    o = []; 
    for i in ix:
        if i < last and (not o or i - o[-1] >= w): o.append(i)
    return np.array(o)
z = quiet(z, 60); top = rth & (np.abs(n60) >= cut); st["zone_share"] = round(float((top & (np.sign(n60) * mv60 <= 0)).sum() / top.sum()), 3)
out("absorb_zone_fade", dict(after(z, -np.sign(n60[z]), "zone absorption, against the flow"), share_of_heavy_seconds=st["zone_share"], net=q(np.abs(n60[z]))))
# stop bursts
b = quiet(np.where(rth & (np.maximum(g["sbuy"], g["ssell"]) >= 10))[0], 60); sdir = np.where(g["sbuy"][b] >= g["ssell"][b], 1, -1); out("stop_burst", dict(after(b, sdir, "after a stop burst, with it"), contracts=q(np.maximum(g["sbuy"], g["ssell"])[b])))
# big resting orders
x = K_[(K_["t"] > RTH0) & (K_["t"] < RTH1)]; i = ((x["t"] + S - 1) // S - o0 - 1).astype(int); v = i < last; out("big_resting_near", dict(after(i[v], x["side"][v], "after a 20+ resting order, towards its side (away from it)"), size=q(x["sz"])))
p = np.array([a["p"] for a in tests]); o = np.argsort(p); bh = np.minimum.accumulate((p[o] * len(p) / np.arange(1, len(p) + 1))[::-1])[::-1]
for k, i in enumerate(o): tests[i]["bh"] = round(float(min(bh[k], 1)), 4)
st["tests"] = tests; 
# tests.csv for the captain: the 48, then every other number we looked at (p blank)
import csv
a_ = json.load(open("stats_after.json"))
with open("tests.csv", "w", newline="") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow(["test_id", "family", "p", "n", "effect"])
    for a in tests: w.writerow([f"d-nqbook-{a['id']}", a["what"].split(",")[0].split(":")[0], a["p"], a["n"], f"{a['effect_pts']} pts gross ({a['what']})" if a["effect_pts"] is not None else f"{a.get('auc', a.get('share'))} (0.5 = nothing; {a['what']})"])
    for nm, r in curves.items():
        for k in HZ:
            if k not in (5, 60, 300): w.writerow([f"d-nqbook-X-{nm.split()[0]}-{k}s", "description: " + nm, "", "", f"{r[k]['gross']} pts gross at {k}s"])
    for nm, r in a_["ms_decay"].items():
        for k, v in r.items():
            if k != "share": w.writerow([f"d-nqbook-M-{nm.replace(' ', '-')}-{k}ms", "after the fact: first seconds", "", "", f"{v['move_pts']} pts"])
    for nm, r in a_["twin_mean_se"].items():
        for k, v in r.items(): w.writerow([f"d-nqbook-W-{nm.split()[0]}-{k.replace(' ', '-').replace(',', '')}", "after the fact: other windows", "", "", f"{v[0]} pts, se {v[1]}"])
    w.writerow(["d-nqbook-S1", "after the fact: 15-minute sweeps", "", a_["sweeps_15min"]["n"], f"back inside after 5 min {a_['sweeps_15min']['back_inside_300s']}"])
print(len(tests), "tests"); [print(a) for a in tests]
json.dump(st, open(sys.argv[2], "w"), indent=1, default=lambda v: v.item() if hasattr(v, "item") else str(v))
