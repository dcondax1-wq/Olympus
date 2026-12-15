"""Order flow ROUND 2 (night-1215-ofnew 2026-12-15): trade management, execution, day-type gate, Kyle's lambda, the clean re-test of
three earlier rules and the PC-only reverse LIT size-up, on the frozen LIT / ATLAS ledger. PRE-REGISTERED in
research/night-1215/ofnew/DESIGN2.md (commit 0af4ef2f) before any of these was run. FROZEN by sha256 in engine/of_new_night.py.
READ-ONLY + PAPER: pure functions over 5m bars (real order-flow summaries or the BVC bar proxy of engine/of_new); never trades.

Per entry (bars CLOSED before the entry for every entry-time read; bars after the entry that close before the stored exit for the
management reads):
  M1 / M2  exit at the first close where the delta since the entry x dir <= -2 x typ6 (median |6-bar delta sum| of the 24 bars
           before the entry) and the close is against the entry (M1) / open R >= +0.5R (M2)
  E0 / E1  ATLAS limit at the entry bar's open - dir x min(2, 0.10 x stop pts), that bar only, 1 tick through to fill; E1 uses it only
           when the last closed bar's delta x dir < 0
  D1 / D2  day type from the 09:30-10:25 flow imbalance vs the 20 sessions before; entries 10:30-15:59: D1 ATLAS skips rotation
           days, D2 LIT skips trend days
  L1       Kyle's lambda over 24 bars ranked vs the same clock time on 20 days before; skip when rank >= 0.80
  R1 R2 R3 ATLAS F4 (reversal-leg delta against -> skip), X1b (exit), G1b (12-bar delta against >= 0.035 x volume -> skip), frozen
           as their 11-30 / 12-02 designs
  B1 / B2  LIT x1.5 when round 1's VP says toxic / EX says accepted (PC only)
"""
from __future__ import annotations

import json
import os
import random

import numpy as np

from . import of_new as O

TICK, COMM = O.TICK, 0.95
SAMPLE = O.SAMPLE                                   # 2026-07-23..12-15: in-sample forever
OLD_SAMPLE = ("2026-09-27", "2026-11-26")            # the 11-30 / 12-02 lanes' days: R1-R3 are graded outside them
FILTERS = ("D1", "D2", "L1", "R1", "R3")
MODS = ("M1L", "M1A", "M2L", "M2A", "E1", "R2")
BOT_OF = {"D1": "ATLAS", "D2": "LIT", "R1": "ATLAS", "R3": "ATLAS", "E1": "ATLAS", "R2": "ATLAS",
          "M1L": "LIT", "M2L": "LIT", "M1A": "ATLAS", "M2A": "ATLAS"}
GRADED = ("M1L", "M1A", "M2L", "M2A", "E1", "D1", "D2", "L1L", "L1A", "R1", "R2", "R3")
USD = {"LIT": 500.0, "ATLAS": 250.0}
M_K, M_WIN, M_LOSE, M_PROFIT = 2.0, 24, 0.0, 0.5
E_PTS, E_FRAC = 2.0, 0.10
D_REF, D_MIN = 20, 10
L_WIN, L_DAYS, L_RANK = 24, 20, 0.80
R2_FRAC, R3_FRAC, R3_N = 0.035, 0.035, 12
B_X = 1.5
DRAWS, SEED = 2000, 1216
V = 1
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER2 = os.path.join(ROOT, "research", "night-1215", "ofnew", "entries2.json")


def prep(A: dict) -> dict:
    """Adds delta and the rolling Kyle lambda to a source (engine/of_new.load_real / proxy_from_bars)."""
    A["delta"] = A["buy"] - A["sell"]
    dp = A["c"] - A["o"]
    x, y = np.r_[0.0, np.cumsum(dp * A["delta"])], np.r_[0.0, np.cumsum(A["delta"] ** 2)]
    lam = np.full(len(dp), np.nan)
    if len(dp) >= L_WIN:
        num, den = x[L_WIN:] - x[:-L_WIN], y[L_WIN:] - y[:-L_WIN]
        lam[L_WIN - 1:] = np.where(den > 0, num / np.where(den > 0, den, 1.0), np.nan)
    A["lam"] = lam
    return A


