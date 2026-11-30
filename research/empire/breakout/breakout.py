"""EMPIRE breakout: run the 5 pre-registered variants of DESIGN.md (research only) -> results.json."""
import collections, datetime as dt, json, os, sys
from zoneinfo import ZoneInfo
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
from engine.analytics import PLANS, simulate_eval  # noqa

TICK, PV, COMM, SLIP, RISK, MAXQ = 0.25, 2.0, 1.40, 0.25, 400.0, 40
ET = ZoneInfo("America/New_York")
SPANS = {"PICK": ("2026-01-01", "2026-06-30"), "JulNov": ("2026-07-01", "2026-11-27"),
         "2021-25": ("2021-10-18", "2025-12-31"), "Drought": ("2026-10-15", "2026-11-27")}
CHECK = ("JulNov", "2021-25")


def load():
    a = np.genfromtxt(os.path.join(ROOT, "data", "NQ_5m.csv"), delimiter=",", skip_header=1)
    t, o, h, l, c = a[:, 0].astype(np.int64), a[:, 1], a[:, 2], a[:, 3], a[:, 4]
    loc = [dt.datetime.fromtimestamp(int(x), ET) for x in t]
    mod = np.array([x.hour * 60 + x.minute for x in loc])
    cal = [x.date() for x in loc]
    # trading day: bars at/after 18:00 belong to the next calendar weekday
    tday = []
    for x, m in zip(cal, mod):
        d = x + dt.timedelta(days=1) if m >= 18 * 60 else x
        while d.weekday() >= 5:
            d += dt.timedelta(days=1)
        tday.append(str(d))
    return dict(t=t, o=o, h=h, l=l, c=c, mod=mod, day=np.array(tday))


def build_days(B):
    days = collections.OrderedDict()
    for i, d in enumerate(B["day"]):
        days.setdefault(d, []).append(i)
    out = []
    pc = None
    for d, ix in days.items():
        ix = np.array(ix)
        m = B["mod"][ix]
        rth = ix[(m >= 570) & (m < 960)]
        if len(rth) < 60:
            pc = None
            continue
        on = ix[(m >= 18 * 60) | (m < 9 * 60 + 30)]
        hh, ll, cc = B["h"][rth], B["l"][rth], B["c"][rth]
        prev = np.r_[B["c"][rth[0] - 1], cc[:-1]]
        tr = np.maximum(hh, prev) - np.minimum(ll, prev)
        dh, dl = B["h"][ix].max(), B["l"][ix].min()
        dtr = (max(dh, pc) - min(dl, pc)) if pc is not None else dh - dl
        pc = B["c"][ix[-1]]
        out.append(dict(day=d, rth=rth, on=on, atr5=float(tr.mean()), dtr=float(dtr)))
    # causal regime ratio and prior daily ATR14
    a5 = np.array([x["atr5"] for x in out]); dtr = np.array([x["dtr"] for x in out])
    for k, x in enumerate(out):
        base = a5[max(0, k - 255):max(0, k - 5)]
        x["ratio"] = float(a5[k - 5:k].mean() / np.median(base)) if k >= 65 else None
        x["datr"] = float(dtr[k - 14:k].mean()) if k >= 14 else None
    return out


