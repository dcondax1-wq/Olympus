"""How the book works: description only. python describe.py <outdir> <stats.json>"""
from common import *
d = sys.argv[1]; st = {}
def out(k, v): st[k] = v; print(k, json.dumps(v, default=float))
g = load(d, "grid", G); t = load(d, "trades", T); l = load(d, "orders", L); f = load(d, "fills", F); e = load(d, "episodes", E)
R = lambda x: (x > RTH0) & (x <= RTH1)
gr = g[R(g["t"])]
win = {"open 9:30-10:00": (0, 30), "10:00-11:30": (30, 120), "11:30-14:00": (120, 270), "14:00-15:30": (270, 360), "15:30-16:00": (360, 390)}
ses = {"overnight 18:00-3:00": (OPEN, OPEN + 9 * 3600 * S), "London 3:00-8:30": (OPEN + 9 * 3600 * S, OPEN + int(14.5 * 3600) * S), "8:30-9:30": (OPEN + int(14.5 * 3600) * S, RTH0)}
ses.update({k: (RTH0 + a * 60 * S, RTH0 + b * 60 * S) for k, (a, b) in win.items()})
tab = {}
for k, (a, b) in ses.items():
    x = g[(g["t"] > a) & (g["t"] <= b)]; y = t[(t["t"] > a) & (t["t"] <= b)]; mn = (b - a) / 60 / S; ok = x["bid"] > 0
    mid = (x["hi2"][ok].max() - x["lo2"][ok].min()) / 8
    tab[k] = dict(spread_pts=round(float(np.average(x["sprint"][ok]) / 4), 3), best_size=round(float((x["bs"][ok] + x["as_"][ok]).mean() / 2), 2), best_orders=round(float((x["bn"][ok] + x["an"][ok]).mean() / 2), 2),
      depth_2_5pt=round(float((x["d10b"][ok] + x["d10a"][ok]).mean() / 2), 1), depth_10pt=round(float((x["d40b"][ok] + x["d40a"][ok]).mean() / 2), 1), contracts_min=round(float(y["vol"].sum() / mn)), stop_share=round(float(y["vol"][y["stop"] == 1].sum() / y["vol"].sum()), 3),
      adds_min=round(float(x["nadd"].sum() / mn)), cancels_min=round(float(x["ncan"].sum() / mn)), moves_min=round(float(x["nmod"].sum() / mn)), range_pts=mid,
      sweep_pts={n: round(float(np.mean((x["cb"][ok][:, i] + x["cs"][ok][:, i]) / 2) / 4), 3) for i, n in enumerate([1, 5, 10, 20, 50, 100])})
