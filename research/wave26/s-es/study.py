"""Lane s-es: scoring of PREREG.md parts A-F (own simulator and own statistics; the harness is used only for placebo + deflated Sharpe).
python -X utf8 research/wave26/s-es/study.py <folder with nq.json es28.json es18.json litnq.json lites.json>  -> results.json"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT); sys.dont_write_bytecode = True
TICK, COMM, PV = .25, 1.90, {"NQ": 2., "ES": 5.}
PER = {"P0": ("2021-10-18", "2025-04-13"), "P1": ("2025-04-14", "2025-12-31"), "P2": ("2026-01-01", "2026-06-30"),
       "P3": ("2026-07-01", "2026-10-16"), "P4": ("2026-10-17", "2026-12-23"), "ES era": ("2025-04-14", "2026-12-23")}
MEM = ("EMA", "MD", "SR"); NBOOT = 10000


class Mkt:
    def __init__(s, sym):
        d = pd.read_csv(f"{ROOT}/data/{sym}_5m.csv"); s.sym, s.pv = sym, PV[sym]
        s.t = d.time.to_numpy(np.int64); s.o, s.h, s.l, s.c = (d[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        et = pd.to_datetime(s.t, unit="s", utc=True).tz_convert("America/New_York")
        s.mod = (et.hour * 60 + et.minute).to_numpy(); s.day = (et + pd.Timedelta(hours=6)).strftime("%Y-%m-%d").to_numpy()
        s.rolls = [r["switch_t"] for r in json.load(open(f"{ROOT}/data/{sym}_rolls.json"))["rolls"]]
        g = pd.DataFrame({"d": s.day, "h": s.h, "l": s.l}).groupby("d").agg(h=("h", "max"), l=("l", "min"), n=("h", "size"))
        g = g[g.n >= 100]                                             # full sessions only
        s.rng = (g.h - g.l).rolling(20, min_periods=10).mean().shift(1)
        s.days = sorted(set(s.day)); s.pos = {int(x): i for i, x in enumerate(s.t)}
    def adr(s, day):
        i = s.rng.index.searchsorted(day, side="right") - 1
        return float(s.rng.iloc[i]) if i >= 0 else np.nan
    def straddles(s, a, b): return any(a < r <= b for r in s.rolls)


def sim(M, t, d, sd, td, extra=0):
    """Market entry at the open of bar t; stop / target distances from that open; flat at the 15:55 bar's open. Stop first when both are hit."""
    i = M.pos.get(int(t))
    if i is None or not (sd > 0) or M.mod[i] >= 955 and M.mod[i] < 1080: return None
    z = i
    while z < len(M.t) and M.day[z] == M.day[i] and not (955 <= M.mod[z] < 1080): z += 1
    ref = M.o[i]; sp, tp = ref - d * sd, ref + d * td; slip = TICK * (1 + extra); kind = "FLAT"; px = None
    for j in range(i, z):
        lo, hi = (M.l[j], M.h[j]) if d > 0 else (-M.h[j], -M.l[j]); s_, t_, o_ = sp * d, tp * d, M.o[j] * d
        if lo <= s_: px, kind = d * min(s_, o_), "STOP"; break
        if hi >= t_: px, kind = d * t_, "TARGET"; break
    if px is None: j = z if z < len(M.t) and M.day[z] == M.day[i] else z - 1; px = M.o[j] if j == z else M.c[j]
    if M.straddles(M.t[i], M.t[j]): return "ROLL"
    g = (px - ref) * d; pts = g - slip - (0 if kind == "TARGET" else slip)
    return dict(day=M.day[i], entry_t=int(M.t[i]), exit_t=int(M.t[j]) + 300, dir=d, gross_r=g / sd, usd=pts * M.pv - COMM, risk=sd,
                r=(pts * M.pv - COMM) / (sd * M.pv), kind=kind, sd=sd, td=td)


