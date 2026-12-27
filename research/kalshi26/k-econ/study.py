#!/usr/bin/env python3
"""k-econ: the test in PREREG.md. Offline, about a minute.   python research/kalshi26/k-econ/study.py  -> results.json, bets.json"""
import calendar, collections, datetime as dt, glob, gzip, json, math, os, re, statistics as st, sys
from zoneinfo import ZoneInfo
import numpy as np
sys.path.insert(0, os.environ.get("KSHARE", "/home/user/kshare"))
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "data"); K3 = os.path.join(HERE, "..", "..", "kalshi_edge_K3", "data")
NY = ZoneInfo("America/New_York"); MON = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
FAM = {"KXCPI": "cpi_mm", "KXCPICORE": "core_mm", "KXCPIYOY": "cpi_yy", "KXCPICOREYOY": "core_yy", "KXPCECORE": "corepce_mm", "KXGDP": "gdp"}
CHECK, NEW = "2026-01-01", "2026-11-14"
MAXSPREAD = .06
LEAD, FROZEN = "S 72h middle no", "2026-12-27"      # best of all variants, not passed: scored from here on, never changed


def fee(p):                                        # one contract, up to the next $0.0001 (the same rule as kx.fee)
    return math.ceil(.07 * p * (1 - p) * 1e4 - 1e-9) / 1e4


def strike(ticker):
    m = re.search(r"-T(-?[\d.]+)$", ticker); return float(m.group(1)) if m else None


def load():
    rows, seen = [], set()                         # a market that is in two files counts once: the file here first, then the older studies
    for f in sorted(glob.glob(os.path.join(DATA, "*.jsonl.gz"))) + sorted(glob.glob(os.path.join(K3, "econ_*.jsonl.gz"))) + [os.path.join(K3, "..", "..", "kalshi_edge_C", "data", "snap_KXGDP.jsonl.gz")]:
        old = "kalshi_edge_" in f
        for l in gzip.open(f, "rt"):
            r = json.loads(l)
            if r["t"] in seen: continue
            seen.add(r["t"])
            if old:
                r["s"] = os.path.basename(f)[5:-9]; r["q"] = {k: [v[0] / 100, v[1] / 100, v[2]] for k, v in r["q"].items()}
            if r["fs"] is None:
                r["fs"] = strike(r["t"]) if r["s"] != "KXFEDDECISION" else None
            r["ladder"] = r["st"] in ("greater", "greater_or_equal", None) and r["fs"] is not None and r["s"] != "KXFEDDECISION"
            r["yes"] = r["res"] == "yes"; r["day"] = str(dt.datetime.fromtimestamp(r["ct"], NY).date())
            rows.append(r)
    return rows


def quote(r, h):
    """(bid, ask) at h hours before the close, or None when nobody could sensibly trade it"""
    q = r["q"].get(str(h))
    if not q or q[0] <= 0 or q[1] >= 1 or q[1] - q[0] > MAXSPREAD + 1e-9 or q[1] <= q[0]: return None
    return q[0], q[1]


def known(vint, key, ts):
    """the last nowcast published by then: a value dated D counts from 18:00 New York on D"""
    t = dt.datetime.fromtimestamp(ts, NY); lim = str(t.date() if t.hour >= 18 else t.date() - dt.timedelta(days=1))
    e = vint.get(key)
    if not e: return None
    x = [v for v in e["d"] if v[0] <= lim]
    return x[-1] if x else None


def errors(vint, fam):
    """{12 or 72: (average miss, spread of the miss)} from years before Kalshi's first ladder"""
    out = {}
    for h, back in ((12, 0), (72, 2)):
        e = []
        for k, v in vint.items():
            if v["a"] is None or not v["d"]: continue
            if fam == "gdp":
                if not "2011" <= k[:4] <= "2019": continue
                rel = v["rel"]; lim = str(dt.date.fromisoformat(rel) - dt.timedelta(days=1 if h == 12 else 4)); x = [d for d in v["d"] if d[0] <= lim]
                if x: e.append(v["a"] - x[-1][1])
            elif k <= "2020-12" and len(v["d"]) > back: e.append(v["a"] - v["d"][-1 - back][1])
        out[h] = (st.mean(e), st.pstdev(e), len(e))
    return out


