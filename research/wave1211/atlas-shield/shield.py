"""WAVE 1211 lane atlas-shield, parts (a) + (b): the ATLAS shield priced as insurance (DESIGN.md, committed before this ran).
PAPER RESEARCH ONLY.    python -X utf8 research/wave1211/atlas-shield/shield.py   -> results.json, flags.csv
"""
from __future__ import annotations

import collections
import datetime as dt
import gzip
import json
import os
import sys
import time
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
W = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(W, "filters-trend"))
import run_filters as FT  # noqa: E402  (same pipeline + span_stats as filters-trend)

R2, R4, AR, RG = FT.R2, FT.R4, FT.AR, FT.RG
NY = ZoneInfo("America/New_York")
TICK = 0.25
PERIODS = {"2021": ("2021-11-01", "2021-12-31"), "2022": ("2022-01-01", "2022-12-31"), "2023": ("2023-01-01", "2023-12-31"),
           "2024": ("2024-01-01", "2024-12-31"), "2025": ("2025-01-01", "2025-12-31"),
           "2026H1": ("2026-01-01", "2026-06-30"), "2026H2": ("2026-07-01", "2026-12-31"), "2021-25": ("2021-11-01", "2025-12-31")}
EVAL_SPANS = {"2026H1": PERIODS["2026H1"], "2026H2": PERIODS["2026H2"], "2021-25": PERIODS["2021-25"]}
YEARS = ("2021", "2022", "2023", "2024", "2025")
COUNTED = ("R1", "R2", "R3", "SH", "SW1", "SW2", "SW3")
N_PLACEBO = 2000


def flags():
    """Join the committed per-trade flags (filters-trend ADX, filters-levels V09). Key = (member, entry epoch)."""
    ft = pd.read_csv(os.path.join(W, "filters-trend", "ledger_features.csv"))
    ft = ft[ft.strat == "ATLAS"]
    adx = {(m, int(e)): float(a) for m, e, a in zip(ft.member, ft.entry_t, ft.adx14_5m)}
    lv = pd.read_csv(os.path.join(W, "filters-levels", "atlas_features.csv.gz"))
    v09 = {}
    for i, v in zip(lv["id"], lv["lvl_V09"]):
        _, m, e = i.split("-")
        v09[(m, int(e))] = float(v)
    return adx, v09


def rule_flags(m, e, adx, v09):
    a = adx.get((m, e))
    v = v09.get((m, e))
    hr = dt.datetime.fromtimestamp(e, NY).hour
    r1 = a is not None and a < (18.0 if m == "MD" else 20.0)
    r2 = v is not None and v == 0.0
    r3 = m == "EMA" and hr != 3
    return {"R1": r1, "R2": r2, "R3": r3, "SH": r1 or r2 or r3, "F09ref": a is not None and a < 20.0,
            "miss_adx": a is None, "miss_v09": v is None, "hour": hr, "adx": a}


def vix_prev():
    d = pd.read_csv(os.path.join(REPO, "data", "VIX_1d.csv")).sort_values("date")
    dates, close = list(d["date"].astype(str)), list(d["close"].astype(float))
    return dates, close


def prior_close(dates, close, day):
    import bisect
    i = bisect.bisect_left(dates, day) - 1
    return close[i] if i >= 0 else None


def switch_states(rows_bt, sess, dates, close):
    """Per session: SW1 (own 40-trade line, hysteresis), SW2 (prior VIX close < 15). rows_bt = base backtest-priced trades."""
    byday = collections.defaultdict(list)
    for z in rows_bt:
        byday[z["day"]].append((z["pnl"] / z["q"]) / ((z["risk"] + 0.25) * 2.0 + 1.90))
    hist, on, st = [], False, {}
    for d in sess:
        s40 = sum(hist[-40:]) if len(hist) >= 40 else None
        if s40 is not None:
            if not on and s40 < -1.58:
                on = True
            elif on and s40 >= 0.0:
                on = False
        v = prior_close(dates, close, d)
        st[d] = {"SW1": on, "SW2": v is not None and v < 15.0, "s40": None if s40 is None else round(s40, 2), "vix": v}
        st[d]["SW3"] = st[d]["SW1"] or st[d]["SW2"]
        hist.extend(byday.get(d, []))
    return st