def trade(B, D, k0, d, stop, tgt_r, end_mod=955):
    """enter at the open of bar k0 (+slip) in direction d; stop price given; one target at tgt_r R; exit 15:55 close."""
    entry = B["o"][k0] + SLIP * d
    risk = (entry - stop) * d
    if risk < 8 or risk > 200:
        return None
    q = min(MAXQ, int(RISK / (risk * PV)))
    if q < 1:
        return None
    tgt = entry + tgt_r * risk * d
    worst = 0.0
    rth = D["rth"]
    for k in rth[rth >= k0]:
        hi, lo = B["h"][k], B["l"][k]
        adverse = (lo - entry) if d > 0 else (entry - hi)
        worst = min(worst, adverse)
        if (lo <= stop) if d > 0 else (hi >= stop):
            px, why = stop - SLIP * d, "STOP"; break
        if (hi >= tgt) if d > 0 else (lo <= tgt):
            px, why = tgt - SLIP * d, "TARGET"; break
        if B["mod"][k] >= end_mod:
            px, why = B["c"][k] - SLIP * d, "TIME"; break
    else:
        px, why = B["c"][rth[-1]] - SLIP * d, "EOD"
    pts = (px - entry) * d
    pnl = pts * PV * q - COMM * q
    return dict(day=D["day"], et=int(B["t"][k0]), d=int(d), risk_pts=round(risk, 2), q=q, pts=round(pts, 2),
                pnl=round(pnl, 2), low=round(min(pnl, worst * PV * q - COMM * q), 2), x=why, r=round(pts / risk, 3))


def first_break(B, D, hi, lo, m0, m1):
    for k in D["rth"]:
        m = B["mod"][k]
        if m < m0:
            continue
        if m > m1:
            return None
        if B["c"][k] > hi:
            return k, 1
        if B["c"][k] < lo:
            return k, -1
    return None


def sig(name, B, D):
    rth, mod = D["rth"], B["mod"][D["rth"]]
    if name in ("V1", "V2"):
        end = 599 if name == "V1" else 584
        orb = rth[mod <= end]
        hi, lo = B["h"][orb].max(), B["l"][orb].min()
        fb = first_break(B, D, hi, lo, end + 1, 715)
        if not fb:
            return None
        k, d = fb
        if name == "V1":
            stop = (hi + lo) / 2 - TICK * d
        else:
            stop = (B["l"][k] - TICK) if d > 0 else (B["h"][k] + TICK)
        return k + 1, d, stop, 2.0
    if name in ("V3", "V4"):
        if D["datr"] is None:
            return None
        end, thr = (595, 0.25) if name == "V3" else (625, 0.35)
        win = rth[mod <= end]
        kc = win[-1]
        if B["mod"][kc] != end:
            return None
        move = B["c"][kc] - B["o"][win[0]]
        hi, lo = B["h"][win].max(), B["l"][win].min()
        if abs(move) < thr * D["datr"] or hi <= lo:
            return None
        d = 1 if move > 0 else -1
        pos = (B["c"][kc] - lo) / (hi - lo)
        if (d > 0 and pos < 0.75) or (d < 0 and pos > 0.25):
            return None
        sw = win if name == "V3" else rth[(mod >= 600) & (mod <= 625)]
        stop = (B["l"][sw].min() - TICK) if d > 0 else (B["h"][sw].max() + TICK)
        return kc + 1, d, stop, 3.0
    if name == "V5":
        on = D["on"]
        if len(on) < 50:
            return None
        hi, lo = B["h"][on].max(), B["l"][on].min()
        fb = first_break(B, D, hi, lo, 570, 715)
        if not fb:
            return None
        k, d = fb
        stop = (B["l"][k] - TICK) if d > 0 else (B["h"][k] + TICK)
        return k + 1, d, stop, 2.0


def run(name, B, DAYS, gate=True):
    T = []
    for D in DAYS:
        if gate and not (D["ratio"] is not None and D["ratio"] >= 1.25):
            continue
        s = sig(name, B, D)
        if not s:
            continue
        k0, d, stop, r = s
        if k0 not in set(D["rth"]):
            continue
        t = trade(B, D, k0, d, stop, r)
        if t:
            T.append(t)
    return T


def dd_of(p):
    if not len(p):
        return 0.0
    eq = np.cumsum(p)
    return float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min())