out("sessions", tab)
sp = (gr["ask"] - gr["bid"]); out("spread_ticks_rth", {int(k): round(float((sp == k).mean()), 4) for k in range(1, 9)})
mb = pd.DataFrame(dict(m=(gr["t"] - RTH0 - 1) // (60 * S), d=(gr["d10b"] + gr["d10a"]) / 2., sp=gr["sprint"] / 4, v=gr["buy"] + gr["sell"])).groupby("m").agg(d=("d", "mean"), sp=("sp", "mean"), v=("v", "sum"))
out("minute_spread_depth", dict(depth_min=[int(mb.d.idxmin()), round(mb.d.min(), 1)], depth_max=[int(mb.d.idxmax()), round(mb.d.max(), 1)], spread_max=[int(mb.sp.idxmax()), round(mb.sp.max(), 3)], spread_min=[int(mb.sp.idxmin()), round(mb.sp.min(), 3)], corr_logv_depth=round(float(np.corrcoef(np.log(mb.v), mb.d)[0, 1]), 3), corr_logv_spread=round(float(np.corrcoef(np.log(mb.v), mb.sp)[0, 1]), 3)))
# aggressor orders
tr = t[R(t["t"]) & (t["side"] != 0)]
for nm, x in (("rth", tr), ("rth_stops", tr[tr["stop"] == 1])):
    v = x["vol"]; out("aggr_size_" + nm, dict(n=len(v), mean=round(v.mean(), 2), **q(v), share_1lot_orders=round((v == 1).mean(), 3), share_vol_1lot=round(v[v == 1].sum() / v.sum(), 3), share_vol_10plus=round(v[v >= 10].sum() / v.sum(), 3), n_10plus=int((v >= 10).sum()), n_50plus=int((v >= 50).sum()), biggest=int(v.max()), levels_gt1=round((x["p0"] != x["p1"]).mean(), 4)))
# order life
x = l[(l["snap"] == 0) & R(l["t0"])]; life = (x["t1"] - x["t0"]) / 1e9
out("orders_rth", dict(n=len(x), ended_filled=round((x["end"] == 2).mean(), 4), any_fill=round((x["filled"] > 0).mean(), 4), size=q(x["size"]), one_lot=round((x["size"] == 1).mean(), 3), never_moved=round((x["nmove"] == 0).mean(), 3), life_s=q(life, (5, 10, 25, 50, 75, 90, 99)), under_1ms=round((life < .001).mean(), 3), under_10ms=round((life < .01).mean(), 3), under_100ms=round((life < .1).mean(), 3), under_1s=round((life < 1).mean(), 3), over_60s=round((life > 60).mean(), 3)))
rows = {}
for nm, m in (("improves the best price", x["dist0"] < 0), ("at the best price", x["dist0"] == 0), ("1-4 ticks away", (x["dist0"] > 0) & (x["dist0"] <= 4)), ("5-20 ticks", (x["dist0"] > 4) & (x["dist0"] <= 20)), ("21-100 ticks", (x["dist0"] > 20) & (x["dist0"] <= 100)), ("100+ ticks", x["dist0"] > 100)):
    rows[nm] = dict(share=round(m.mean(), 3), median_life_ms=round(float(np.median(life[m])) * 1000, 1), filled=round((x["filled"][m] > 0).mean(), 4))
out("life_by_distance", rows)
out("life_by_size", {k: dict(n=int(m.sum()), median_life_ms=round(float(np.median(life[m])) * 1000, 1), filled=round((x["filled"][m] > 0).mean(), 4), fully=round((x["end"][m] == 2).mean(), 4)) for k, m in (("1", x["size"] == 1), ("2-4", (x["size"] > 1) & (x["size"] < 5)), ("5-9", (x["size"] > 4) & (x["size"] < 10)), ("10-19", (x["size"] > 9) & (x["size"] < 20)), ("20-49", (x["size"] > 19) & (x["size"] < 50)), ("50+", x["size"] > 49))})
near = (x["dist0"] <= 40) & (x["size"] >= 20); out("big_near_10pt", dict(n=int(near.sum()), median_life_s=round(float(np.median(life[near])), 2), filled=round((x["filled"][near] > 0).mean(), 3)))
# icebergs
ib = l["refills"] > 0; r = ib & (l["snap"] == 0) & R(l["t0"]); fr = f[R(f["t"])]
rat = l["filled"][r] / l["size"][r]
out("icebergs", dict(session=int(ib.sum()), rth=int(r.sum()), rth_filled=int(l["filled"][r].sum()), share_of_rth_volume=round(l["filled"][r].sum() / fr["sz"].sum(), 4), shown=q(l["size"][r]), total_filled=q(l["filled"][r]), times_shown=q(rat), refills=q(l["refills"][r]), biggest=int(l["filled"][r].max()), life_s=q((l["t1"] - l["t0"])[r] / 1e9), ended_filled=round((l["end"][r] == 2).mean(), 3)))
# who ends a price level
er = e[R(e["t0"]) & (e["t1"] > 0)]; th = er[er["end"] == 1]; dur = (er["t1"] - er["t0"]) / 1e9
out("levels", dict(n=len(er), life_ms=q(dur * 1000), ended_through=round((er["end"] == 1).mean(), 3), through_no_trade=round((th["vol"] == 0).mean(), 3), through_share_eaten=round(th["vol"].sum() / (th["vol"].sum() + th["can"].sum()), 3), all_share_eaten=round(er["vol"].sum() / (er["vol"].sum() + er["can"].sum()), 3), vol_at_level=q(er["vol"][er["vol"] > 0])))
for v0 in (20, 50):
    hv = er[er["vol"] >= v0]; src = (hv["d0"].clip(0) + hv["add"] + hv["ref"]).sum()
    out(f"heavy_levels_{v0}", dict(n=len(hv), life_ms=q((hv["t1"] - hv["t0"]) / 1e6), shown_at_start=q(hv["d0"]), traded=q(hv["vol"]), new_orders=q(hv["add"]), iceberg_refill=q(hv["ref"]), supply_share_shown=round(hv["d0"].sum() / src, 3), supply_share_new_orders=round(hv["add"].sum() / src, 3), supply_share_iceberg=round(hv["ref"].sum() / src, 3), pulled_share_of_supply=round(hv["can"].sum() / src, 3), broke=round((hv["end"] == 1).mean(), 3)))
c = gr; out("flow_ratio_rth", dict(adds_per_trade_order=round(len(x) / len(tr), 1), near_cancel_contracts_per_traded=round(float((c["canb"].sum() + c["cana"].sum()) / (c["buy"].sum() + c["sell"].sum())), 1), volume=int(c["buy"].sum() + c["sell"].sum())))
# round numbers: size at a price compared with the same distance from the best price
p = np.loadtxt(os.path.join(d, "profile.txt")); p = pd.DataFrame(p, columns=["s", "k", "m", "z", "n"]); p = p[p.k >= 8]
base = p.groupby(["s", "k"])[["z", "n"]].sum(); p = p.join((base.z / base.n).rename("b"), on=["s", "k"]); p["e"] = p.n * p.b
def ro(m): a = p[m(p.m)]; return round(a.z.sum() / a.e.sum(), 2)
out("round_numbers_x_normal", {"x00": ro(lambda m: m == 0), "x50": ro(lambda m: m == 200), "x25/x75": ro(lambda m: m.isin([100, 300])), "other x10s": ro(lambda m: (m % 40 == 0) & ~m.isin([0, 200])), "other x5s": ro(lambda m: (m % 40 == 20) & ~m.isin([100, 300])), "whole point": ro(lambda m: (m % 4 == 0) & (m % 20 != 0)), "half": ro(lambda m: m % 4 == 2), "quarter": ro(lambda m: m % 2 == 1)})
pr = p.groupby("k")[["z", "n"]].sum()
p0 = pd.DataFrame(np.loadtxt(os.path.join(d, "profile.txt")), columns=["s", "k", "m", "z", "n"]).groupby("k")[["z", "n"]].sum(); pf = p0.z / p0.n
out("profile_contracts_by_tick", {int(k): round(pf[k], 2) for k in (0, 1, 2, 3, 5, 10, 20, 40, 80, 119)})
# resting fills: how long they waited, what price did next (points in favour of the resting order, mid to fill price)
mid = (g["bid"] + g["ask"]) / 8.; gt = g["t"]
def midat(ts): i = np.clip(np.searchsorted(gt, ts, "right") - 1, 0, len(g) - 1); return mid[i]
w = (fr["t"] - fr["tq"]) / 1e9; ans = {}
for nm, m in (("all", np.ones(len(fr), bool)), ("hit by a stop", fr["stop_agg"] == 1), ("hit by a fresh order", fr["stop_agg"] == 0)):
    ans[nm] = dict(n=int(m.sum()), **{f"{h}s": round(float(np.average((fr["side"] * (midat(fr["t"] + h * S) - fr["px"] / 4.))[m], weights=fr["sz"][m])), 3) for h in (1, 5, 60, 300)})
out("resting_fill_result_pts", ans); out("resting_fill_wait_s", q(w))
# stops
s = t[(t["stop"] == 1) & R(t["t"])]; idc = np.loadtxt(os.path.join(d, "idclock.txt"), dtype=np.int64)
born = np.interp(s["oid"], idc[:, 1], idc[:, 0]); known = s["oid"] >= idc[0, 1]; age = s["t"] / 1e9 - born
out("stops", dict(orders=len(s), contracts=int(s["vol"].sum()), share_of_volume=round(s["vol"].sum() / tr["vol"].sum(), 4), older_than_file=round((~known).mean(), 3), age_s=q(age[known], (10, 25, 50, 75, 90)), one_lot=round((s["vol"] == 1).mean(), 3)))
slip = s["side"] * (s["p1"] - s["prevpx"]) / 4.; av = s["side"] * ((s["p0"] + s["p1"]) / 2 - s["prevpx"]) / 4.
out("stop_fill_beyond_last_trade_pts", dict(mean=round(float(np.average(slip, weights=s["vol"])), 3), **q(slip, (50, 75, 90, 95, 99)), by_window={k: round(float(slip[(s["t"] > RTH0 + a * 60 * S) & (s["t"] <= RTH0 + b * 60 * S)].mean()), 3) for k, (a, b) in win.items()}))
# validation: at a fresh extreme of the last N seconds?
pm = pd.DataFrame(dict(sec=t["t"] // S, hi=np.maximum(t["p0"], t["p1"]), lo=np.minimum(t["p0"], t["p1"]))).groupby("sec").agg(hi=("hi", "max"), lo=("lo", "min")).reindex(range(OPEN // S, OPEN // S + 82801))
val = {}
for n in (60, 300, 900):
    hh = pm.hi.rolling(n, min_periods=1).max().shift(1); ll = pm.lo.rolling(n, min_periods=1).min().shift(1); i = tr["t"] // S - OPEN // S
    beyond = np.where(tr["side"] > 0, tr["p1"] - hh.values[i], ll.values[i] - tr["p1"]); z = tr["stop"] == 1
    val[n] = dict(stops_at_new_extreme=round((beyond[z] >= 0).mean(), 3), others=round((beyond[~z] >= 0).mean(), 3), stop_share_of_volume_when_beyond_1tick=round(tr["vol"][(beyond >= 1) & z].sum() / tr["vol"][beyond >= 1].sum(), 3), stops_beyond_pts=q(beyond[z & (beyond >= 1)] / 4, (25, 50, 75, 90)))
out("stop_validation", val)
json.dump(st, open(sys.argv[2], "w"), indent=1, default=float)