def own(T, sym, extra=0):
    """Generator trades -> per-micro rows with the rules' own exits. Slippage already in pts; gross takes it back out."""
    out = []
    for t in T:
        if "pts" not in t:                                            # LIT engine row: $ of 1 micro, commission in
            u = t["usd1"] - extra * 2 * TICK * PV[sym]; k = t["risk_pts"] * PV[sym]
            out.append({**t, "usd": u, "r": u / k, "gross_r": (t["usd1"] + COMM) / k, "risk": t["risk_pts"], "w": t["risk_pts"]}); continue
        lim = t["exit_kind"] in ("TP", "TARGET", "BE", "tp", "target", "be", "T")
        risk = t["risk_pts"] - TICK; g = t["pts"] + TICK * (1 if lim else 2)
        u = (t["pts"] - extra * TICK * (1 if lim else 2)) * PV[sym] - COMM
        out.append({**t, "usd": u, "r": u / (t["risk_pts"] * PV[sym]), "gross_r": g / risk, "risk": t["risk_pts"], "w": -t["w1"]})
    return out


def book(L, cap=2):
    """One position at a time, first `cap` trades of the day (ATLAS live rule)."""
    out, busy, n = [], 0, {}
    for t in sorted(L, key=lambda x: x["entry_t"]):
        if t["entry_t"] < busy or n.get(t["day"], 0) >= cap: continue
        out.append(t); busy = t["exit_t"]; n[t["day"]] = n.get(t["day"], 0) + 1
    return out


def inp(T, p): a, z = PER[p]; return [t for t in T if a <= t["day"] <= z]
def dd(x): c = np.cumsum(x); return float((np.maximum.accumulate(np.r_[0, c])[1:] - c).max()) if len(x) else 0.
def pf(x): g, l = x[x > 0].sum(), -x[x < 0].sum(); return round(float(g / l), 2) if l > 0 else None
def months(p): a, z = PER[p]; return ((pd.Timestamp(z) - pd.Timestamp(a)).days + 1) / 30.44


