"""s-lit parts A, B, C, E (PREREG.md). Read-only on engine/.   python -X utf8 research/wave26/s-lit/study.py  -> results.json (about 1 min)"""
from __future__ import annotations
import collections, json, os, sys
from multiprocessing import Pool
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "research", "foundry", "s-litfilters")); os.chdir(REPO)
import run as R  # noqa: E402  (the s-litfilters base: same replay, same costs)
from engine import lit  # noqa: E402
from engine.analytics import PLANS, simulate_eval  # noqa: E402
M, C, LIVE, ALL, SPANS = R._M, R._C, R.LIVE, R.ALL, R.SPANS
TICK = lit.TICK
MAJOR = ("asia", "london", "pd", "pw", "pm")


def span(d):
    return next((s for s, (a, b) in SPANS.items() if a <= d <= b), None)


def pct_rank(hist, x, n=252, need=120):
    h = [v for v in hist[-n:] if v == v]
    return float(np.mean(np.array(h) < x)) if len(h) >= need and x == x else np.nan


def key(z):
    return (z["day"], int(z["i"]), int(z["dir"]))


def follow(z, r=1.0):
    """+1 if +r R came before the stop (5m, stop first), else 0; and the epoch second the answer was known."""
    d, e0 = z["dir"], z["entry_i"]
    ent, stop = z["entry_d"], z["ext_d"] - TICK
    if ent <= stop:
        return None
    _, s, e = M.days[int(M.day_of[e0])]
    for k in range(e0, e):
        lo, hi = (M.l[k], M.h[k]) if d == 1 else (-M.h[k], -M.l[k])
        t = int(M.t[k]) + 300
        if 955 <= M.mod[k] < 1080:
            return 0, t
        if lo <= stop:
            return 0, t
        if hi >= ent + r * (ent - stop):
            return 1, t
    return 0, int(M.t[e - 1]) + 300


def day_features():
    vx = pd.read_csv("data/VXN_1d.csv"); vd, vv = vx["date"].to_numpy(), vx["close"].to_numpy(float)
    rows, F = [], {}
    H = collections.defaultdict(list)
    for day, s, e in M.days:
        day = str(day)
        o, h, l, c, mod = M.o[s:e], M.h[s:e], M.l[s:e], M.c[s:e], M.mod[s:e]
        f = {}
        i = int(np.searchsorted(vd, day)) - 1
        f["d1"] = float(np.mean(vv[max(0, i - 251):i + 1] < vv[i])) if i >= 120 else np.nan
        if len(rows) >= 21:
            rg = np.array([r["rng"] for r in rows[-20:]]); p = rows[-1]
            v = {"d2": rg[-5:].mean() / rg.mean(), "d3": np.mean([r["rng"] / r["c"] for r in rows[-20:]]), "d4": abs(p["c"] - p["o"]) / p["rng"]}
            f["pd_dir"] = int(np.sign(p["c"] - p["o"])); f["tr_dir"] = int(np.sign(p["c"] - rows[-21]["c"])); f["r20"] = float(rg.mean())
        else:
            v = {}
        on = (mod >= 1080) | (mod < 120)
        onr = float(h[on].max() - l[on].min()) if on.sum() > 40 else np.nan
        if len(H["on"]) >= 20 and onr == onr:
            v["d7"] = onr / np.nanmean(H["on"][-20:])
        for k in ("d2", "d3", "d4", "d7"):
            x = float(v.get(k, np.nan)); f[k] = pct_rank(H[k], x); H[k].append(x)
        H["on"].append(onr)
        f["dow"] = (pd.Timestamp(day)).dayofweek
        F[day] = f
        if len(h) > 200 and h.max() > l.min():
            rows.append({"o": float(o[0]), "c": float(c[-1]), "rng": float(h.max() - l.min())})
    return F


