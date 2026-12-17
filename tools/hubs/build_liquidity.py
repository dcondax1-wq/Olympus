"""Liquidity hub (team "Market Brain", hub id `liquidity`): the market-maker's map for the next NQ session.

    python -X utf8 tools/hubs/build_liquidity.py                 -> tools/web_public/nq/hubs/liquidity.json (data up to now)
    python -X utf8 tools/hubs/build_liquidity.py --asof 2026-06-10T09:00 --out -   (print; ET wall time or epoch)
    from build_liquidity import build; build(asof=None) -> dict

Where resting liquidity and trapped inventory sit (volume profile, VWAPs, auction marks, stop pools from engine/dol_map.py) and,
per level, a walk-forward calibrated P(touched next session) and P(rejected on first touch). Method, labels and the no-look-ahead
timeline: tools/hubs/liq_core.py. Read-only: reads data/, writes only the hub JSON. Deterministic.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from datetime import datetime

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import liq_core as C  # noqa: E402

OUT = os.path.join(C.ROOT, "tools", "web_public", "nq", "hubs", "liquidity.json")
MAG_MIN = 0.25          # a "magnet" call must be at least this many ADR away (beyond noise)
PERIODS = (("2021-25", lambda d: d < "2026-01-01"), ("2026 Jan-Jun", lambda d: "2026-01-01" <= d < "2026-07-01"),
           ("2026 Jul-Nov", lambda d: d >= "2026-07-01"))


# ============================================================================================ asof
def parse_asof(asof):
    """None | epoch | 'YYYY-MM-DD[THH:MM]' (ET wall time; a bare date = 23:59 ET that day) -> epoch seconds or None."""
    if asof is None or asof == "":
        return None
    if isinstance(asof, (int, float, np.integer)):
        return int(asof)
    s = str(asof).strip()
    if s.isdigit():
        return int(s)
    ts = pd.Timestamp(s)
    if len(s) <= 10:
        ts = ts + pd.Timedelta(hours=23, minutes=59)
    if ts.tzinfo is None:
        ts = ts.tz_localize(C.NY)
    return int(ts.timestamp())


def et_iso(epoch):
    return pd.Timestamp(int(epoch), unit="s", tz="UTC").tz_convert(C.NY).strftime("%Y-%m-%dT%H:%M:%S%z")


def fmt(x):
    return f"{x:,.2f}".rstrip("0").rstrip(".")


def pct(x):
    return f"{round(100 * x)}%"


# ============================================================================================ pieces
def magnet(levels, key):
    c = [x for x in levels if x["dist_adr"] >= MAG_MIN and key in x]
    return max(c, key=lambda x: (x[key], -x["dist"])) if c else None


def magnet_score(rows):
    """Out-of-sample: per forecast session, the model's magnet (highest p_touch >= MAG_MIN ADR away) touched? vs the
    distance-only pick. -> dict per period."""
    by = {}
    for r in rows:
        if "p_touch" in r and r["touch"] is not None:
            by.setdefault(r["s"], []).append(r)
    res = {}
    for name, cond in (("all", lambda d: True),) + PERIODS:
        hit = tries = bh = bt = 0
        said = []
        for s, rs in by.items():
            if not cond(rs[0]["fday"]):
                continue
            m = magnet(rs, "p_touch")
            b = magnet(rs, "p_touch_base")
            if m:
                tries += 1
                hit += m["touch"]
                said.append(m["p_touch"])
            if b:
                bt += 1
                bh += b["touch"]
        res[name] = {"hits": hit, "tries": tries, "said": float(np.mean(said)) if said else None, "base_hits": bh, "base_tries": bt}
    return res


def kind_tests(rows):
    """Per level kind (out-of-sample rows): touch rate vs the distance-only expectation (magnet / repellent) and first-touch
    reject rate vs the distance-only expectation (wall / run-through). Holm over all 2 x kinds tests."""
    sc = [r for r in rows if "p_touch" in r and r["touch"] is not None]
    out = []
    for k in C.KINDS:
        v = [r for r in sc if r["kind"] == k]
        if len(v) < 150:
            continue
        y = np.array([r["touch"] for r in v], float)
        pb = np.array([r["p_touch_base"] for r in v])
        zt = float((y.sum() - pb.sum()) / math.sqrt(max((pb * (1 - pb)).sum(), 1e-9)))
        rj = [r for r in v if r["reject"] is not None]
        yr = np.array([r["reject"] for r in rj], float)
        pr = np.array([r["p_reject_base"] for r in rj])
        zr = float((yr.sum() - pr.sum()) / math.sqrt(max((pr * (1 - pr)).sum(), 1e-9))) if len(rj) >= 100 else 0.0
        out.append({"kind": k, "n": len(v), "touch": float(y.mean()), "touch_exp": float(pb.mean()), "zt": zt,
                    "n_rej": len(rj), "reject": float(yr.mean()) if len(rj) else None,
                    "reject_exp": float(pr.mean()) if len(rj) else None, "zr": zr})
    # Holm (two-sided normal p)
    tests = []
    for i, o in enumerate(out):
        tests.append((math.erfc(abs(o["zt"]) / math.sqrt(2)), i, "t"))
        if o["n_rej"] >= 100:
            tests.append((math.erfc(abs(o["zr"]) / math.sqrt(2)), i, "r"))
    tests.sort()
    m = len(tests)
    running = 0.0
    for j, (p, i, w) in enumerate(tests):
        running = max(running, min(1.0, (m - j) * p))
        out[i]["holm_" + w] = running
    for o in out:
        o.setdefault("holm_t", 1.0)
        o.setdefault("holm_r", 1.0)
    return out, m


def on_inventory(B, upto_s):
    """Overnight inventory: at 09:30 of session k, ON price vs prior RTH settle; did RTH trade back to the settle?
    Walk-forward bucket rates (past sessions only). Returns (rows, scorer)."""
    rows = []
    for k in range(21, upto_s + 1):
        if not B.complete[k]:
            continue
        r0 = B.rth(k - 1)
        r1 = B.rth(k)
        if len(r0) < 40 or len(r1) < 40:
            continue
        settle = B.c[r0[-1]]
        pre = r1[0] - 1
        if pre < B.s0[k]:
            continue
        on = B.c[pre]
        adr = B.adr(k - 1)
        g = (on - settle) / adr
        back = bool(B.l[r1].min() <= settle <= B.h[r1].max())
        rows.append({"s": k, "day": str(B.sday[k]), "gap": float(g), "back": back})
    return rows


GAP_B = (0.0, 0.1, 0.25, 0.5, 99.0)


def gap_bucket(g):
    a = abs(g)
    for i in range(len(GAP_B) - 1):
        if GAP_B[i] <= a < GAP_B[i + 1]:
            return i
    return len(GAP_B) - 2


def on_stats(rows):
    """Walk-forward: P(back to settle | gap bucket) from earlier days; Brier vs the earlier overall rate."""
    cnt = [[0, 0] for _ in GAP_B[:-1]]
    tot = [0, 0]
    bm = bb = 0.0
    n = 0
    for r in rows:
        b = gap_bucket(r["gap"])
        if tot[1] >= 250 and cnt[b][1] >= 20:
            pm = cnt[b][0] / cnt[b][1]
            pb = tot[0] / tot[1]
            bm += (pm - r["back"]) ** 2
            bb += (pb - r["back"]) ** 2
            n += 1
        cnt[b][0] += r["back"]
        cnt[b][1] += 1
        tot[0] += r["back"]
        tot[1] += 1
    return {"buckets": [{"gap_adr": f"{GAP_B[i]}-{GAP_B[i + 1] if GAP_B[i + 1] < 50 else 'up'}",
                         "p_back": (c[0] / c[1]) if c[1] else None, "n": c[1]} for i, c in enumerate(cnt)],
            "brier": bm / n if n else None, "brier_base": bb / n if n else None, "n_oos": n}


def ib_stats(B, upto_s, last=250):
    up = dn = both = none = 0
    rng = []
    for k in range(max(0, upto_s - last + 1), upto_s + 1):
        r = B.rth(k)
        if len(r) < 70:
            continue
        ib = r[B.mod[r] < 630]
        rest = r[B.mod[r] >= 630]
        if not len(ib) or not len(rest):
            continue
        H, L = B.h[ib].max(), B.l[ib].min()
        u, d = B.h[rest].max() > H, B.l[rest].min() < L
        both += u and d
        up += u and not d
        dn += d and not u
        none += not u and not d
        rng.append((H - L) / B.adr(k - 1))
    n = up + dn + both + none
    return {"n": n, "one_side": (up + dn) / n if n else None, "both": both / n if n else None, "none": none / n if n else None,
            "ib_adr_med": float(np.median(rng)) if rng else None}


# ============================================================================================ build
def _next_session_day(day):
    d = pd.Timestamp(day) + pd.Timedelta(days=1)
    while d.dayofweek >= 5:
        d += pd.Timedelta(days=1)
    return str(d.date())


def forecast(asof=None, B=None, walk=True):
    """Core: the forecast made at the end of the last COMPLETE session at/before asof, for the session after it.
    Returns a dict with the levels (with p_touch, p_reject, p_touch_base), the walk-forward rows and context."""
    T = parse_asof(asof)
    if B is None:
        B = C.Bars(C.load_bars(T), C.load_rolls(), asof=T)
    comp = np.flatnonzero(B.complete)
    s = int(comp[-1])
    rows, fc = C.dataset(B, upto=s)
    if s not in fc and fc:      # the last session has no full RTH day (PC off / data hole, 12-16): forecast from the last full one
        s = max(fc)
    if walk:
        C.walk_forward(rows)
    train = [r for r in rows if r["touch"] is not None and r["s"] < s]
    model = C.fit_models(train)
    f = fc[s]
    lv = [dict(x) for x in f["levels"]]
    C.score_rows(model, lv)
    for x in lv:
        x["name"] = C.NAMES[x["kind"]]
    # the session being forecast may be in progress (asof inside it): mark what it has already touched
    live = s + 1 < len(B.s0)
    if live:
        a, b = int(B.s0[s + 1]), int(B.s1[s + 1])
        hi, lo = float(B.h[a:b].max()), float(B.l[a:b].min())
        for x in lv:
            x["hit_so_far"] = bool(hi >= x["price"]) if x["side"] > 0 else bool(lo <= x["price"])
    return {"B": B, "s": s, "f": f, "levels": lv, "rows": rows, "model": model, "live": live,
            "fday": str(B.sday[s + 1]) if live else _next_session_day(B.sday[s]),
            "asof_t": int(B.t[-1] + 300)}


def merge_levels(lv, tol=2.0):
    """Merge levels within `tol` points (confluence): keep the highest p_touch row, join the names."""
    out = []
    for x in sorted(lv, key=lambda x: x["price"]):
        if out and x["price"] - out[-1]["price"] <= tol:
            o = out[-1]
            o["names"].append(x["name"])
            o["kinds"].append(x["kind"])
            if x["p_touch"] > o["p_touch"]:
                o.update({k: x[k] for k in ("price", "p_touch", "p_reject", "kind", "dist", "dist_adr", "side")})
            continue
        y = dict(x)
        y["names"], y["kinds"] = [x["name"]], [x["kind"]]
        out.append(y)
    return out


def build(asof=None, B=None):
    F = forecast(asof, B)
    B, s, f, rows = F["B"], F["s"], F["f"], F["rows"]
    p, adr = f["price"], f["adr"]
    lv = F["levels"]
    sc = [r for r in rows if "p_touch" in r and r["touch"] is not None]
    # ---- evidence
    per = {}
    for name, cond in (("all", lambda d: True),) + PERIODS:
        v = [r for r in sc if cond(r["fday"])]
        if not v:
            continue
        y = np.array([r["touch"] for r in v], float)
        rj = [r for r in v if r["reject"] is not None]
        yr = np.array([r["reject"] for r in rj], float)
        per[name] = {"n": len(v), "days": len(set(r["s"] for r in v)),
                     "brier": C.brier([r["p_touch"] for r in v], y), "brier_dist": C.brier([r["p_touch_base"] for r in v], y),
                     "brier_clim": float(y.mean() * (1 - y.mean())), "auc": C.auc([r["p_touch"] for r in v], y),
                     "auc_dist": C.auc([r["p_touch_base"] for r in v], y),
                     "n_rej": len(rj), "rej_rate": float(yr.mean()) if len(rj) else None,
                     "brier_rej": C.brier([r["p_reject"] for r in rj], yr) if len(rj) else None,
                     "brier_rej_dist": C.brier([r["p_reject_base"] for r in rj], yr) if len(rj) else None,
                     "auc_rej": C.auc([r["p_reject"] for r in rj], yr) if len(rj) else None}
    rel = C.reliability([r["p_touch"] for r in sc], [r["touch"] for r in sc]) if sc else []
    ms = magnet_score(rows)
    kt, n_tests = kind_tests(rows)
    onr = on_inventory(B, len(B.s0) - 1)
    ons = on_stats([r for r in onr if r["s"] <= s])
    ibs = ib_stats(B, s)
    # ---- today
    up = [x for x in lv if x["side"] > 0]
    dn = [x for x in lv if x["side"] < 0]
    mu, md = magnet(up, "p_touch"), magnet(dn, "p_touch")
    mag = magnet(lv, "p_touch")
    wall_u = min(up, key=lambda x: x["dist"]) if up else None
    wall_d = min(dn, key=lambda x: x["dist"]) if dn else None
    today = []
    if mag:
        lean = "UP" if mag["side"] > 0 else "DOWN"
        today.append({"k": "Draw", "v": f"{lean} to {fmt(mag['price'])} ({mag['name']}) {pct(mag['p_touch'])}",
                      "why": "most likely level at least a quarter of a day's range away (walk-forward model)"})
    for nm, m in (("Magnet above", mu), ("Magnet below", md)):
        if m:
            today.append({"k": nm, "v": f"{fmt(m['price'])} {m['name']} {pct(m['p_touch'])}",
                          "why": f"{fmt(m['dist'])} pts away; distance-only says {pct(m['p_touch_base'])}"})
    for nm, w in (("First level above", wall_u), ("First level below", wall_d)):
        if w:
            today.append({"k": nm, "v": f"{fmt(w['price'])} {w['name']}: touch {pct(w['p_touch'])}, rejects {pct(w['p_reject'])}",
                          "why": "reject = bounces 0.1 day-range before breaking 0.1 through; near a coin flip for every type"})
    vah = next((x["price"] for x in f["levels"] if x["kind"] == "D_VAH"), None)
    val = next((x["price"] for x in f["levels"] if x["kind"] == "D_VAL"), None)
    if vah is not None or val is not None:
        if vah is not None and p > vah:
            where = "above"
        elif val is not None and p < val:
            where = "below"
        else:
            where = "inside"
        today.append({"k": "Close vs value", "v": f"{fmt(p)} {where} prior-day value"
                      + (f" ({fmt(val)}-{fmt(vah)})" if vah is not None and val is not None else ""),
                      "why": "where the last session's volume agreed on price"})
    vx = f["vol"]["vx"]
    today.append({"k": "Expected range", "v": f"~{fmt(round(adr))} pts (20-day avg)"
                  + (f"; VXN implies ~{fmt(round(adr * math.exp(vx)))}" if vx else ""),
                  "why": "how far price can travel: the main driver of every touch probability"})
    on_now = [r for r in onr if r["s"] == s + 1]
    if F["live"] and on_now:
        g = on_now[0]["gap"]
        b = ons["buckets"][gap_bucket(g)]
        today.append({"k": "Overnight inventory", "v": f"{'LONG' if g > 0 else 'SHORT'} {abs(g):.2f} day-range vs settle; back to settle {pct(b['p_back'] or 0)}",
                      "why": f"RTH days with this gap traded back to the prior settle {pct(b['p_back'] or 0)} (n {b['n']})"})
    if F["live"]:
        hit = [x for x in lv if x.get("hit_so_far")]
        today.append({"k": "Hit so far", "v": f"{len(hit)} of {len(lv)} levels",
                      "why": "the session being forecast is in progress; the map is still the one made at the prior close"})
    if ibs["n"]:
        today.append({"k": "Initial balance", "v": f"breaks one side {pct(ibs['one_side'])}, both {pct(ibs['both'])}, none {pct(ibs['none'])}",
                      "why": f"last {ibs['n']} RTH days; IB is ~{ibs['ib_adr_med']:.2f} of the day's range"})
    # ---- stats
    a = per.get("all", {})
    stats = []
    if a:
        stats.append({"k": "Touch model, Brier (lower = better)", "v": f"{a['brier']:.3f} vs distance-only {a['brier_dist']:.3f} vs base rate {a['brier_clim']:.3f}", "n": a["n"]})
        stats.append({"k": "Touch model, AUC", "v": f"{a['auc']:.3f} vs distance-only {a['auc_dist']:.3f}", "n": a["n"]})
        for name, _ in PERIODS:
            q = per.get(name)
            if q:
                stats.append({"k": f"Touch Brier {name}", "v": f"{q['brier']:.4f} vs distance {q['brier_dist']:.4f}", "n": q["n"]})
        stats.append({"k": "First-touch reject rate (all levels)", "v": pct(a["rej_rate"]), "n": a["n_rej"]})
        stats.append({"k": "Reject model, Brier / AUC", "v": f"{a['brier_rej']:.4f} vs distance-only {a['brier_rej_dist']:.4f}; AUC {a['auc_rej']:.3f} (0.5 = coin)", "n": a["n_rej"]})
    for b in rel:
        stats.append({"k": f"Said {b['bucket']} touch", "v": f"hit {pct(b['hit'])}", "n": b["n"]})
    m = ms["all"]
    if m["tries"]:
        stats.append({"k": "Draw call reached", "v": f"{pct(m['hits'] / m['tries'])} (said {pct(m['said'])}); distance-only pick {pct(m['base_hits'] / max(1, m['base_tries']))}", "n": m["tries"]})
    sig = lambda o, w: o["holm_" + w] < 0.05  # noqa: E731
    mags = [o for o in kt if sig(o, "t") and o["zt"] > 0]
    reps = [o for o in kt if sig(o, "t") and o["zt"] < 0]
    walls = [o for o in kt if sig(o, "r") and o["zr"] > 0]
    runs = [o for o in kt if sig(o, "r") and o["zr"] < 0]

    def line(lst, key, exp):
        return ", ".join(f"{C.NAMES[o['kind']]} {pct(o[key])} vs {pct(o[exp])}" for o in lst) or "none"
    stats.append({"k": "Magnets (touched more than distance says)", "v": line(mags, "touch", "touch_exp"), "n": n_tests})
    stats.append({"k": "Repellents (touched less)", "v": line(reps, "touch", "touch_exp"), "n": n_tests})
    stats.append({"k": "Walls (reject more on first touch)", "v": line(walls, "reject", "reject_exp"), "n": n_tests})
    stats.append({"k": "Run-through (stops get run, price keeps going)", "v": line(runs, "reject", "reject_exp"), "n": n_tests})
    if ons["n_oos"]:
        bk = ons["buckets"]
        stats.append({"k": "Overnight gap vs settle: RTH back to settle", "v": "; ".join(f"gap {b['gap_adr']} ADR {pct(b['p_back'] or 0)}" for b in bk)
                      + f" (Brier {ons['brier']:.3f} vs {ons['brier_base']:.3f})", "n": ons["n_oos"]})
    # ---- ranked levels
    mlv = merge_levels(lv)
    ranked = sorted((x for x in mlv if x["p_touch"] >= 0.05), key=lambda x: -x["p_touch"])[:24]
    levels = []
    for x in ranked:
        o = {"price": x["price"], "name": " + ".join(dict.fromkeys(x["names"])), "kind": x["kind"],
             "family": C.FAMILY[x["kind"]], "side": "above" if x["side"] > 0 else "below", "dist": round(x["dist"], 2),
             "p_touch": round(x["p_touch"], 3), "p_reject": round(x["p_reject"], 3), "p_touch_dist_only": round(x["p_touch_base"], 3)}
        if "hit_so_far" in x:
            o["hit_so_far"] = x["hit_so_far"]
        levels.append(o)
    # ---- headline
    if mag:
        side_w = "higher" if mag["side"] > 0 else "lower"
        opp = md if mag["side"] > 0 else mu
        head = (f"Dealers lean {side_w}: {fmt(mag['price'])} ({mag['name']}) is the most likely visit at {pct(mag['p_touch'])}"
                + (f", {fmt(opp['price'])} the other way at {pct(opp['p_touch'])}" if opp else "")
                + f". Distance and volatility decide it, not the level type. No level reliably stops price: first touches reject about {pct(a.get('rej_rate') or 0.45)} of the time.")
    else:
        head = "No level far enough away to call a draw; expect a tight session."
    score = {"hits": m["hits"], "tries": m["tries"],
             "what": (f"Out of sample (walk-forward, monthly refit since {sc[0]['fday'][:7] if sc else '-'}): the named draw level was reached "
                      f"{m['hits']} of {m['tries']} sessions ({pct(m['hits'] / max(1, m['tries']))}; the model said {pct(m['said'] or 0)} on average). "
                      f"The distance-only pick was reached {pct(m['base_hits'] / max(1, m['base_tries']))}. Touch Brier {a.get('brier', 0):.3f} "
                      f"vs distance-only {a.get('brier_dist', 0):.3f} vs base rate {a.get('brier_clim', 0):.3f}.")}
    hub = {"id": "liquidity", "title": "Liquidity map: where dealers want price",
           "asof": et_iso(F["asof_t"]), "for_session": F["fday"], "price": p, "adr": round(adr, 2),
           "headline": head, "today": today, "stats": stats, "score": score, "levels": levels,
           "periods": {k: {kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in v.items()} for k, v in per.items()},
           "draw_score": ms,
           "kinds": [{"kind": o["kind"], "n": o["n"], "touch": round(o["touch"], 3), "touch_dist_only": round(o["touch_exp"], 3),
                      "reject": None if o["reject"] is None else round(o["reject"], 3),
                      "reject_dist_only": None if o["reject_exp"] is None else round(o["reject_exp"], 3),
                      "holm_touch": round(o["holm_t"], 4), "holm_reject": round(o["holm_r"], 4)} for o in kt],
           "src": "tools/hubs/build_liquidity.py",
           "method": ("Levels at the prior 17:00 ET close from NQ futures 5m bars (volume profile day/week/20-day, VWAP bands, anchored "
                      "VWAPs, IB, poor highs/lows, single prints, settle, engine/dol_map.py stop pools); logistic P(touch next session) "
                      "and per-type shrunk P(reject first touch), refit monthly on past sessions only; scored out of sample vs a "
                      "distance-only model.")}
    return hub


def write(hub, out=OUT):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    txt = json.dumps(hub, indent=1, ensure_ascii=False)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(txt + "\n")
    return len(txt)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--asof", default=None)
    ap.add_argument("--out", default=OUT, help="path, or - to print")
    a = ap.parse_args(argv)
    hub = build(a.asof)
    if a.out == "-":
        print(json.dumps(hub, indent=1, ensure_ascii=False))
    else:
        n = write(hub, a.out)
        print(f"liquidity hub -> {os.path.relpath(a.out, C.ROOT)} ({n / 1024:.1f} KB): {hub['headline']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