def sized(t, sym, risk): return int(risk // (t["risk"] * PV[sym]))
def score(T, sym, risk=250.):
    o = {}
    for p in PER:
        L = inp(T, p)
        if not L: continue
        q = np.array([sized(t, sym, risk) for t in L]); u = np.array([t["usd"] for t in L]); x = q * u
        o[p] = dict(n=len(L), per_week=round(len(L) / months(p) / 4.348, 1), win=round(100 * float((u > 0).mean())), gross_r=round(float(np.mean([t["gross_r"] for t in L])), 3),
                    net_r=round(float(np.mean([t["r"] for t in L])), 3), pf=pf(x), net=round(float(x.sum())), month=round(float(x.sum()) / months(p)), dd=round(dd(x)), no_size=int((q == 0).sum()))
    return o


def weeks(T, f):
    s = {}
    for t in T: s.setdefault(pd.Timestamp(t["day"]).strftime("%G-%V"), []).append(t[f])
    return s
def boot_mean(T, f, rng):
    w = list(weeks(T, f).values()); S = np.array([sum(x) for x in w]); N = np.array([len(x) for x in w])
    i = rng.integers(0, len(w), (NBOOT, len(w))); return S[i].sum(1) / N[i].sum(1)
def rngs(x): return [round(float(v), 3) for v in np.percentile(x, (5, 50, 95))]


def part_b(nq, es, f, rng):
    e = inp(es, "ES era"); n1 = inp(nq, "ES era"); n0 = inp(nq, "P0")
    A, B = weeks(n1, f), weeks(e, f); W = sorted(set(A) | set(B))
    sa, na, sb, nb = (np.array([g(D.get(w, [])) for w in W]) for D, g in ((A, sum), (A, len), (B, sum), (B, len)))
    i = rng.integers(0, len(W), (NBOOT, len(W))); diff = sa[i].sum(1) / na[i].sum(1) - sb[i].sum(1) / nb[i].sum(1)
    me = float(np.mean([t[f] for t in e])); o = dict(es_n=len(e), es_mean=round(me, 3), es_90=rngs(boot_mean(e, f, rng)), nq_same_dates=round(float(np.mean([t[f] for t in n1])), 3),
        nq_same_90=rngs(boot_mean(n1, f, rng)), nq_2021_25=round(float(np.mean([t[f] for t in n0])), 3), nq_n=[len(n1), len(n0)], nq_minus_es_90=rngs(diff), p_diff_le_0=round(float((diff <= 0).mean()), 4))
    for nm, src in (("power_same", n1), ("power_2021", n0)):
        w = list(weeks(src, f).values()); S = np.array([sum(x) for x in w]); N = np.array([len(x) for x in w]); k = max(1, round(len(e) / N.mean()))
        i = rng.integers(0, len(w), (NBOOT, k)); m = S[i].sum(1) / N[i].sum(1); o[nm] = round(float((m <= me).mean()), 4)
    return o


def swap(T, src, dst, delay=0, extra=0):
    out, lost, roll = [], 0, 0
    for t in T:
        i = src.pos.get(int(t["entry_t"]))
        if i is None or t["day"] < "2025-04-14": lost += t["day"] >= "2025-04-14"; continue
        k = 1. if src is dst else dst.adr(t["day"]) / src.adr(t["day"])
        ref = src.o[i] if not delay else t["entry"]
        sd, td = (ref - t["stop"]) * t["dir"], (t["target"] - ref) * t["dir"]
        if not (np.isfinite(k) and np.isfinite(src.adr(t["day"])) and sd > 0 and td > 0): lost += 1; continue
        r = sim(dst, t["entry_t"] + delay, t["dir"], sd * k, td * k, extra)
        if r == "ROLL": roll += 1
        elif r is None: lost += 1
        else: out.append(r)
    return out, dict(lost=lost, roll=roll)


def drift(T, src, dst, delay=0):
    """Signed move after the signal in units of dst's 20-day range, no stop or target."""
    o = {"60m": [], "close": []}
    for t in T:
        i = dst.pos.get(int(t["entry_t"]) + delay)
        if i is None or t["day"] < "2025-04-14" or not np.isfinite(dst.adr(t["day"])): continue
        z = i
        while z < len(dst.t) and dst.day[z] == dst.day[i] and not (955 <= dst.mod[z] < 1080): z += 1
        if z == i or dst.straddles(dst.t[i], dst.t[min(z, len(dst.t) - 1)]): continue
        a = dst.adr(t["day"])
        for nm, j in (("60m", min(i + 11, z - 1)), ("close", z - 1)): o[nm].append((dst.c[j] - dst.o[i]) * t["dir"] / a)
    return {k: dict(n=len(v), mean=round(float(np.mean(v)), 4), t=round(float(np.mean(v) / np.std(v, ddof=1) * len(v) ** .5), 2)) for k, v in o.items()}


def eval25(day_tr, days, a, z, mode):
    """Builder 25K: every session of the period is a start; up to 80 sessions. eval = +1500; payout = funded, 1350 with best day <= 50%."""
    R = dict(ok=0, fail=0, open=0, days=[]); idx = [i for i, d in enumerate(days) if a <= d <= z]
    for s in idx:
        eq = hi = 0.; floor = -1000.; best = 0.; res = "open"
        end = min(s + 80, len(days))
        for k in range(s, end):
            dp = 0.
            for u, w in day_tr.get(days[k], ()):
                if dp <= -600: break
                u = max(u, -600 - dp)
                if eq + dp + max(-w, -600 - dp) <= floor or eq + dp + u <= floor: res = "fail"; break
                dp += u
            if res == "fail": break
            eq += dp; best = max(best, dp); hi = max(hi, eq); floor = min(100., max(floor, hi - 1000))
            if (mode == "eval" and eq >= 1500) or (mode == "pay" and eq >= 1350 and best <= .5 * eq): res = "ok"; R["days"].append(k - s + 1); break
        R[res] += 1
    n = len(idx); return dict(starts=n, pass_pct=round(100 * R["ok"] / n), fail_pct=round(100 * R["fail"] / n), open_pct=round(100 * R["open"] / n), median_sessions=float(np.median(R["days"])) if R["days"] else None)


def part_f(nq, es, days):
    o = {}
    for nm, rn, re in (("F0 NQ $250", 250, 0), ("F1 NQ $125 + ES $125", 125, 125), ("F2 NQ $250 + ES $250", 250, 250)):
        L = [(t["entry_t"], t["day"], sized(t, "NQ", rn) * t["usd"], sized(t, "NQ", rn) * t["w"] * 2) for t in nq if t["day"] >= "2025-04-14"]
        L += [(t["entry_t"], t["day"], sized(t, "ES", re) * t["usd"], sized(t, "ES", re) * t["w"] * 5) for t in es]
        D = {}
        for _, d, u, w in sorted(L):
            if u or w: D.setdefault(d, []).append((u, w))
        r = {}
        for p in ("P1", "P2", "P3", "P4", "ES era"):
            a, z = PER[p]; x = np.array([sum(u for u, _ in D.get(d, ())) for d in days if a <= d <= z])
            r[p] = dict(net=round(x.sum()), month=round(x.sum() / months(p)), dd=round(dd(x)), net_dd=round(x.sum() / max(dd(x), 1), 2), worst_day=round(x.min()), eval=eval25(D, days, a, z, "eval"), pay=eval25(D, days, a, z, "pay"))
        a, z = PER["P3"][0], PER["P4"][1]; x = np.array([sum(u for u, _ in D.get(d, ())) for d in days if a <= d <= z]); r["P3+P4"] = dict(net=round(x.sum()), dd=round(dd(x)), net_dd=round(x.sum() / max(dd(x), 1), 2))
        o[nm] = r
    s = lambda T, sym: pd.Series({d: 0. for d in days}).add(pd.Series([t["usd"] * sized(t, sym, 250) for t in T], [t["day"] for t in T]).groupby(level=0).sum(), fill_value=0)
    a, b = s([t for t in nq if t["day"] >= "2025-04-14"], "NQ"), s(es, "ES"); wk = lambda q: q.groupby(pd.to_datetime(q.index).strftime("%G-%V")).sum()
    o["corr"] = {p: dict(daily=round(float(a[(a.index >= PER[p][0]) & (a.index <= PER[p][1])].corr(b)), 2), weekly=round(float(wk(a[(a.index >= PER[p][0]) & (a.index <= PER[p][1])]).corr(wk(b[(b.index >= PER[p][0]) & (b.index <= PER[p][1])]))), 2)) for p in ("P1", "P2", "P3", "P4", "ES era")}
    return o


def main(S):
    J = lambda f: json.load(open(os.path.join(S, f))); rng = np.random.default_rng(26)
    nqG, e28, e18, ln, le = J("nq.json"), J("es28.json"), J("es18.json"), J("litnq.json")["LIT"], J("lites.json")["LIT"]
    NQ, ES = Mkt("NQ"), Mkt("ES"); R = {"periods": PER}; own_ = {}; straddle = {}
    for nm, G, sym, l in (("NQ", nqG, "NQ", ln), ("ES", e28, "ES", le), ("ES18", e18, "ES", None)):
        M = NQ if sym == "NQ" else ES; o = {}
        for m in MEM + (("LIT",) if l else ()):
            raw = G[m] if m != "LIT" else l; keep = [t for t in raw if not M.straddles(t["entry_t"], t["exit_t"])]
            straddle[f"{nm} {m}"] = len(raw) - len(keep); o[m] = keep
        o["ATLAS"] = book([dict(t, mem=m) for m in MEM for t in o[m]]); own_[nm] = o
    R["straddle_dropped"] = straddle; R["kinds"] = {m: pd.Series([t["exit_kind"] for t in own_["ES"][m]]).value_counts().to_dict() for m in MEM + ("LIT",)}
    sy = lambda nm: nm[:2]
    R["A"] = {nm: {m: score(own(T, sy(nm)), sy(nm)) for m, T in o.items()} for nm, o in own_.items()}
    R["A_stress"] = {nm: {m: score(own(T, sy(nm), 1), sy(nm)) for m, T in o.items()} for nm, o in own_.items()}
    R["B"] = {m: part_b(own(own_["NQ"][m], "NQ"), own(own_["ES"][m], "ES"), "gross_r", rng) for m in ("ATLAS",) + MEM + ("LIT",)}
    C, sw = {}, {}
    for m in MEM + ("ATLAS", "LIT"):
        dl = 300 if m == "LIT" else 0
        for nm, a, b, s in (("C1 NQ->NQ", NQ, NQ, "NQ"), ("C2 NQ->ES", NQ, ES, "NQ"), ("C3 ES->ES", ES, ES, "ES"), ("C4 ES->NQ", ES, NQ, "ES")):
            T, lost = swap(own_[s][m], a, b, dl); sw[nm, m] = T
            C[f"{nm} {m}"] = dict(score=score(T, b.sym), gross_90=rngs(boot_mean(T, "gross_r", rng)), drift=drift(own_[s][m], a, b, dl), **lost)
    R["C"] = C
    # D: ES signals on MNQ, only what the NQ book does not already have
    nb = own_["NQ"]["ATLAS"]
    def new(t): return not any(n["dir"] == t["dir"] and 0 <= t["entry_t"] - n["entry_t"] <= 3600 or n["entry_t"] <= t["entry_t"] < n["exit_t"] for n in nb if n["day"] == t["day"])
    src = [t for t in own_["ES"]["ATLAS"] if new(t)]; T, lost = swap(src, ES, NQ); Ts, _ = swap(src, ES, NQ, 0, 1)
    from tools.quant import harness as H
    H.END = "2026-12-23"
    sig = pd.DataFrame({"time": [t["entry_t"] for t in T], "side": [t["dir"] for t in T], "stop_pts": [t["sd"] for t in T], "target_pts": [t["td"] for t in T]})
    hs = H.simulate(sig, "NQ", eod_mod=955); dly = H.daily(hs, start="2025-04-14", end="2026-12-23")
    s2 = sig.assign(stop=[NQ.o[NQ.pos[t["entry_t"]]] - t["dir"] * t["sd"] for t in T], target=[NQ.o[NQ.pos[t["entry_t"]]] + t["dir"] * t["td"] for t in T]).drop(columns=["stop_pts", "target_pts"])
    R["D"] = dict(score=score(T, "NQ"), stress=score(Ts, "NQ"), dsr=H.deflated_sharpe(dly, 34), placebo={q: H.placebo(s2, "NQ", 200, q, sim_kw={"eod_mod": 955}) for q in ("direction", "time")},
                  check_harness_vs_own=[round(float(hs.usd.sum()), 2), round(sum(t["usd"] for t in T), 2)], **lost)
    # E: ES agreement known at entry
    es_all = sorted((t for m in MEM for t in own_["ES"][m]), key=lambda t: t["entry_t"]); et = np.array([t["entry_t"] for t in es_all]); E = {}
    def last(t):
        i = np.searchsorted(et, t["entry_t"], side="right"); j = np.searchsorted(et, t["entry_t"] - 3600); return es_all[j:i]
    era = [t for t in nb if t["day"] >= "2025-04-14"]
    for nm, f in (("all", lambda t: True), ("E1 ES agrees", lambda t: any(e["dir"] == t["dir"] for e in last(t))), ("not E1", lambda t: not any(e["dir"] == t["dir"] for e in last(t))),
                  ("E2 skip if ES last opposite", lambda t: not (last(t) and last(t)[-1]["dir"] != t["dir"]))): E[nm] = score(own([t for t in era if f(t)], "NQ"), "NQ")
    R["E"] = E
    days = sorted(d for d in set(NQ.day) if PER["ES era"][0] <= d <= PER["ES era"][1]); R["F"] = part_f(own(nb, "NQ"), own(own_["ES"]["ATLAS"], "ES"), days)
    json.dump(R, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float); return R


if __name__ == "__main__": main(sys.argv[1])