def setup_features(D):
    raw = [z for z in C if any(a <= z["mod"] < b for a, b in LIVE["window"])]
    val = {key(z) for z in raw if lit.setup_ok(z, LIVE, None) and not lit.monday_block(M, z)}
    fin = sorted([(o[1], o[0], key(z) in val) for z in raw if (o := follow(z)) is not None])
    ta = np.array([x[0] for x in fin]); ya = np.array([x[1] for x in fin], float)
    tf = np.array([x[0] for x in fin if x[2]]); yf = np.array([x[1] for x in fin if x[2]], float)
    H, out, seen = collections.defaultdict(list), {}, set()
    for z in sorted((z for z in raw if key(z) in val), key=lambda z: z["entry_t"]):
        d = D[z["day"]]; t0 = int(z["entry_t"])
        ep = min(float(z["ref_d"]), z["trig_c"]); risk = ep - (z["ext_d"] - LIVE["stop_buf"])
        if not (LIVE["min_stop"] <= risk <= LIVE["max_stop"]):
            continue
        tv = lit.targets_x(M, z, LIVE).get("vix", [])
        tr = min(((x + z["entry_d"] - ep) / risk for x in tv), default=np.nan)
        if not tr >= LIVE["min_rr"]:
            continue
        na, nf = int(np.searchsorted(ta, t0, "right")), int(np.searchsorted(tf, t0, "right"))
        raw_v = {"d9": ya[na - 40:na].mean() if na >= 40 else np.nan, "d10": yf[nf - 20:nf].mean() if nf >= 20 else np.nan,
                 "s2": risk / z["atr"], "s3": risk / d.get("r20", np.nan), "s4": tr}
        f = dict(d)
        for k, x in raw_v.items():
            f[k] = pct_rank(H[k], x); H[k].append(float(x))
        f.update(raw=raw_v, mod=z["mod"], dir=z["dir"], risk=risk, first=z["day"] not in seen,
                 major=any(n.rsplit("_", 1)[0].startswith(MAJOR) for n in z["swept"]))
        seen.add(z["day"]); out[key(z)] = f
    return out


def terc(k, hi):
    return (lambda f: f.get(k, np.nan) > 2 / 3) if hi else (lambda f: f.get(k, np.nan) < 1 / 3)


NAMES = {"d1": "VXN level", "d2": "week range vs month", "d3": "20-day range %", "d4": "prior day trendiness", "d7": "overnight range",
         "d9": "follow-through, all setups", "d10": "follow-through, valid setups", "s2": "stop size in ATR", "s3": "stop size vs daily range", "s4": "target distance R"}
RULES = {}
for _k, _n in NAMES.items():
    RULES[_k + "_T"] = (f"skip {_n}: top third", terc(_k, True)); RULES[_k + "_B"] = (f"skip {_n}: bottom third", terc(_k, False))
RULES["d5_with"] = ("skip setups with yesterday's direction", lambda f: f.get("pd_dir", 0) == f["dir"])
RULES["d5_against"] = ("skip setups against yesterday's direction", lambda f: f.get("pd_dir", 0) == -f["dir"])
RULES["d6_with"] = ("skip setups with the 20-day trend", lambda f: f.get("tr_dir", 0) == f["dir"])
RULES["d6_against"] = ("skip setups against the 20-day trend", lambda f: f.get("tr_dir", 0) == -f["dir"])
for _i, _n in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri")):
    RULES["d8_" + _n] = (f"skip {_n}", lambda f, i=_i: f["dow"] == i)
RULES["s1_0205"] = ("only 02:00-05:00", lambda f: not 120 <= f["mod"] < 300)
RULES["s1_0208"] = ("only 02:00-08:00", lambda f: not 120 <= f["mod"] < 480)
RULES["s1_0508"] = ("only 05:00-08:00", lambda f: not 300 <= f["mod"] < 480)
RULES["s1_no02"] = ("skip 02:00-03:00", lambda f: 120 <= f["mod"] < 180)
RULES["s5"] = ("only the day's first valid setup", lambda f: not f["first"])
RULES["s6"] = ("skip when no major level was swept", lambda f: not f["major"])
RULES["s7_long"] = ("longs only", lambda f: f["dir"] == -1); RULES["s7_short"] = ("shorts only", lambda f: f["dir"] == 1)


