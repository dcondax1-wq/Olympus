"""Recorded sessions for the river look (READ ONLY research: nothing here trades).

    python -X utf8 research/design/chart-1225/river/tools/build_data.py [--strips DIR]      (about 40 s, from the repo root)

Out: ../data.js = window.RIVER_DATA {sessions: {day: chartdata shape + one-minute bars}, first: day}
  bars    data/NQ_5m.csv; bought / sold per 2-point price from the public order-flow strip of that day (nq/of_strip.json; older days:
          the same file as it was published that evening, given with --strips). No strip = bought / sold stay null, never guessed.
  vp      volume at price of a bar without a strip: its one-minute volume (data/NQ_1m.csv) spread over each minute's own range.
  mock    ATLAS's level rule (second_model.json "sr_nyreclaim") through tools/second_sr.py itself. What a plan shows at a time uses only
          bars closed by then. Before the sweep the entry and stop are not known yet: `est` = the level +/- the MEDIAN distance (in
          average bar ranges) of all its earlier trades on that side; from the signal on, the rule's exact entry, stop and target.
  hist    its earlier trades at that same level and side only (before the session), costs in: engine/costs.py fills + $1.90 a micro.
"""
import argparse, bisect, collections, datetime as dt, glob, json, os, sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, *[".."] * 5))
sys.path.insert(0, ROOT)
import numpy as np, pandas as pd                                     # noqa: E402
from engine import costs                                            # noqa: E402
from tools import retail_standalone as RS, second_sr as SR          # noqa: E402

NY = ZoneInfo("America/New_York")
DAYS = ["2026-12-04", "2026-12-08", "2026-12-22", "2026-12-23"]
FIRST = "2026-12-22"
TICK = .25
wall = lambda t: int(t) + int(dt.datetime.fromtimestamp(int(t), NY).utcoffset().total_seconds())
f2 = lambda x: round(float(x), 2)
tick = lambda x: round(round(float(x) / TICK) * TICK, 2)
WD = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def names(prev):
    d = WD[dt.date.fromisoformat(prev).weekday()]
    return {"pdh": f"{d}'s high", "pdl": f"{d}'s low", "onh": "Overnight high", "onl": "Overnight low", "ash": "Asia high", "asl": "Asia low",
            "loh": "London high", "lol": "London low", "pwh": "Last week's high", "pwl": "Last week's low",
            "orh": "First half hour's high", "orl": "First half hour's low"}


def fate(d, a, b, p, fr, key):
    """The rule on one level, bar by bar, in second_sr.gen_reclaim's order. -> dict(j sweep bar, dr, r signal bar, why)."""
    o, h, l, c, atr, rel = d["o"], d["h"], d["l"], d["c"], d["atr"], d["rel"]
    j0 = max(a + int(np.searchsorted(rel[a:b], fr + 5)) if fr > 0 else a + 1, a + 1)
    for j in range(j0, b):
        if rel[j] >= 1315:
            break
        dr = 1 if c[j - 1] > p and l[j] < p else -1 if c[j - 1] < p and h[j] > p else 0
        if dr:
            break
    else:
        return {"j": None}
    if not dr:
        return {"j": None}
    q0 = {"j": j, "dr": dr, "r": None, "j0": j0}
    ext = 1e18
    for q in range(j, min(j + key["W"], b)):
        ext = min(ext, l[q] if dr > 0 else -h[q])
        if dr * c[q] > dr * p:
            q0.update(r=q, ext=ext)
            break
    if q0["r"] is None:
        return {**q0, "why": "It did not close back in time"}
    r = q0["r"]
    if dr * (c[r] - o[r]) < key["disp"] * atr[j - 1]:
        return {**q0, "why": "The turn back was too weak"}
    if not idm(d, a, j, p, dr, atr[j - 1]):
        return {**q0, "why": "No small swing was taken on the way"}
    return {**q0, "why": None}