def skip_fn(var, F, ST):
    if var in ("R1", "R2", "R3", "SH", "F09ref"):
        return lambda z: F[(z["m"], z["entry_t"])][var]
    return lambda z: ST.get(z["day"], {}).get(var, False) and F[(z["m"], z["entry_t"])]["SH"]


def placebo(T, skip, a, b, rng):
    """Random skips: the same count per member in [a, b]. Returns (rule delta, placebo mean, p one-sided rule >= placebo)."""
    tt = [z for z in T if a <= z["day"] <= b]
    rule = -sum(z["pnl"] for z in tt if skip(z))
    tot = np.zeros(N_PLACEBO)
    for m in ("EMA", "MD", "SR"):
        p = np.array([z["pnl"] for z in tt if z["m"] == m])
        k = sum(1 for z in tt if z["m"] == m and skip(z))
        if k == 0 or not len(p):
            continue
        idx = rng.random((N_PLACEBO, len(p))).argsort(axis=1)[:, :k]
        tot += -p[idx].sum(axis=1)
    pv = (float((tot >= rule).sum()) + 1.0) / (N_PLACEBO + 1.0)
    return round(rule), round(float(tot.mean())), round(pv, 4)


def main():
    t0 = time.time()
    say = lambda s: print(f"[{time.time() - t0:5.0f}s] {s}", flush=True)  # noqa: E731
    TV, sess, badA = R2.atlas_trades(say)
    rows = R4.base_rows(TV)
    COST = {"backtest": (AR.ENTRY_X / TICK, AR.EXIT_X / TICK), "measured": (4.9, 1.0)}
    priced = {}
    for c, v in COST.items():
        P = R4.priced(rows, *v)
        for z, r in zip(P, [r for r in rows if r["q"] > 0]):
            z["entry_t"] = r["entry_t"]
        priced[c] = P
    adx, v09 = flags()
    F = {(z["m"], z["entry_t"]): rule_flags(z["m"], z["entry_t"], adx, v09) for z in priced["backtest"]}
    dates, close = vix_prev()
    ST = switch_states(priced["backtest"], sess, dates, close)
    miss = {"adx": sum(f["miss_adx"] for f in F.values()), "v09": sum(f["miss_v09"] for f in F.values()), "n": len(F)}
    say(f"trades {len(F)} identity mismatches {badA} missing flags {miss}")
    res = {"meta": {"run": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "design": "DESIGN.md (9f4f33d1)",
                    "identity_mismatches": badA, "missing_flags": miss, "cost_ticks": COST, "data_end": sess[-1]}}
    variants = ("base",) + COUNTED + ("F09ref",)
    out = {}
    for var in variants:
        sk = (lambda z: False) if var == "base" else skip_fn(var, F, ST)
        out[var] = {}
        for c, T in priced.items():
            keep = [z for z in T if not sk(z)]
            per = {}
            for p, (a, b) in PERIODS.items():
                s = FT.span_stats(keep, sess, a, b) if p in EVAL_SPANS else {
                    k: v for k, v in FT.span_stats(keep, sess, a, b).items() if k not in ("e50", "e25")}
                per[p] = s
            out[var][c] = per
        if var != "base":
            for c in priced:
                for p in PERIODS:
                    out[var][c][p]["delta"] = out[var][c][p]["net"] - out["base"][c][p]["net"]
                    out[var][c][p]["skipped"] = out["base"][c][p]["n"] - out[var][c][p]["n"]
        say(f"{var:6s} bt " + " | ".join(f"{p} ${out[var]['backtest'][p]['net']:,}" for p in PERIODS)
            + "  meas " + " ".join(f"${out[var]['measured'][p]['net']:,}" for p in ("2026H1", "2026H2", "2021-25")))
    # placebo (backtest + measured, 2021-25 / H2 / H1)
    rng = np.random.default_rng(1211)
    pl = {}
    for var in COUNTED + ("F09ref",):
        sk = skip_fn(var, F, ST)
        pl[var] = {}
        for c, T in priced.items():
            pl[var][c] = {}
            for p in ("2026H1", "2026H2", "2021-25") + YEARS:
                r, m, pv = placebo(T, sk, *PERIODS[p], rng)
                pl[var][c][p] = {"delta": r, "placebo_mean": m, "excess": r - m, "p": pv}
        say(f"placebo {var}: " + " | ".join(f"{p} d {pl[var]['backtest'][p]['delta']:,} rand {pl[var]['backtest'][p]['placebo_mean']:,} "
                                             f"p {pl[var]['backtest'][p]['p']}" for p in ("2026H1", "2026H2", "2021-25")))
    hp = RG.holm({v: pl[v]["backtest"]["2021-25"]["p"] for v in COUNTED})
    hp2 = RG.holm({v: pl[v]["backtest"]["2026H2"]["p"] for v in COUNTED})
    # switch gates
    gates = {}
    shb, shm = out["SH"]["backtest"], out["SH"]["measured"]
    for sw in ("SW1", "SW2", "SW3"):
        b, m = out[sw]["backtest"], out[sw]["measured"]
        g = {"G1_premium": -b["2026H1"]["delta"] <= 0.25 * max(0.0, -shb["2026H1"]["delta"]),
             "G2_cover": b["2021-25"]["delta"] >= 0.5 * shb["2021-25"]["delta"],
             "G3_H2": b["2026H2"]["delta"] >= -500,
             "G4_years": sum(b[y]["delta"] >= 0 for y in YEARS) >= 4,
             "G5_placebo": pl[sw]["backtest"]["2021-25"]["excess"] > 0 and hp[sw] < 0.05,
             "G6_measured": m["2021-25"]["delta"] >= 0 and m["2026H1"]["delta"] >= shm["2026H1"]["delta"]}
        gates[sw] = {**g, "PASS": all(g.values()), "years_ge_base": sum(b[y]["delta"] >= 0 for y in YEARS)}
        say(f"{sw} gates {gates[sw]}")
    on_days = {sw: {p: sum(ST[d][sw] for d in sess if a <= d <= b2) for p, (a, b2) in PERIODS.items()} for sw in ("SW1", "SW2", "SW3")}
    nsess = {p: sum(1 for d in sess if a <= d <= b2) for p, (a, b2) in PERIODS.items()}
    sh_ok = (pl["SH"]["backtest"]["2021-25"]["excess"] > 0 and pl["SH"]["backtest"]["2026H2"]["excess"] > 0
             and hp["SH"] < 0.05 and hp2["SH"] < 0.05)
    res.update(stats=out, placebo=pl, holm_2021_25=hp, holm_H2=hp2, switch_gates=gates, switch_on_sessions=on_days,
               sessions=nsess, sh_always_on_ok=sh_ok,
               s40_path={d: ST[d]["s40"] for d in sess if ST[d]["s40"] is not None and d[-2:] in ("01", "15")})
    say(f"holm 2021-25 {hp}\nholm H2 {hp2}\nSW on-sessions {on_days}\nSH always-on placebo test ok: {sh_ok}")
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=lambda o: o.item() if isinstance(o, np.generic) else str(o))
    fl = [{"member": m, "entry_t": e, "day": dt.datetime.fromtimestamp(e, NY).date().isoformat(), "hour": f["hour"],
           "R1": int(f["R1"]), "R2": int(f["R2"]), "R3": int(f["R3"]), "SH": int(f["SH"])} for (m, e), f in sorted(F.items(), key=lambda x: x[0][1])]
    pd.DataFrame(fl).to_csv(os.path.join(HERE, "flags.csv"), index=False)
    sw = [{"day": d, "SW1": int(ST[d]["SW1"]), "SW2": int(ST[d]["SW2"]), "SW3": int(ST[d]["SW3"]), "s40": ST[d]["s40"]} for d in sess]
    pd.DataFrame(sw).to_csv(os.path.join(HERE, "switch_days.csv"), index=False)
    say("-> results.json, flags.csv, switch_days.csv")


if __name__ == "__main__":
    main()