def pass_stats(days, horizon=60):
    plan = PLANS["builder_50k"]
    pn = [x[0] for x in days]; lo = [x[1] for x in days]
    P = F = 0; ud = []
    for i in range(len(days)):
        r = simulate_eval(pn[i:i + horizon], plan, lo[i:i + horizon])
        P += r["result"] == "PASS"; F += r["result"] == "FAIL"
        if r["result"] == "PASS":
            ud.append(r.get("days") or r.get("days_to_pass") or r.get("n_days"))
    ud = [u for u in ud if u]
    return (round(100 * P / (P + F), 1) if P + F else None), (float(np.median(ud)) if ud else None), P, F


def metrics(T, ss, hiweeks):
    p = np.array([t["pnl"] for t in T]) if T else np.zeros(0)
    gl = -p[p < 0].sum()
    by = collections.defaultdict(lambda: [0.0, 0.0])
    for t in T:
        b = by[t["day"]]; b[1] = min(b[1], b[0] + t["low"]); b[0] += t["pnl"]
    days = [tuple(by[d]) if d in by else (0.0, 0.0) for d in ss]
    pr, med, P, F = pass_stats(days)
    hw = max(1, hiweeks)
    return {"n": len(T), "tpw": round(len(T) / (len(ss) / 5), 2), "tpw_hi_week": round(len(T) / hw, 2),
            "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None, "net": round(float(p.sum())),
            "per_month": round(float(p.sum()) / (len(ss) / 21.0)), "dd": round(dd_of(p)),
            "win": round(100 * float((p > 0).mean()), 1) if len(p) else None,
            "avg_r": round(float(np.mean([t["r"] for t in T])), 3) if T else None,
            "pass_50k": pr, "pass_fail": [P, F], "med_days_pass": med}


def perm_p(x, n=10000, seed=7):
    x = np.asarray(x, float)
    if not len(x) or not np.any(x):
        return 1.0
    rng = np.random.default_rng(seed)
    sims = (rng.choice([-1.0, 1.0], size=(n, len(x))) * x).sum(1)
    return float((1 + (sims >= x.sum()).sum()) / (n + 1))


def lit_daily():
    sys.path.insert(0, os.path.join(ROOT, "research", "lit", "drought-2026-11-27"))
    import common as c
    from engine import lit
    from tools import lit_final as lf
    P = {**lit.DEFAULTS, **c.live_P()}
    M, C = lf.market(P["ref"], P["extra_boxes"])
    T = lit.run_x(M, C, P, c.sessions(), B1=lf.bars(M, "1m"), B5=lf.bars(M, "5m"))
    out = collections.Counter()
    for t in T:
        out[t["day"]] += t["pnl"]
    return out, T


def atlas_daily():
    d = json.load(open(os.path.join(ROOT, "research", "lab", "combo_account_trades.json")))
    cols = d["cols"]; out = collections.Counter()
    for row in d["rows"]:
        r = dict(zip(cols, row))
        if r["s"] == "A" and r["risk"]:
            q = max(1, int(250.0 / (r["risk"] * PV)))
            out[r["day"]] += (r["pts"] - 2 * SLIP) * PV * q - COMM * q
    return out