def _rank_same_clock(A, arr, k, g0, days):
    v = arr[k - 1]
    if not np.isfinite(v):
        return None
    T = A["t"]
    lo = int(np.searchsorted(T, g0 - days * 86400, side="left"))
    s0 = int(np.searchsorted(T, g0, side="left"))
    ref = arr[lo:s0][A["hm"][lo:s0] == A["hm"][k - 1]]
    ref = ref[np.isfinite(ref)]
    if len(ref) < O.VP_MINREF:
        return None
    return float((ref < v).mean())


def _ib_imb(A, g0):
    """|sum delta| / sum(buy + sell) over 09:30-10:25 of the session that starts at g0 (18:00 ET), or None."""
    T = A["t"]
    i = int(np.searchsorted(T, g0 + int(15.5 * 3600), side="left"))
    if i + 12 > len(T) or A["hm"][i] != 930 or int(T[i + 11]) != int(T[i]) + 11 * 300:
        return None
    b, s = float(A["buy"][i:i + 12].sum()), float(A["sell"][i:i + 12].sum())
    return abs(b - s) / (b + s) if b + s > 0 else None


def path_R(A, e, E, risk, i0, i1):
    """Exit R at each 5m close of bars i0..i1-1 (after the entry, closed before the stored exit)."""
    d = int(e["dir"])
    return [((A["c"][j] - E) * d - TICK - COMM) / risk for j in range(i0, i1)]