def week(d):
    y, w, _ = pd.Timestamp(str(d)).isocalendar(); return f"{y}-{w:02d}"


def summ(days, pnl, sp):
    a, b = SPANS[sp]; ix = [i for i, d in enumerate(days) if a <= d <= b]
    p = np.array([pnl[i] for i in ix]); wk = collections.defaultdict(float)
    for i in ix:
        wk[week(days[i])] += pnl[i]
    w = np.array(list(wk.values())) if wk else np.zeros(1); eq = np.r_[0, np.cumsum(p)]; gl = -p[p < 0].sum()
    ns = sum(a <= d <= b for d in ALL)
    return {"n": len(p), "net": round(float(p.sum())), "pf": round(float(p[p > 0].sum() / gl), 2) if gl else None, "month": round(float(p.sum()) / ns * 21),
            "dd": round(float((eq - np.maximum.accumulate(eq)).min())), "badweeks": int((w < 0).sum()), "badsum": round(float(w[w < 0].sum())),
            "worst_week": round(float(w.min())), "per_week": round(len(p) / ns * 5, 2)}


def judge(s, L):
    k80 = all(s[h]["net"] >= 0.8 * L[h]["net"] for h in ("H1", "H2"))
    bad = all(s[h]["badsum"] >= L[h]["badsum"] * 2 / 3 for h in ("H1", "H2"))
    fr = s["FRESH"]["net"] >= L["FRESH"]["net"] * 2 / 3; ref = s["REF"]["net"] > L["REF"]["net"]
    adopt = all(s[h]["net"] > L[h]["net"] and (s[h]["pf"] or 0) > L[h]["pf"] for h in ("H1", "H2"))
    return {"keep80": k80, "badcut": bad, "fresh": fr, "ref": ref, "verdict": "YES" if k80 and bad and fr and ref else "CLOSE" if k80 and bad else "NO", "lit_rule": adopt}


def job(a):
    nm, P = a
    T = R.costed(R.F.run({**LIVE, **P}, sessions=ALL))
    return nm, [(t["day"], int(t["i"]), int(t["dir"]), float(t["pnl"]), float(t["r"]), t["exit"], float(t["risk_pts"]), float(t["mfe"]), float(t["low"]), int(t["qty"]), int(t["entry_t"])) for t in T]


def evals(T, sp):
    """50K eval from every start day; then a funded 50K from $0 to the first payout line ($2,600; floor -2,000 trailing to +100)."""
    a, b = SPANS[sp]; ss = [d for d in ALL if a <= d <= b]; pl, lo = collections.defaultdict(float), {}
    for t in T:
        pl[t[0]] += t[3]; lo[t[0]] = min(t[8], t[3], 0)
    pn, ln = [pl.get(d, 0.) for d in ss], [lo.get(d, 0.) for d in ss]; out = {}
    f50 = {**PLANS["builder_50k"], "target": 2600}
    for nm, plan in (("eval", PLANS["builder_50k"]), ("payout", f50)):
        r = [simulate_eval(pn[i:i + 60], plan, ln[i:i + 60]) for i in range(max(1, len(ss) - 59))]
        ps = [x["days"] for x in r if x["result"] == "PASS"]
        out[nm] = {"starts": len(r), "pass": round(100 * len(ps) / len(r), 1), "fail": round(100 * np.mean([x["result"] == "FAIL" for x in r]), 1), "days": float(np.median(ps)) if ps else None}
    return out


def table(T, FZ, cut):
    g = collections.OrderedDict()
    for sp in SPANS:
        b = collections.defaultdict(list)
        for t in T:
            if span(t[0]) == sp and (t[0], t[1], t[2]) in FZ:
                b[cut(FZ[(t[0], t[1], t[2])])].append(t)
        g[sp] = {str(k): {"n": len(v), "win": round(100 * float(np.mean([x[3] > 0 for x in v]))), "r": round(float(np.mean([x[4] for x in v])), 2), "net": round(sum(x[3] for x in v))} for k, v in sorted(b.items(), key=lambda q: str(q[0]))}
    return g