def main():
    B = load()
    DAYS = build_days(B)
    S = [x["day"] for x in DAYS]
    hi_days = {x["day"] for x in DAYS if x["ratio"] is not None and x["ratio"] >= 1.25}
    def hiweeks(a, b):
        return len({dt.date.fromisoformat(d).isocalendar()[:2] for d in hi_days if a <= d <= b})
    gate_share = {sp: round(100 * sum(1 for d in S if a <= d <= b and d in hi_days) / max(1, sum(1 for d in S if a <= d <= b)), 1)
                  for sp, (a, b) in SPANS.items()}
    print("gate on % of sessions:", gate_share, flush=True)
    LD, LT = lit_daily()
    AD = atlas_daily()
    print("LIT trades", len(LT), flush=True)
    out = {"design": "DESIGN.md (commit e726a2a0, before this run)", "gate_on_pct": gate_share, "variants": {}, "ungated": {}}
    R = {}
    for nm in ("V1", "V2", "V3", "V4", "V5"):
        for gate in (True, False):
            T = run(nm, B, DAYS, gate)
            tgt = out["variants"] if gate else out["ungated"]
            tgt[nm] = {sp: metrics([t for t in T if a <= t["day"] <= b], [d for d in S if a <= d <= b], hiweeks(a, b))
                       for sp, (a, b) in SPANS.items()}
            if gate:
                R[nm] = T
            print(nm, "gated" if gate else "ungated", json.dumps({sp: {k: v[k] for k in ("n", "pf", "net", "dd", "pass_50k")}
                                                                  for sp, v in tgt[nm].items()}), flush=True)
    # Holm on the CHECK spans (out of pick)
    pv = {}
    for nm, T in R.items():
        x = [t["pnl"] for t in T if any(SPANS[sp][0] <= t["day"] <= SPANS[sp][1] for sp in CHECK)]
        pv[nm] = perm_p(x)
    order = sorted(pv, key=pv.get); holm = {}; mx = 0.0
    for i, nm in enumerate(order):
        mx = max(mx, min(1.0, (len(order) - i) * pv[nm])); holm[nm] = round(mx, 4)
    # portfolio
    for nm, T in R.items():
        dd = collections.Counter()
        for t in T:
            dd[t["day"]] += t["pnl"]
        port = {}
        for sp, (a, b) in SPANS.items():
            ss = [d for d in S if a <= d <= b]
            v = np.array([dd[d] for d in ss]); l = np.array([LD[d] for d in ss])
            sa = [d for d in ss if d <= "2026-10-16"]
            av = np.array([dd[d] for d in sa]); aa = np.array([AD[d] for d in sa])
            idle = [d for d in ss if LD[d] == 0]
            comb = v + l
            port[sp] = {"corr_lit": round(float(np.corrcoef(v, l)[0, 1]), 3) if v.std() and l.std() else None,
                        "corr_atlas": round(float(np.corrcoef(av, aa)[0, 1]), 3) if len(av) > 2 and av.std() and aa.std() else None,
                        "lit_idle_days": len(idle), "net_on_lit_idle": round(sum(dd[d] for d in idle)),
                        "per_month_on_lit_idle": round(sum(dd[d] for d in idle) / (len(ss) / 21.0)),
                        "lit_net": round(float(l.sum())), "lit_dd": round(dd_of(l)), "lit_pass_50k": pass_stats([(x, min(0, x)) for x in l])[0],
                        "combo_net": round(float(comb.sum())), "combo_dd": round(dd_of(comb)),
                        "combo_pass_50k": pass_stats([(x, min(0, x)) for x in comb])[0]}
        out["variants"][nm]["portfolio"] = port
    # pick + judge
    elig = {nm: out["variants"][nm]["PICK"]["net"] for nm in R if (out["variants"][nm]["PICK"]["pf"] or 0) >= 1.2}
    pick = max(elig, key=elig.get) if elig else None
    for nm in R:
        V = out["variants"][nm]
        ok = {sp: bool(V[sp]["net"] > 0 and (V[sp]["pf"] or 0) >= 1.2 and V[sp]["dd"] > -4000) for sp in CHECK}
        V["judge"] = {"check_ok": ok, "p_check": round(pv[nm], 4), "holm_p": holm[nm], "picked": nm == pick,
                      "verdict": ("PASS" if nm == pick and all(ok.values()) and holm[nm] < 0.05 else
                                  "candidate, not proven" if nm == pick and all(ok.values()) else
                                  "REJECTED" if nm == pick else "not picked")}
    out["pick"] = pick
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    json.dump({nm: T for nm, T in R.items()}, open(os.path.join(HERE, "trades.json"), "w"))
    print("PICK", pick, json.dumps({nm: out["variants"][nm]["judge"] for nm in R}))


if __name__ == "__main__":
    main()
