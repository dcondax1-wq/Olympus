"""The 2026-12-25 historical tests on fresh settled Kalshi markets (closed Nov 11 - Dec 25 2026).  python study.py -> results.json
Protocol, fixed before any number was read:
 * taker buys at the ask (NO ask = 1 - YES bid), never the mid; fee 0.07 p (1-p) x the series multiplier; spread over 6c = no trade; one contract a signal, hold to settle.
 * maker = a resting order at the best bid seen at the decision, counted as filled ONLY if a later hour traded THROUGH it (at least one tick worse);
   maker fee 0 unless the series charges it (then 0.0175 p (1-p)). 'touch' fills are shown as the optimistic bound, never used to choose.
 * PICK = closed Nov 11 - Dec 4, CHECK = Dec 5 - Dec 25, read once. A cell is carried only if its PICK t beats the one-sided Bonferroni bar over ALL cells of its family.
 * rules frozen by earlier work (weather forecast 5c rule) use the whole new period as check.
 * resting orders live until the close (temperature) or 5 h before the scheduled end (other kinds).
 * clusters = settlement day; ranges = 4,000 bootstrap draws of whole days, seed 7."""
import bisect, calendar, collections, datetime as dt, gzip, json, math, os, sys
from statistics import NormalDist
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "kalshi_edge_C"))
from mos_fetch import STATIONS
OUT = os.environ.get("KLAB_OUT", "/tmp/klab_out"); N = NormalDist()
CUT = calendar.timegm((2026, 12, 5, 6, 0, 0)); MAXS = 0.0601
BANDS = [(.01, .05), (.05, .10), (.10, .25), (.25, .50), (.50, .75), (.75, .90), (.90, .95), (.95, .995)]
FEES = json.load(open(f"{OUT}/fees.json")) if os.path.exists(f"{OUT}/fees.json") else {}


def load(fn):
    out = []
    try:
        for l in gzip.open(f"{OUT}/{fn}", "rt"): out.append(json.loads(l))
    except (EOFError, FileNotFoundError) as e: print("partial", fn, repr(e))
    return out


def quote(m, t, age=6 * 3600):
    """last hourly quote at or before t, not older than 6 h (age 0 = the quote of exactly that hour, needed when legs are compared)"""
    k = m["k"]; i = bisect.bisect_right([c[0] for c in k], t) - 1
    if i < 0 or t - k[i][0] > age or k[i][1] is None or k[i][2] is None: return None
    return k[i][1], k[i][2], i


def stat(R, key="pnl"):
    """R = [(day, cost, pnl, win)]"""
    if not R: return {"n": 0}
    d = np.array([r[0] for r in R]); c = np.array([r[1] for r in R]); p = np.array([r[2] for r in R]); w = np.array([r[3] for r in R])
    u, ix = np.unique(d, return_inverse=True); P = np.bincount(ix, p, len(u)); C = np.bincount(ix, c, len(u)); e = p.sum() / c.sum()
    se = math.sqrt(float(((P - e * C) ** 2).sum())) / c.sum(); se = max(se, math.sqrt(float((c * (1 - c)).clip(1e-4).sum())) / c.sum())
    rng = np.random.default_rng(7); j = rng.integers(0, len(u), (4000, len(u))); b = P[j].sum(1) / C[j].sum(1).clip(1e-9)
    return dict(n=len(R), days=len(u), won=round(float(w.mean()), 4), price=round(float(c.mean()), 4), roi=round(float(e), 4), c_per=round(float(p.mean()) * 100, 2),
                t=round(e / se, 2), ci95=[round(float(x), 4) for x in np.percentile(b, [2.5, 97.5])])