def entry(A: dict, e: dict) -> dict:
    """Every round-2 read of one entry: filters -> True keep / False skip / None; modifiers -> new R or None; paths for placebos."""
    T = A["t"]
    et, d, R = int(e["entry_t"]), int(e["dir"]), float(e["R"])
    out = {"R": R}
    k = int(np.searchsorted(T + 300, et, side="right"))
    if k < M_WIN + 1 or T[k - 1] + 300 < et - 900:
        return out
    off = O.align(A, e)
    if off is None:
        return out
    E, stop = float(e["entry"]) - off, float(e["stop"]) - off
    X = stop + d * TICK
    risk = abs(float(e["entry"]) - float(e["stop"]))
    if risk <= 0:
        return out
    g0 = O.globex_start(et)
    D = A["delta"]
    # management (M1 / M2 / R2)
    xt = int(e.get("exit_t") or 0)
    i0 = int(np.searchsorted(T, et, side="left"))
    i1 = int(np.searchsorted(T + 300, xt, side="right")) if xt else i0
    if i1 > i0 and int(T[i1 - 1]) - int(T[i0]) == (i1 - 1 - i0) * 300:
        pr = path_R(A, e, E, risk, i0, i1)
        out["path"] = [round(x, 3) for x in pr]
        w = D[k - M_WIN:k]
        typ6 = float(np.median(np.abs(np.convolve(w, np.ones(6), "valid"))))
        cvd, cv = np.cumsum(D[i0:i1]), np.cumsum(A["vol"][i0:i1])
        m1 = m2 = r2 = R
        for n, j in enumerate(range(i0, i1)):
            flip = typ6 > 0 and cvd[n] * d <= -M_K * typ6
            if flip and m1 == R and (A["c"][j] - E) * d < M_LOSE:
                m1 = pr[n]
            if flip and m2 == R and pr[n] >= M_PROFIT:
                m2 = pr[n]
            if r2 == R and n >= 2 and cvd[n] * d <= -R2_FRAC * cv[n] and (A["c"][j] - E) * d < 0:
                r2 = ((A["c"][j] - E) * d - 2 * TICK - COMM) / risk
        tag = "L" if e["strat"] == "LIT" else "A"
        out["M1" + tag], out["M2" + tag] = round(m1, 3), round(m2, 3)
        if e["strat"] == "ATLAS":
            out["R2"] = round(r2, 3)
    elif not xt:
        pass
    # execution (E0 / E1), ATLAS only: the entry bar opens at the entry time
    if e["strat"] == "ATLAS" and k < len(T) and int(T[k]) == et:
        o = float(A["o"][k])
        L = o - d * min(E_PTS, E_FRAC * risk)
        fill = A["l"][k] <= L - TICK if d > 0 else A["h"][k] >= L + TICK
        imp = (E - L) * d
        e0 = round(R + imp / risk, 3) if fill else 0.0
        out["E0"], out["fill"] = e0, bool(fill)
        out["E1"] = e0 if D[k - 1] * d < 0 else R
    # day type (D1 / D2): entries 10:30-15:59
    hm_e = int(O.dt.datetime.fromtimestamp(et, O._et()).strftime("%H%M"))
    if 1030 <= hm_e <= 1559:
        today = _ib_imb(A, g0)
        if today is not None:
            ref = [x for x in (_ib_imb(A, g0 - n * 86400) for n in range(1, 31)) if x is not None][:D_REF]
            if len(ref) >= D_MIN:
                trend = today >= float(np.median(ref))
                out["trend"] = bool(trend)
                if e["strat"] == "ATLAS":
                    out["D1"] = bool(trend)
                else:
                    out["D2"] = not trend
    # Kyle's lambda (L1)
    rk = _rank_same_clock(A, A["lam"], k, g0, L_DAYS)
    if rk is not None:
        out["L1"] = bool(rk < L_RANK)
    # R1 ATLAS F4 / R3 ATLAS G1b
    if e["strat"] == "ATLAS":
        j0 = None
        for j in range(k - 1, max(0, k - 72) - 1, -1):
            if (A["l"][j] <= X + 2 * TICK) if d > 0 else (A["h"][j] >= X - 2 * TICK):
                j0 = j
                break
        if j0 is None:
            seg = A["l"][k - 36:k] if d > 0 else -A["h"][k - 36:k]
            j0 = k - 36 + int(np.argmin(seg))
        s = float(D[j0 + 1:k].sum())
        out["R1"] = not (k - 1 > j0 and s * d < 0)
        s12, v12 = float(D[k - R3_N:k].sum()), float(A["vol"][k - R3_N:k].sum())
        out["R3"] = not (s12 * d < 0 and abs(s12) >= R3_FRAC * v12)
    # B1 / B2 (LIT, from round 1's reads)
    if e["strat"] == "LIT":
        f = O.features(A, e)
        if f.get("VP") is not None:
            out["B1"] = round(R * (B_X if not f["VP"] else 1.0), 3)
        if f.get("EX") is not None:
            out["B2"] = round(R * (B_X if not f["EX"] else 1.0), 3)
    return out


def score(A: dict, entries: list) -> list:
    prep(A)
    t0, t1 = int(A["t"][0]), int(A["t"][-1])
    res = []
    for e in entries:
        x = entry(A, e) if t0 + 86400 <= int(e["entry_t"]) <= t1 + 600 else {"R": float(e["R"])}
        res.append({"day": e["day"], "strat": e["strat"], "member": e.get("member"), "entry_t": e["entry_t"], **x})
    return res


# ------------------------------------------------------------------------------------------------ grading
def _keyed(test):
    """(key in the row, bot, kind) of a graded test name."""
    if test in ("L1L", "L1A"):
        return "L1", ("LIT" if test == "L1L" else "ATLAS"), "filter"
    return test, BOT_OF[test], ("filter" if test in FILTERS else "mod")