def month_key(r):
    fam = FAM[r["s"]]
    if fam == "gdp":
        d = dt.datetime.fromtimestamp(r["ct"], NY); q = (d.month - 1) // 3; return f"{d.year - (q == 0)}-Q{q or 4}"
    t = re.search(r"-(\d\d)([A-Z]{3})", r["e"]); return f"20{t.group(1)}-{MON.index(t.group(2)) + 1:02d}"


def cdf(x): return .5 * (1 + math.erf(x / math.sqrt(2)))
def logit(p): p = min(.995, max(.005, p)); return math.log(p / (1 - p))
def sig(x): return 1 / (1 + math.exp(-x))


def bet(r, side, h, why=None):
    b, a = quote(r, h); p = a if side == "yes" else 1 - b; won = r["yes"] == (side == "yes"); f = fee(p); m = (a + b) / 2
    return {"t": r["t"], "e": r["e"], "s": r["s"], "side": side, "ts": (r["ct"] // 3600 - h) * 3600, "p": round(p, 4), "fee": f, "won": won, "pnl": won - p - f, "day": r["day"], "mid": m if side == "yes" else 1 - m, **(why or {})}


def stat(B, seed=26):
    if not B: return {"n": 0}
    pnl, cost, day = np.array([b["pnl"] for b in B]), np.array([b["p"] + b["fee"] for b in B]), np.array([b["day"] for b in B])
    u, ix = np.unique(day, return_inverse=True); a, c = np.bincount(ix, pnl), np.bincount(ix, cost)
    k = np.random.default_rng(seed).integers(0, len(u), (10000, len(u))); e = a[k].sum(1) / c[k].sum(1); pt = a.sum() / c.sum()
    run = worst = 0
    for b in sorted(B, key=lambda b: b["ts"]): run = 0 if b["won"] else run + 1; worst = max(worst, run)
    return {"n": len(B), "days": len(u), "won": round(float(np.mean([b["won"] for b in B])), 3), "price": round(float(np.mean([b["p"] for b in B])), 3), "cents": round(100 * float(pnl.mean()), 2), "per$": round(float(pt), 4),
            "lo": round(float(np.percentile(e, 2.5)), 4), "hi": round(float(np.percentile(e, 97.5)), 4), "t": round(tstat(a, c), 2), "worst_run": worst}


def tstat(a, c):
    if len(a) < 5: return 0.0
    r = a.sum() / c.sum(); v = ((a - r * c) ** 2).sum() / c.sum() ** 2 * len(a) / (len(a) - 1)
    return float(r / math.sqrt(v)) if v > 0 else 0.0


def model_rows(rows, V):
    out = []
    for r in rows:
        fam = FAM.get(r["s"])
        if not fam or not r["ladder"]: continue
        key = month_key(r); err = V["_err"][fam]
        for h in (12, 72):
            q = quote(r, h)
            if not q: continue
            n = known(V[fam], key, (r["ct"] // 3600 - h) * 3600)
            if not n or (dt.date.fromisoformat(r["day"]) - dt.date.fromisoformat(n[0])).days > 45: continue
            pm = 1 - cdf((r["fs"] + .05 - n[1] - err[h][0]) / err[h][1])
            out.append({"r": r, "fam": fam, "h": h, "pm": pm, "mid": sum(q) / 2, "now": n})
    return out


def fit(past):
    """weight of the nowcast in the logit mix that explained earlier releases best"""
    x, m, y = np.array([logit(z["mid"]) for z in past]), np.array([logit(z["pm"]) for z in past]), np.array([z["r"]["yes"] for z in past], float)
    best = min((float(-(y * np.log(q) + (1 - y) * np.log(1 - q)).mean()), w) for w in np.arange(0, 1.01, .05) for q in [1 / (1 + np.exp(-(1 - w) * x - w * m))])
    return round(best[1], 2)


def side_if(r, h, p, need, why):
    b, a = quote(r, h)
    for side, cost, fair in (("yes", a, p), ("no", 1 - b, 1 - p)):
        if fair - cost - fee(cost) >= need: return [bet(r, side, h, {**why, "fair": round(fair, 3)})]
    return []


def variants(rows, V):
    out = collections.OrderedDict(); info = {}
    M = model_rows(rows, V)
    for fam in FAM.values():
        for h in (12, 72):
            X = sorted([z for z in M if z["fam"] == fam and z["h"] == h], key=lambda z: z["r"]["ct"]); raw, mix, w, rec = [], [], None, []
            for day in sorted({z["r"]["day"] for z in X}):
                past = [z for z in X if z["r"]["day"] < day]; w = fit(past) if len({z["r"]["day"] for z in past}) >= 12 else None
                for z in (z for z in X if z["r"]["day"] == day):
                    raw += side_if(z["r"], h, z["pm"], .05, {"now": z["now"]})
                    if w is not None:
                        p = sig((1 - w) * logit(z["mid"]) + w * logit(z["pm"])); mix += side_if(z["r"], h, p, .02, {"now": z["now"], "w": w}); rec.append((p, z["pm"], z["mid"], z["r"]["yes"], z["r"]["day"]))
            out[f"M {fam} {h}h raw"], out[f"M {fam} {h}h blend"] = raw, mix
            br = lambda i, S: round(float(np.mean([(s[i] - s[3]) ** 2 for s in S])), 4) if S else None
            allz = [(None, z["pm"], z["mid"], z["r"]["yes"]) for z in X]
            info[f"{fam} {h}h"] = {"strikes": len(X), "releases": len({z["r"]["day"] for z in X}), "last_weight": w, "brier_price": br(2, allz), "brier_nowcast": br(1, allz), "later_part": {"n": len(rec), "price": br(2, rec), "nowcast": br(1, rec), "mix": br(0, rec)}}
    for a, b in ((168, 72), (72, 12)):
        f, g = [], []
        for r in rows:
            x, y = quote(r, a), quote(r, b)
            if not x or not y or abs(sum(y) - sum(x)) / 2 < .05 - 1e-9: continue
            up = sum(y) > sum(x); f.append(bet(r, "yes" if up else "no", b)); g.append(bet(r, "no" if up else "yes", b))
        out[f"D follow {a}-{b}h"], out[f"D fade {a}-{b}h"] = f, g
    for a, b in ((168, 72), (72, 24)):
        B = []
        for r in rows:
            fam = FAM.get(r["s"])
            if not fam or not r["ladder"] or not quote(r, b): continue
            n = [known(V[fam], month_key(r), (r["ct"] // 3600 - h) * 3600) for h in (a, b)]
            if not all(n): continue
            miss, sd = V["_err"][fam][72][:2]; p, q = [1 - cdf((r["fs"] + .05 - x[1] - miss) / sd) for x in n]
            if abs(q - p) >= .10: B.append(bet(r, "yes" if q > p else "no", b, {"now": n[1], "was": n[0]}))
        out[f"N nowcast news {a}-{b}h"] = B
    ev = collections.defaultdict(list)
    for r in rows: ev[(r["s"], r["e"])].append(r)
    mid50 = lambda R, h: min((r for r in R if quote(r, h)), key=lambda r: (abs(sum(quote(r, h)) / 2 - .5), r["t"]), default=None)
    same, opp, prev = [], [], {}
    for (s, e), R in sorted(ev.items(), key=lambda x: x[1][0]["ct"]):
        if not R[0]["ladder"]: continue
        r = mid50(R, 12)
        if r is None: continue
        if s in prev: same.append(bet(r, "yes" if prev[s] else "no", 12)); opp.append(bet(r, "no" if prev[s] else "yes", 12))
        prev[s] = r["yes"]
    out["P same surprise"], out["P opposite surprise"] = same, opp
    for h in (12, 72):
        Q = [(r, *quote(r, h)) for r in rows if quote(r, h)]
        out[f"S {h}h sell <=10c"] = [bet(r, "no", h) for r, b, a in Q if b <= .10 + 1e-9] + [bet(r, "yes", h) for r, b, a in Q if 1 - a <= .10 + 1e-9]
        out[f"S {h}h buy 85-97c"] = [bet(r, "yes", h) for r, b, a in Q if .85 <= a <= .97] + [bet(r, "no", h) for r, b, a in Q if .85 <= 1 - b <= .97]
        C = [r for (s, e), R in ev.items() if R[0]["ladder"] for r in [mid50(R, h)] if r]
        out[f"S {h}h middle yes"], out[f"S {h}h middle no"] = [bet(r, "yes", h) for r in C], [bet(r, "no", h) for r in C]
    return out, info, M


def bar(Vs, runs=1000, seed=7):
    """95th percentile of the best t of ALL variants when every result is drawn from the market's own middle price (one draw a release)"""
    rng = np.random.default_rng(seed); E = sorted({b["e"] for B in Vs.values() for b in B}); pos = {e: i for i, e in enumerate(E)}; P = []
    for B in Vs.values():
        if len({b["day"] for b in B}) < 5: continue
        y = np.array([b["side"] == "yes" for b in B]); m = np.array([b["mid"] for b in B]); pyes = np.where(y, m, 1 - m); cost = np.array([b["p"] + b["fee"] for b in B]); u, ix = np.unique([b["day"] for b in B], return_inverse=True)
        P.append((np.array([pos[b["e"]] for b in B]), y, pyes, cost, ix, np.bincount(ix, cost)))
    best = []
    for _ in range(runs):
        U = rng.random(len(E)); best.append(max(tstat(np.bincount(ix, ((U[i] < p) == y) - c), C) for i, y, p, c, ix, C in P))
    return round(float(np.percentile(best, 95)), 2)


def shape(rows):
    """was the ladder wide enough? the ladder's own chance curve read at the strike pair the number landed in, and how far prices moved into the release"""
    ev = collections.defaultdict(list); out = {}
    for r in rows:
        if r["ladder"]: ev[(r["s"], r["e"])].append(r)
    for s in sorted({k[0] for k in ev}):
        z = []
        for (ss, e), R in ev.items():
            if ss != s: continue
            Q = sorted((r["fs"], sum(quote(r, 12)) / 2, r["yes"]) for r in R if quote(r, 12))
            if len(Q) < 3: continue
            below = [q for q in Q if q[2]]; above = [q for q in Q if not q[2]]          # yes = the number was above that strike
            hi = min((q[1] for q in below), default=1.0); lo = max((q[1] for q in above), default=0.0); z.append((1 - hi, 1 - lo))
        if len(z) >= 10:
            mid = [(a + b) / 2 for a, b in z]
            out[s] = {"releases": len(z), "in_the_middle_half": round(float(np.mean([.25 <= x <= .75 for x in mid])), 2), "outside_the_90pct_band": round(float(np.mean([b <= .05 or a >= .95 for a, b in z])), 3), "upper_half": round(float(np.mean([x > .5 for x in mid])), 2)}
    mv = {}
    for s in sorted({r["s"] for r in rows}):
        for a, b in ((168, 72), (72, 24), (24, 12), (12, 1)):
            x = [100 * abs(sum(quote(r, a)) - sum(quote(r, b))) / 2 for r in rows if r["s"] == s and quote(r, a) and quote(r, b) and .1 <= sum(quote(r, a)) / 2 <= .9]
            if len(x) >= 20: mv.setdefault(s, {})[f"{a}-{b}h"] = round(float(np.mean(x)), 1)
    return out, mv


def pooled(Vs, rows, V):
    """not new variants: all six ladders together, the same bets on the other side, and the nowcast of one release earlier in place of the right one"""
    P = lambda h, w: [b for k, B in Vs.items() if k.startswith("M ") and k.endswith(f" {h}h {w}") for b in B]; by = {r["t"]: r for r in rows}
    out = {f"nowcast {h}h {w}": {"all": stat(P(h, w)), "from_2026": stat([b for b in P(h, w) if b["day"] >= CHECK])} for h in (12, 72) for w in ("raw", "blend")}
    flip = []
    for b in P(12, "raw"):
        r = by[b["t"]]; side = "no" if b["side"] == "yes" else "yes"; flip.append(bet(r, side, 12))
    old = dict(V)
    for f in FAM.values():
        k = sorted(V[f]); old[f] = {b: {**V[f][b], "d": [[V[f][b]["d"][0][0], V[f][a]["d"][-1][1]]]} for a, b in zip(k, k[1:]) if V[f][a]["d"] and V[f][b]["d"]}
    wrong = [x for z in model_rows(rows, old) if z["h"] == 12 for x in side_if(z["r"], 12, z["pm"], .05, {})]
    out["placebo: other side, 12h raw"] = {"all": stat(flip)}; out["placebo: nowcast of the release before, 12h raw"] = {"all": stat(wrong)}
    return out


def main():
    rows = load(); V = json.load(gzip.open(os.path.join(DATA, "vintages.json.gz"))); V["_err"] = {f: errors(V[f], f) for f in FAM.values()}
    bad = [r["t"] for r in rows if r["ladder"] and r.get("ev") not in (None, "") for v in [re.sub(r"[%,$ ]", "", str(r["ev"]))] if re.fullmatch(r"-?[\d.]+", v) and ((float(v) >= r["fs"]) if r["st"] == "greater_or_equal" else (float(v) > r["fs"] + 1e-4)) != r["yes"]]
    Vs, info, M = variants(rows, V); lb = bar(Vs); tab = {}
    for k, B in Vs.items():
        a, c, n = [[b for b in B if lo <= b["day"] < hi] for lo, hi in (("0", CHECK), (CHECK, NEW), (NEW, "9"))]
        x = {"all": stat(B), "pick": stat(a), "check": stat(c), "new": stat(n), "check_new": stat(c + n)}
        x["pass"] = bool(a and c and x["pick"]["per$"] > 0 and x["check"]["per$"] > 0 and x["check_new"].get("lo", -1) > 0 and x["all"]["t"] > lb); tab[k] = x
    sh, mv = shape(rows)
    res = {"made": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "markets": len(rows), "releases": len({r["e"] for r in rows}), "first": min(r["day"] for r in rows), "last": max(r["day"] for r in rows), "value_and_result_disagree": bad,
           "variants": len(Vs), "luck_bar_t": lb, "passed": [k for k, x in tab.items() if x["pass"]], "lead": {"rule": LEAD, "all": tab[LEAD]["all"], "since_frozen": stat([b for b in Vs[LEAD] if b["day"] >= FROZEN]), "same_rule_12h": tab["S 12h middle no"]["all"]}, "pooled": pooled(Vs, rows, V), "nowcast_miss": {f: {h: [round(v, 4) for v in e] for h, e in V["_err"][f].items()} for f in FAM.values()}, "accuracy": info, "table": tab, "ladder_width_12h": sh, "average_move_cents": mv}
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    keep = [(k, b) for k, B in Vs.items() if k[0] in "MN" or k == LEAD for b in B]
    json.dump({"note": "every nowcast bet of the test and every bet of the best other rule (S 72h middle no), buy at the ask, hold to the end; day = New York release day", "bets": [{"rule": k, "ticker": b["t"], "side": b["side"], "time_utc": dt.datetime.fromtimestamp(b["ts"], dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "price": b["p"], "fee": b["fee"], "result": "won" if b["won"] else "lost", "day": b["day"], **({"nowcast": b["now"]} if "now" in b else {})} for k, b in sorted(keep, key=lambda x: -x[1]["ts"])[:1500]]}, open(os.path.join(HERE, "bets.json"), "w"), separators=(",", ":"))
    print({k: res[k] for k in ("markets", "releases", "first", "last", "variants", "luck_bar_t", "passed", "nowcast_miss")}, "disagree", len(bad), bad[:8])
    for k, x in tab.items(): print(f"{k:26}", *(f"{p}: {x[p].get('per$', 0):+.3f} n{x[p]['n']}" for p in ("all", "pick", "check", "new")), f"t {x['all'].get('t')} [{x['check_new'].get('lo')},{x['check_new'].get('hi')}]")
    for k, x in info.items(): print(k, x)
    for k, x in res["pooled"].items(): print(k, x)
    print(sh); print(mv)


if __name__ == "__main__": main()