def family(cells, minpick=60):
    """cells {name: rows (ts, day, cost, pnl, win)} -> every cell counted, carried ones checked once"""
    P = {k: stat([r[1:] for r in v if r[0] < CUT]) for k, v in cells.items()}
    el = {k: v for k, v in P.items() if v["n"] >= minpick and v["days"] >= 8}
    bar = N.inv_cdf(1 - 0.05 / max(1, len(el))); out = []
    for k, v in sorted(el.items(), key=lambda x: -x[1]["t"]):
        out.append({"cell": k, "pick": v, "carried": v["t"] > bar and v["roi"] > 0, "check": stat([r[1:] for r in cells[k] if r[0] >= CUT])})
    ca = [c for c in out if c["carried"]]
    return dict(cells_defined=len(cells), cells_counted=len(el), bar_t=round(bar, 2), carried=len(ca), pick_positive=sum(c["pick"]["roi"] > 0 for c in out),
                check_positive=sum(c["check"].get("roi", -1) > 0 for c in out), both_positive=sum(c["pick"]["roi"] > 0 and c["check"].get("roi", -1) > 0 for c in out),
                survive=[c["cell"] for c in ca if c["check"]["n"] and c["check"]["ci95"][0] > 0], cells=out)


def bets(m, t, mult=1.0, makerfee=False, until=9e18):
    """all four bets at decision time t: (kind, side, cost, pnl, win) + mid"""
    q = quote(m, t)
    if not q: return None
    b, a, i = q
    if not (0 <= b < a <= 1) or a - b > MAXS: return None
    y = m["res"] == "yes"; out = []
    later = [c for c in m["k"][i + 1:] if c[4] is not None and c[0] <= until]
    lo = min((c[4] for c in later), default=9); hi = max((c[5] for c in later), default=-9)
    for side, ask, bid, w, thru, touch in (("yes", a, b, y, lo < b - 1e-9, lo <= b + 1e-9), ("no", 1 - b, 1 - a, not y, hi > a + 1e-9, hi >= a - 1e-9)):
        if .01 <= ask <= .99: out.append(("taker", side, ask, w - ask - .07 * mult * ask * (1 - ask), w))
        if .01 <= bid <= .99:
            f = .0175 * mult * bid * (1 - bid) if makerfee else 0
            if thru: out.append(("maker", side, bid, w - bid - f, w))
            if touch: out.append(("maker_touch", side, bid, w - bid - f, w))
            out.append(("maker_try", side, bid, 0, thru))
    return out, (a + b) / 2, y


def band(p):
    for a, b in BANDS:
        if a - 1e-9 <= p < b: return f"{a*100:g}-{b*100:g}c"


dayof = lambda t: t // 86400


def calib(rows, nb=10):
    out = []
    ed = [0, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95, 1.0001]
    for a, b in zip(ed, ed[1:]):
        r = [x for x in rows if a <= x[1] < b]
        if len(r) < 25: continue
        n = len(r); w = sum(x[2] for x in r); s = stat([(x[0], .5, x[2] - .5, x[2]) for x in r])      # day-cluster range of the win rate
        lo, hi = [.5 + .5 * z for z in s["ci95"]]
        ph = w / n; z = 1.96; d = 1 + z * z / n; wl = (ph + z * z / 2 / n - z * math.sqrt(ph * (1 - ph) / n + z * z / 4 / n / n)) / d; wh = (ph + z * z / 2 / n + z * math.sqrt(ph * (1 - ph) / n + z * z / 4 / n / n)) / d
        out.append(dict(p=round(sum(x[1] for x in r) / n, 4), n=n, won=int(w), lo=round(max(0, min(lo, wl)), 4), hi=round(min(1, max(hi, wh)), 4)))
    return out


# ---------------------------------------------------------------- weather
def city(s):
    for p in ("KXHIGHT", "KXHIGH", "KXLOWT"):
        if s.startswith(p) and s[len(p):] in STATIONS: return s[len(p):]


def rng_of(m):
    if m["st"] == "less": return -99., m["cs"] - 1.
    if m["st"] == "greater": return m["fs"] + 1., 199.
    return float(m["fs"]), float(m["cs"])