def grade(rows: list, test: str, draws: int = DRAWS, seed: int = SEED) -> dict:
    key, bot, kind = _keyed(test)
    m = [x for x in rows if x["strat"] == bot and x.get(key) is not None]
    out = {"bot": bot, "kind": kind, "measured": len(m)}
    if not m:
        return out
    base = [x["R"] for x in m]
    if kind == "filter":
        new = [x["R"] if x[key] else 0.0 for x in m]
        changed = sum(1 for x in m if not x[key])
    else:
        new = [x[key] for x in m]
        changed = sum(1 for x in m if abs(x[key] - x["R"]) > 1e-9)
    diff = sum(new) - sum(base)
    out.update(changed=changed, base_sumR=round(sum(base), 2), new_sumR=round(sum(new), 2), adds_R=round(diff, 2),
               adds_usd=round(diff * USD[bot]), base_R=base, new_R=new)
    # placebo: the same number of random trades changed the same way (skip -> 0R; exit -> a random close of the path;
    # E1 -> the trade's E0 outcome)
    rng = random.Random(seed)
    hits = 0
    idx = list(range(len(m)))
    if changed:
        for _ in range(draws):
            pick = rng.sample(idx, changed)
            dd = 0.0
            for i in pick:
                x = m[i]
                if kind == "filter":
                    alt = 0.0
                elif key == "E1":
                    alt = x.get("E0", x["R"])
                else:
                    p = x.get("path") or [x["R"]]
                    alt = p[rng.randrange(len(p))]
                dd += alt - x["R"]
            if dd >= diff - 1e-12:
                hits += 1
        out["p"] = round((hits + 1) / (draws + 1), 4)
    else:
        out["p"] = None
    hv = {}
    for nm, a, b in O.HALVES:
        sel = [i for i, x in enumerate(m) if a <= x["day"] <= b]
        hv[nm] = {"n": len(sel), "adds_R": round(sum(new[i] - base[i] for i in sel), 2)}
    out["halves"] = hv
    return out


def evaluate(rows: list, span: str = "oos") -> dict:
    """span 'oos' = outside SAMPLE (the PC), 'retest' = R1-R3 outside OLD_SAMPLE, 'all' = every row."""
    out, ps = {}, {}
    for t in GRADED + ("B1", "B2"):
        if t in ("B1", "B2"):
            use = [x for x in rows if not (SAMPLE[0] <= x["day"] <= SAMPLE[1])] if span == "oos" else rows
            m = [x for x in use if x["strat"] == "LIT" and x.get(t) is not None]
            up = [x["R"] for x in m if abs(x[t] - x["R"]) > 1e-9]
            rest = [x["R"] for x in m if abs(x[t] - x["R"]) <= 1e-9]
            g = {"measured": len(m), "x1.5_n": len(up), "x1.5_meanR": round(sum(up) / len(up), 3) if up else None,
                 "rest_meanR": round(sum(rest) / len(rest), 3) if rest else None,
                 "p": O.perm_p(up, rest) if up and rest else None,
                 "adds_usd": round(sum(x[t] - x["R"] for x in m) * USD["LIT"])}
            out[t] = g
            continue
        if span == "oos":
            use = [x for x in rows if not (SAMPLE[0] <= x["day"] <= SAMPLE[1])]
        elif span == "retest" and t in ("R1", "R2", "R3"):
            use = [x for x in rows if not (OLD_SAMPLE[0] <= x["day"] <= OLD_SAMPLE[1])]
        else:
            use = rows
        g = grade(use, t)
        g.pop("base_R", None)
        g.pop("new_R", None)
        out[t] = g
        ps[t] = g.get("p")
    out["holm"] = O.holm(ps)
    return out


def verdict(g: dict, min_changed: int = 10) -> str:
    """The PC's frozen call per graded test (a lead only): weak while < min_changed trades changed; pass when it adds $, p < 0.10 and
    no 2026 half with >= 5 trades loses; else fail."""
    if (g.get("changed") or 0) < min_changed:
        return "weak"
    ok = g["adds_R"] > 0 and g.get("p") is not None and g["p"] < 0.10 and \
        all(h["adds_R"] >= 0 for h in g.get("halves", {}).values() if h["n"] >= 5)
    return "pass" if ok else "fail"


def run(days_dir: str, ledger: str = LEDGER2) -> dict:
    A = O.load_real(days_dir)
    if A is None:
        return {"error": f"no order-flow days in {days_dir}"}
    rows = score(A, O.load_entries(ledger))
    res = evaluate(rows, "oos")
    for t in GRADED:
        res[t]["verdict"] = verdict(res[t])
    return res


if __name__ == "__main__":
    import sys
    print(json.dumps(run(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "pc_days")), default=str)[:3000])