def tl(k):
    return lambda f: "?" if f.get(k, np.nan) != f.get(k, np.nan) else ("1 low", "2 mid", "3 high")[min(2, int(f[k] * 3))]


def main():
    D = day_features(); FZ = setup_features(D)
    miss = 0
    jobs = [("LIVE", {}), ("5M", {"tf": "5m"})] + [(n, {"skip_keys": [list(k) for k, f in FZ.items() if fn(f)]}) for n, (_, fn) in RULES.items()]
    with Pool(3) as p:
        res = dict(p.imap_unordered(job, jobs))
    L, L5 = res["LIVE"], res["5M"]
    miss = sum((t[0], t[1], t[2]) not in FZ for t in L)
    S = {n: {sp: summ([t[0] for t in T], [t[3] for t in T], sp) for sp in SPANS} for n, T in res.items()}
    out = {"variants": len(RULES), "live": S["LIVE"], "live_5m": S["5M"], "trades_without_features": miss, "rules": {}}
    for n, (txt, _) in RULES.items():
        out["rules"][n] = {"rule": txt, **judge(S[n], S["LIVE"]), "stats": S[n],
                           "kept": {h: round(100 * S[n][h]["net"] / S["LIVE"][h]["net"]) for h in ("H1", "H2")}}
    # ---- chance test: rotate all skip patterns together inside each period
    days = np.array([t[0] for t in L]); pnl = np.array([t[3] for t in L]); sp_of = np.array([span(d) for d in days])
    SK = np.array([[bool(RULES[n][1](FZ[(t[0], t[1], t[2])])) if (t[0], t[1], t[2]) in FZ else False for t in L] for n in RULES])
    wk = {s: pd.factorize(np.array([week(d) for d in days[sp_of == s]]))[0] for s in SPANS}
    def score(shift):
        A = {}
        for s in SPANS:
            m = sp_of == s; p = pnl[m]; k = ~np.roll(SK[:, m], shift[s], axis=1); q = k * p
            W = np.zeros((len(q), wk[s].max() + 1)); np.add.at(W.T, wk[s], q.T)
            A[s] = (q.sum(1), np.where(W < 0, W, 0).sum(1))
        return A
    z0 = {s: 0 for s in SPANS}; base = {}
    for s in SPANS:
        w = np.zeros(wk[s].max() + 1); np.add.at(w, wk[s], pnl[sp_of == s]); base[s] = (pnl[sp_of == s].sum(), w[w < 0].sum())
    def flags(A):
        close = np.all([(A[h][0] >= .8 * base[h][0]) & (A[h][1] >= base[h][1] * 2 / 3) for h in ("H1", "H2")], 0)
        return close, close & (A["FRESH"][0] >= base["FRESH"][0] * 2 / 3) & (A["REF"][0] > base["REF"][0])
    c0, y0 = flags(score(z0)); rng = np.random.default_rng(26); N = 5000; cc, yy, kept = [], [], []
    for _ in range(N):
        A = score({s: int(rng.integers(1, (sp_of == s).sum())) for s in SPANS}); c, y = flags(A)
        cc.append(c.sum()); yy.append(y.sum()); kept.append(np.minimum(A["H1"][0] / base["H1"][0], A["H2"][0] / base["H2"][0]))
    kept = np.array(kept); names = list(RULES); share = SK[:, (sp_of == "H1") | (sp_of == "H2")].mean(1)
    out["chance"] = {"draws": N, "static_close": [names[i] for i in np.flatnonzero(c0)], "static_yes": [names[i] for i in np.flatnonzero(y0)],
                     "p_any_close": round(float(np.mean(np.array(cc) > 0)), 3), "p_any_yes": round(float(np.mean(np.array(yy) > 0)), 3), "mean_close_by_luck": round(float(np.mean(cc)), 2)}
    third = (share > .25) & (share < .42)
    out["power"] = {"rules_skipping_about_a_third": int(third.sum()), "worse_half_kept_pct_by_luck_p5_p50_p95": [round(100 * float(x)) for x in np.percentile(kept[:, third], [5, 50, 95])] if third.any() else None}
    # ---- concentration, bootstrap
    out["concentration"] = {}
    for nm, sel in (("H1", ("H1",)), ("H2", ("H2",)), ("2026 to Oct 16", ("H1", "H2")), ("2026 all", ("H1", "H2", "FRESH"))):
        p = np.sort(pnl[np.isin(sp_of, sel)])[::-1]
        out["concentration"][nm] = {"n": len(p), "net": round(p.sum()), **{f"best{k}_pct": round(100 * p[:k].sum() / p.sum()) for k in (5, 10, 15)}, "trades_for_80pct_of_net": int(np.argmax(np.cumsum(p) >= .8 * p.sum()) + 1)}
    out["bootstrap_month"] = {}
    for nm, sel in (("H1", ("H1",)), ("H2", ("H2",)), ("FRESH", ("FRESH",)), ("REF 5m", ("REF",)), ("2026 all", ("H1", "H2", "FRESH"))):
        w = collections.OrderedDict((week(d), 0.) for d in ALL if span(d) in sel)
        for d, x in zip(days, pnl):
            if span(d) in sel: w[week(d)] += x
        v = np.array(list(w.values())); b = 4; n = len(v); st = rng.integers(0, n, (10000, n // b + 1))
        bs = np.array([v[(s[:, None] + np.arange(b)) % n].ravel()[:n].mean() for s in st]) * 4.2
        out["bootstrap_month"][nm] = {"mean": round(v.mean() * 4.2), "p5": round(np.percentile(bs, 5)), "p95": round(np.percentile(bs, 95)), "p_le_0": round(float((bs <= 0).mean()), 3)}
    # ---- map
    cuts = {"session": lambda f: "02-05" if f["mod"] < 300 else "05-08" if f["mod"] < 480 else "08-09:30" if f["mod"] < 570 else "09:30-15:30",
            "stop points": lambda f: "1 under 25" if f["risk"] < 25 else "2 25-40" if f["risk"] < 40 else "3 40-60" if f["risk"] < 60 else "4 60-80",
            "stop in ATR": tl("s2"), "direction": lambda f: "long" if f["dir"] == 1 else "short", "weekday": lambda f: "1Mon 2Tue 3Wed 4Thu 5Fri".split()[f["dow"]],
            "VXN level": tl("d1"), "20-day range": tl("d3"), "prior day trendiness": tl("d4"), "follow-through meter": tl("d9")}
    out["map_live"] = {k: table(L, FZ, c) for k, c in cuts.items()}; out["map_5m"] = {k: table(L5, FZ, c) for k, c in cuts.items()}
    out["years_5m"] = {y: {"n": len(v), "r": round(float(np.mean([t[4] for t in v])), 2), "net": round(sum(t[3] for t in v))} for y in map(str, range(2021, 2027)) if (v := [t for t in L5 if t[0][:4] == y])}
    out["evals"] = {n: {sp: evals(res[n], sp) for sp in SPANS if sp != "FRESH"} for n in ["LIVE"] + [n for n in RULES if out["rules"][n]["verdict"] != "NO"]}
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x))
    return out


if __name__ == "__main__":
    o = main()
    print("missing", o["trades_without_features"], o["variants"], o["live"], o["live_5m"], sep="\n")
    for n, r in o["rules"].items():
        s = r["stats"]; print(f"{n:11s} {r['verdict']:5s} lit={int(r['lit_rule'])} kept {r['kept']['H1']:4d}/{r['kept']['H2']:4d}% " + " ".join(f"{sp}:{s[sp]['n']}/{s[sp]['net']}/{s[sp]['badsum']}" for sp in s), r["rule"])
    for k in ("chance", "power", "concentration", "bootstrap_month", "years_5m", "evals"):
        print(k, json.dumps(o[k], default=str))