def idm(d, a, j, p, dr, A):
    F = d["fl"] if dr > 0 else d["fh"]
    for f in F[bisect.bisect_left(F, j - 36):bisect.bisect_left(F, j - 2)]:
        fp = d["l"][f] if dr > 0 else -d["h"][f]
        if f >= a and dr * p < fp <= dr * p + A:
            return True
    return False


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--strips", default=""); A = ap.parse_args()
    strips = {}
    for f in [os.path.join(ROOT, "tools/web_public/nq/of_strip.json")] + (glob.glob(os.path.join(A.strips, "*.json")) if A.strips else []):
        try:
            s = json.load(open(f))
        except Exception:
            continue
        if len(s.get("bars", [])) > len(strips.get(s.get("day"), {}).get("bars", [])):
            strips[s["day"]] = s
    key = json.load(open(os.path.join(ROOT, "second_model.json")))["strategies"]["sr_nyreclaim"]["key"]
    df = pd.read_csv(os.path.join(ROOT, "data/NQ_5m.csv")).drop_duplicates("time").sort_values("time").reset_index(drop=True)
    m1 = pd.read_csv(os.path.join(ROOT, "data/NQ_1m.csv")).drop_duplicates("time").sort_values("time").reset_index(drop=True)
    vol5 = dict(zip(df.time, df.volume))
    RS.load_frame(df, live_cut=False); SR.D.clear(); d = SR.data()
    L_all = SR.levels(d, SR.LV_SETS[key["lv"]])
    T = SR.set_targets(SR.trades_of(SR.run_key(key), "usd500", "nyreclaim"), key)
    c1 = (costs.ENTRY_SLIP_TICKS["ATLAS"] - 1) * TICK
    for t in T:                                                       # real fills instead of the back-test's one tick
        x = t["_x"]; e, p = x["dir"] * x["e"], None
        pp = next(q for q, nm, fr in L_all[x["s"]] if nm == x["nm"])
        at = d["atr"][x["sig"]]
        t["_dep"] = x["dir"] * (pp - x["dir"] * x["stop"]) / at; t["_ent"] = x["dir"] * (e - pp) / at
        slip = c1 + (0 if t["exit_kind"] == "TARGET" else (costs.stop_slip_ticks("ATLAS") - 1) * TICK)
        t["_net"] = float(t["r"]) - slip / x["risk"]
        t["_min"] = (t["exit_t"] - t["entry_t"]) / 60
    cand = {(g[0], g[2], g[8]) for g in SR.gen(d, "reclaim", {k: key[k] for k in SR.GEN_KEYS["reclaim"]})}
    out = {}
    for s, a, b in d["sess"]:
        day = str(d["days"][s])
        if day not in DAYS:
            continue
        nm = names(str(d["days"][s - 1])); trade = next((t for t in T if t["day"] == day), None)
        before = [t for t in T if t["day"] < day]
        sp = {x["t"]: x for x in strips.get(day, {}).get("bars", [])}
        M = m1[(m1.time >= d["t"][a]) & (m1.time < d["t"][b - 1] + 300)]
        bars, prof = [], collections.Counter()
        for i in range(a, b):
            t = int(d["t"][i]); hm = dt.datetime.fromtimestamp(t, NY).strftime("%H:%M")
            z = sp.get(hm) if d["mod"][i] >= 570 and d["mod"][i] < 960 else None
            row = {"t": wall(t), "o": f2(d["o"][i]), "h": f2(d["h"][i]), "l": f2(d["l"][i]), "c": f2(d["c"][i]), "v": int(vol5[t]), "d": None, "cells": None}
            if z:
                row.update(d=int(z["d"]), v=int(z["v"]), cells=[[int(q[0]), int(q[1]), int(q[2])] for q in z["cells"]])
                for q in z["cells"]:
                    prof[int(q[0]) // 4 * 4] += int(q[1]) + int(q[2])
            else:
                acc = collections.Counter()
                for r in M[(M.time >= t) & (M.time < t + 300)].itertuples():
                    ks = list(range(int(r.low // 4 * 4), int(r.high // 4 * 4) + 1, 4))
                    for k in ks:
                        acc[k] += r.volume / len(ks)
                if acc:
                    k0 = min(acc); row["vp"] = [k0, [round(acc.get(k, 0)) for k in range(k0, max(acc) + 1, 4)]]
                    prof.update({k: round(v) for k, v in acc.items()})
            bars.append(row)
        rth = M[(M.time >= d["t"][a] + 15.5 * 3600)]
        mins = [[wall(r.time), f2(r.open), f2(r.high), f2(r.low), f2(r.close), int(r.volume)] for r in rth.itertuples()]
        levels, mock, seen = [], [], {}
        flat_t = lambda i: int(d["t"][i])
        i930 = next(i for i in range(a, b) if d["mod"][i] == 570)
        for p, n, fr in L_all[s]:
            p = f2(p); F = fate(d, a, b, p, fr, key); tk = None
            known = flat_t(a) + fr * 60
            if F["j"] is not None:
                assert ((F["r"], F["dr"], n) in cand) == (F["why"] is None and F["r"] is not None), (day, n, F)
                w = M[(M.time >= flat_t(F["j"])) & (M.time < flat_t(F["j"]) + 300)]
                w = w[(w.low < p) if F["dr"] > 0 else (w.high > p)]
                tk = int(w.time.iloc[0]) if len(w) else flat_t(F["j"])
            if p in seen:
                lv = seen[p]; lv["also"].append(nm[n])
            else:
                lv = seen[p] = {"id": n, "name": nm[n], "also": [], "px": p, "side": None, "from": wall(known), "taken": wall(tk) if tk else None}
                levels.append(lv)
            # ---- the plan at this level, 09:30 to noon
            st0 = max(i930, a + int(np.searchsorted(d["rel"][a:b], fr)) if fr else i930)
            j = F["j"]
            if j is not None and j < st0:
                continue
            dr = F["dr"] if j is not None else (1 if d["c"][st0 - 1] > p else -1)
            H = [t for t in before if t["trigger"] == n and t["dir"] == dr]
            same = [t for t in before if t["dir"] == dr]
            dep, ent = np.median([t["_dep"] for t in same]), np.median([t["_ent"] for t in same])
            isT = trade is not None and trade["trigger"] == n and F.get("r") is not None and flat_t(F["r"]) + 300 == trade["entry_t"]
            stop_all = min(x for x in (trade["entry_t"] if trade and not isT else 10 ** 12, flat_t(a) + 1080 * 60))  # one a day; noon
            est = []
            for i in range(st0, b):                                      # what is known at the OPEN of bar i (bars < i closed)
                t = flat_t(i)
                if t >= stop_all or (j is not None and i > j):
                    break
                at = d["atr"][i - 1]
                e, k = tick(p + dr * ent * at), tick(p - dr * dep * at)
                est.append([wall(t), e, k, tick(e + 2 * (e - k)), int(idm(d, a, i, p, dr, at))])
            if not est:
                continue
            m = {"id": f"{n}-{'l' if dr > 0 else 's'}", "bot": "ATLAS", "side": "long" if dr > 0 else "short", "level": lv["id"], "name": nm[n], "px": p,
                 "tOn": est[0][0], "est": est, "tSweep": None, "tBack": None, "tIn": None,
                 "hist": {"n": len(H), "won": sum(t["_net"] > 0 for t in H), "avgR": round(float(np.mean([t["_net"] for t in H])), 2), "since": 2021} if H else None,
                 "mins": int(np.median([t["_min"] for t in same if t["exit_kind"] == "TARGET"]))}
            if j is not None and tk < stop_all:
                m["tSweep"] = wall(tk)
            if isT:
                x = trade["_x"]
                m.update(final="won" if trade["r"] > 0 else "lost", tBack=wall(trade["entry_t"]), tIn=wall(trade["entry_t"]), entry=f2(trade["entry"]), stop=f2(trade["stop"]),
                         target=f2(trade["target"]), out=f2(trade["exit"]), how=trade["exit_kind"], r=round(trade["_net"], 2))
                w = M[(M.time >= trade["entry_t"]) & (M.time < trade["exit_t"])]
                w = w[(w.high >= m["target"]) if dr > 0 else (w.low <= m["target"])] if m["final"] == "won" else w[(w.low <= m["stop"]) if dr > 0 else (w.high >= m["stop"])]
                m["tEnd"] = wall(w.time.iloc[0]) + 60 if len(w) else wall(trade["exit_t"])
            else:
                m["final"] = "cancelled"
                sig = flat_t(F["r"]) + 300 if F.get("r") is not None else None
                end = stop_all; why = "One trade a day: that one is taken" if trade and stop_all == trade["entry_t"] else "ATLAS's hours at the levels end at noon"
                if j is not None and tk < stop_all:
                    te = sig if sig else flat_t(j) + 300 * key["W"]
                    if te <= stop_all:
                        end, why = te, F["why"] or "The stop would be too wide for its rules"
                m.update(tEnd=wall(end), why=why)
            mock.append(m)
        # two names on one price = one plan (the traded one, else the first)
        keep = {}
        for m in sorted(mock, key=lambda m: (m["tIn"] is None, m["tOn"])):
            keep.setdefault((m["px"], m["side"]), m)
        mock = sorted(keep.values(), key=lambda m: m["tOn"])
        pv, vv, vw = 0., 0., []
        for r in mins:
            q = (r[2] + r[3] + r[4]) / 3; pv += q * r[5]; vv += r[5]
            if (r[0] // 60) % 5 == 4 and vv:
                vw.append([r[0] + 60, f2(pv / vv)])
        out[day] = {"mode": "last", "asOf": bars[-1]["t"] + 300, "day": day, "tf": 5, "tick": .25, "words": f"Closed. {WD[dt.date.fromisoformat(day).weekday()]}'s session.",
                    "bars": bars, "last": bars[-1]["c"], "levels": levels, "vwap": vw, "profile": sorted([k, v] for k, v in prof.items()), "mins": mins,
                    "trades": [{"bot": "ATLAS", "side": m["side"], "tIn": m["tIn"], "in": m["entry"], "stop": m["stop"], "target": m["target"], "tOut": m["tEnd"], "out": m["out"], "r": m["r"]}
                               for m in mock if m["tIn"]], "mock": mock}
        print(day, "bars", len(bars), "flow", sum(1 for x in bars if x["cells"]), "minutes", len(mins), "plans", [(m["id"], m["final"], m.get("why"), m["hist"]) for m in mock])
        if trade:
            assert any(m["tIn"] for m in mock), day
    js = "/* recorded sessions, built by tools/build_data.py: do not edit */\nwindow.RIVER_DATA=" + json.dumps({"first": FIRST, "sessions": out}, separators=(",", ":"), default=float) + ";\n"
    open(os.path.join(HERE, "..", "data.js"), "w").write(js); print(len(js) // 1024, "KB")


if __name__ == "__main__":
    main()