def weather():
    W = load("weather.jsonl.gz"); X = json.load(open(f"{OUT}/wx.json")); old = json.load(gzip.open(os.path.join(HERE, "..", "kalshi_edge_C", "data", "mos.json.gz"), "rt"))
    LEAD = {"12p": "12", "18p": "6", "00": "0", "06": "-6"}
    def fc(st, d, kind, leads):
        v = []
        for mdl in ("GFS", "NBS", "NAM"):
            a = X["mos"].get(st, {}).get(d, {}).get(kind, {}).get(mdl, {}); o = old.get(st, {}).get(d, {}).get(kind, {}).get(mdl, {})
            a = {**{LEAD[k]: z for k, z in o.items() if k in LEAD}, **a}
            z = next((a[l] for l in leads if l in a), None)
            if z is not None: v.append(z)
        return sum(v) / len(v) if v else None
    ev = collections.defaultdict(list)
    for m in W: ev[m["e"]].append(m)
    settle = collections.Counter(); diffs = []; cells = collections.defaultdict(list); rules = collections.defaultdict(list); cal = []; br = []; arb = []; hours = 0; ladder = [0, 0]; tries = [0, 0]
    err = {"evening": [], "morning": []}; memo = {}
    for e, ms in ev.items():
        c = city(ms[0]["s"]); low = ms[0]["s"].startswith("KXLOWT"); kind = "n" if low else "x"
        try: day = dt.datetime.strptime(e.split("-")[1], "%y%b%d").date()
        except ValueError: continue
        d = str(day); act = None; ms = [m for m in ms if m["st"] in ("less", "greater", "between")]; ms.sort(key=lambda m: rng_of(m)[0])
        st = STATIONS.get(c) if c else None
        if st:
            v = X["cli"].get(st, {}).get(d); v = v[1 if low else 0] if v else None
            if isinstance(v, (int, float)) and ms and ms[0]["ev"] not in (None, ""):
                x = round(float(ms[0]["ev"]) - v, 1); settle[x] += 1
                if x: diffs.append([e, float(ms[0]["ev"]), v])
        # --- set consistency, every hour: buy one YES of every bucket, or one NO of every bucket
        tiled = len(ms) >= 4 and rng_of(ms[0])[0] == -99 and rng_of(ms[-1])[1] == 199 and all(rng_of(a)[1] + 1 == rng_of(b)[0] for a, b in zip(ms, ms[1:]))
        if tiled:
            for t in range((ms[0]["ct"] - 37 * 3600) // 3600 * 3600, ms[0]["ct"], 3600):
                q = [quote(m, t, 0) for m in ms]
                if any(x is None for x in q): continue
                hours += 1; fe = lambda p: .07 * p * (1 - p)
                ya = [x[1] for x in q]; na = [1 - x[0] for x in q]
                if max(ya) < 1: s = 1 - sum(ya) - sum(map(fe, ya)); s > 0 and arb.append((e, t, "yes", s, min(m["k"][x[2]][3] for m, x in zip(ms, q))))
                if max(na) < 1: s = len(q) - 1 - sum(na) - sum(map(fe, na)); s > 0 and arb.append((e, t, "no", s / (len(q) - 1), min(m["k"][x[2]][3] for m, x in zip(ms, q))))
        # --- forecast model, walk-forward bias and spread from the 60 days before
        for T, off, leads in (("evening", 28, ("6", "12")), ("morning", 17, ("0", "6", "12"))):
            pr = None
            if st:
                key = (st, kind, T, d)
                if key not in memo:
                    F = fc(st, d, kind, leads); res = []
                    for k in range(2, 62):
                        dd = str(day - dt.timedelta(days=k)); a = X["cli"].get(st, {}).get(dd); f = fc(st, dd, kind, leads)
                        a = a[1 if low else 0] if a else None
                        if f is not None and isinstance(a, (int, float)): res.append(a - f)
                    memo[key] = (F + float(np.mean(res)), max(1.2, float(np.std(res)))) if F is not None and len(res) >= 20 else None
                pr = memo[key]
                a = X["cli"].get(st, {}).get(d); a = a[1 if low else 0] if a else None
                if pr and isinstance(a, (int, float)): err[T].append(abs(a - pr[0]))
            for m in ms:
                r = bets(m, m["ct"] - off * 3600)
                if not r: continue
                B, mid, y = r; dy = dayof(m["ct"] - 12 * 3600); lab = ("low" if low else "high") + " " + T
                cal.append((dy, mid, float(y), T))
                pm = None
                if pr:
                    lo, hi = rng_of(m); pm = N.cdf((hi + .5 - pr[0]) / pr[1]) - N.cdf((lo - .5 - pr[0]) / pr[1]); br.append((m["ct"], T, mid, pm, float(y)))
                for k, side, p, pnl, w in B:
                    if k == "maker_try": tries[0] += 1; tries[1] += w; continue
                    row = (m["ct"], dy, p, pnl, float(w))
                    cells[f"{k} | {lab} | buy {side} | {band(p)}"].append(row)
                    if k == "taker": rules["buy everything (control)"].append(row)
                    if k == "maker": rules["maker: rest at every best bid (through fills)"].append(row)
                    if pm is not None and k == "taker":      # idea found in THIS data (the forecast side loses): so this table is not proof, see fade_check.py
                        oth = next((z[2] for z in B if z[0] == "taker" and z[1] != side), None); g2 = None if oth is None else (1 - pm if side == "yes" else pm) - oth - .07 * oth * (1 - oth)
                        for th in (.05, .10, .15):
                            if g2 is not None and g2 >= th: rules[f"fade the forecast by {int(th*100)}c+, {T}"].append(row)
                    if pm is not None and k == "maker":
                        g3 = (1 - pm if side == "yes" else pm) - (1 - p)      # the forecast likes the other side by this much
                        for th in (.05, .10, .15):
                            if g3 >= th: rules[f"fade the forecast by {int(th*100)}c+ with a resting order, {T}"].append(row)
                    if pm is not None:
                        g = (pm if side == "yes" else 1 - pm) - p
                        for th in (.05, .10, .15):
                            if k == "taker" and g - .07 * p * (1 - p) >= th: rules[f"taker: NWS forecast says {int(th*100)}c+ too cheap, {T}"].append(row)
                            if k == "maker" and g >= th: rules[f"maker: NWS forecast says {int(th*100)}c+ too cheap, {T}"].append(row)
    f1 = family({k: v for k, v in cells.items() if k.startswith("taker")}); f2 = family({k: v for k, v in cells.items() if k.startswith("maker |")})
    f3 = family({k: v for k, v in cells.items() if k.startswith("maker_touch")}); f3.pop("cells")
    R = {k: {"all": stat([r[1:] for r in v]), "pick": stat([r[1:] for r in v if r[0] < CUT]), "check": stat([r[1:] for r in v if r[0] >= CUT])} for k, v in sorted(rules.items())}
    B = {}
    for T in ("evening", "morning"):
        z = np.array([x[2:] for x in br if x[1] == T]); pk = np.array([x[2:] for x in br if x[1] == T and x[0] < CUT]); ck = np.array([x[2:] for x in br if x[1] == T and x[0] >= CUT])
        if len(ck) < 50 or len(pk) < 50: continue
        w = min(np.arange(0, 1.01, .05), key=lambda w: (((1 - w) * pk[:, 0] + w * pk[:, 1] - pk[:, 2]) ** 2).mean())
        s = lambda a: dict(n=len(a), market=round(float(((a[:, 0] - a[:, 2]) ** 2).mean()), 5), forecast=round(float(((a[:, 1] - a[:, 2]) ** 2).mean()), 5), mix=round(float((((1 - w) * a[:, 0] + w * a[:, 1] - a[:, 2]) ** 2).mean()), 5))
        B[T] = dict(weight_on_forecast=round(float(w), 2), pick=s(pk), check=s(ck), forecast_mae_f=round(float(np.mean(err[T])), 2))
    return dict(markets=len(W), events=len(ev), series=len({m["s"] for m in W}), settlement_vs_nws={"compared": sum(settle.values()), "equal": settle[0.0], "different": diffs},
                rules=R, brier=B, taker_cells=f1, maker_cells=f2, maker_touch_bound=f3, maker_fill_rate=round(tries[1] / max(1, tries[0]), 4),
                sets=dict(event_hours=hours, hits=len(arb), events=len({a[0] for a in arb}), median_edge=round(float(np.median([a[3] for a in arb])), 4) if arb else None,
                          max_edge=round(max([a[3] for a in arb], default=0), 4), hits_every_leg_traded=sum(a[4] > 0 for a in arb),
                          sum_edge_one_contract=round(sum(a[3] for a in arb), 3))), cal


def broad():
    B = load("broad.jsonl.gz"); cells = collections.defaultdict(list); pooled = collections.defaultdict(list); cal = []; cnt = collections.Counter(); lad = [0, 0, 0]; tries = collections.Counter()
    evs = collections.defaultdict(list)
    for m in B:
        cnt[m["cat"]] += 1; ft, fm = FEES.get(m["s"], ["quadratic", 1]); fm = 1 if fm is None else fm
        if m["st"] == "greater" and m["fs"] is not None: evs[(m["e"], m["ct"])].append(m)
        for T, off in (("24 h", 24), ("6 h", 6)):
            t = m["xt"] - off * 3600
            if not (m["ot"] < t < m["ct"]): continue
            r = bets(m, t, fm, ft == "quadratic_with_maker_fees", m["xt"] - 5 * 3600)
            if not r: continue
            b, mid, y = r; dy = dayof(m["xt"]); cal.append((dy, mid, float(y), m["cat"], T))
            for k, side, p, pnl, w in b:
                if k == "maker_try": tries["n"] += 1; tries["f"] += w; continue
                row = (m["ct"], dy, p, pnl, float(w)); bd = band(p)
                if k != "maker_touch":
                    cells[f"{k} | {m['cat']} | {T} | {bd}"].append(row)
                    pooled[f"{k} | all | {T} | {bd}"].append(row); pooled[f"{k} | {m['cat']} | {T} | all prices"].append(row); pooled[f"{k} | all | {T} | all prices"].append(row)
                else: pooled[f"maker_touch | all | {T} | all prices"].append(row)
    hit = []
    for (e, _), ms in evs.items():       # above-X must never cost less than above-Y when X < Y
        ms.sort(key=lambda m: m["fs"])
        for a, b in zip(ms, ms[1:]):
            if a["fs"] == b["fs"] or a["ttl"][:12] != b["ttl"][:12]: continue
            for t in range(max(a["ot"], b["ot"], a["xt"] - 30 * 3600) // 3600 * 3600 + 3600, min(a["ct"], b["ct"]), 3600):
                qa, qb = quote(a, t, 0), quote(b, t, 0)
                if not qa or not qb: continue
                lad[0] += 1; ya, nb = qa[1], 1 - qb[0]
                if ya >= 1 or nb >= 1: continue
                s = 1 - ya - nb - .07 * (ya * (1 - ya) + nb * (1 - nb))
                if s > 0: hit.append((e, a["s"], round(s, 4), min(a["k"][qa[2]][3], b["k"][qb[2]][3]) > 0, a["res"] == "yes" or b["res"] == "no"))
    f1 = family({k: v for k, v in cells.items() if k.startswith("taker")}); f2 = family({k: v for k, v in cells.items() if k.startswith("maker |")})
    P = {k: {"pick": stat([r[1:] for r in v if r[0] < CUT]), "check": stat([r[1:] for r in v if r[0] >= CUT]), "all": stat([r[1:] for r in v])} for k, v in sorted(pooled.items()) if len(v) >= 60}
    return dict(markets=len(B), by_category=dict(cnt), taker_cells=f1, maker_cells=f2, pooled=P, maker_fill_rate=round(tries["f"] / max(1, tries["n"]), 4),
                ladder=dict(pair_hours=lad[0], hits=len(hit), events=len({h[0] for h in hit}), both_traded=sum(h[3] for h in hit), median_edge=float(np.median([h[2] for h in hit])) if hit else None,
                            paid_at_least_1=sum(h[4] for h in hit), series=dict(collections.Counter(h[1] for h in hit).most_common(8)))), cal


if __name__ == "__main__":
    w, cw = weather(); b, cb = broad()
    res = {"at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "protocol": __doc__, "weather": w, "broad": b}
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    C = {"bins": calib([(x[0], x[1], x[2]) for x in cb if x[4] == "24 h"] + [x[:3] for x in cw if x[3] == "evening"]), "byCategory": {}}
    for c in sorted({x[3] for x in cb}):
        r = calib([x[:3] for x in cb if x[3] == c and x[4] == "24 h"])
        if r: C["byCategory"][c] = r
    C["byCategory"]["Weather"] = calib([x[:3] for x in cw if x[3] == "evening"])
    json.dump(C, open(os.path.join(HERE, "calib.json"), "w"), indent=1)
