"""d-risk build: one trade table (LIT + ATLAS, 2021-10 -> 2026-12) with the per-trade inputs every pre-registered rule needs
(PREREG.md + addendum A). Paper research only; engine READ ONLY.

    python -X utf8 research/discretion/d-risk/build.py      -> trades.csv.gz + build.json next to this file
Columns: bot, day, entry_t, exit_t, dir, risk_pts, qty_base, exit, usd (LIVE $ per micro), usd_scale (SCALE), usd_time (TIME),
aplus (0/1), vix_m (VOL multiplier), touch1 (price traded +1R before the stop), lit_stop (LIT STOP exit, for wk_stop).
"""
from __future__ import annotations

import datetime as dt
import gzip
import json
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True
PV, COMM, TICK = 2.0, 1.90, 0.25
ET = ZoneInfo("America/New_York")
ATLAS_GAP = ("2026-10-14", "2026-10-25")
TSTOP = 3600


class Bars:
    def __init__(self, path):
        d = pd.read_csv(path)
        self.t = d.time.to_numpy(np.int64)
        self.o, self.h, self.l, self.c = (d[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        self.secs = int(np.median(np.diff(self.t[:1000])))


B1 = Bars(os.path.join(ROOT, "data", "NQ_1m.csv"))
B5 = Bars(os.path.join(ROOT, "data", "NQ_5m.csv"))


def bars_for(t0, tf=None):
    if tf == 5:
        return B5
    if tf == 1:
        return B1
    return B1 if t0 >= int(B1.t[0]) + 86400 else B5


def replay(entry_t, exit_t, dr, e, stop, risk, tf=None):
    """dir-space replay on bars [entry bar .. exit bar]. -> dict(touch_k, touch_t, back_after_touch, close_at_tstop)."""
    B = bars_for(entry_t, tf)
    k0 = int(np.searchsorted(B.t, entry_t, side="right")) - 1
    k1 = int(np.searchsorted(B.t, exit_t, side="left"))
    k1 = max(k0, min(k1, len(B.t) - 1))
    hi = B.h[k0:k1 + 1] * dr if dr > 0 else -B.l[k0:k1 + 1]
    lo = B.l[k0:k1 + 1] * dr if dr > 0 else -B.h[k0:k1 + 1]
    ed, sd = e * dr, stop * dr
    out = {"touch_t": None, "back": False, "tclose": None}
    tk = None
    for i in range(len(hi)):
        if lo[i] <= sd:                     # stop (or the stop first inside the bar: conservative)
            break
        if hi[i] >= ed + risk:
            tk = i
            break
    if tk is not None:
        out["touch_t"] = int(B.t[k0 + tk])
        out["back"] = bool((lo[tk + 1:] <= ed).any()) if tk + 1 < len(lo) else False
    # TIME: the bar that closes at entry + 60 min
    kt = int(np.searchsorted(B.t, entry_t + TSTOP - B.secs, side="left"))
    if kt < len(B.t) and int(B.t[kt]) + B.secs <= exit_t and (B.t[kt] - entry_t) < TSTOP + 600:
        out["tclose"] = float(B.c[kt]) * dr
    return out


def lit_rows():
    L = json.load(open(os.path.join(HERE, "regen_lit.json"), encoding="utf-8"))
    rows = []
    for t in L["lit"]:
        dr, e, s, risk = int(t["dir"]), float(t["entry"]), float(t["stop"]), float(t["risk"])
        pts = float(t["pts"])
        usd = pts * PV - COMM
        rp = replay(int(t["entry_t"]), int(t["exit_t"]), dr, e, s, risk, t.get("tf"))
        touch = bool(t["mfe"] is not None and float(t["mfe"]) >= 1.0)
        # SCALE (addendum A3): half banks +1R - 1 tick, the rest keeps the recorded exit (live BE already at 1R)
        usd_scale = (0.5 * (risk - TICK) + 0.5 * pts) * PV - COMM if touch else usd
        usd_time = usd
        if rp["tclose"] is not None and int(t["exit_t"]) > int(t["entry_t"]) + TSTOP and not (
                touch and rp["touch_t"] is not None and rp["touch_t"] < int(t["entry_t"]) + TSTOP):
            usd_time = (rp["tclose"] - e * dr - TICK) * PV - COMM
        rows.append({"bot": "lit", "day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(t["exit_t"]), "dir": dr, "entry": e,
                     "risk_pts": risk, "qty_base": min(40, int(t["qty_base"])), "exit": t["exit"], "usd": usd,
                     "usd_scale": usd_scale, "usd_time": usd_time, "touch1": int(touch), "touch_replay": int(rp["touch_t"] is not None),
                     "lit_stop": int(t["exit"] == "STOP")})
    return rows, L["sessions"]


def atlas_rows():
    from tools import atlas_fills as AF
    from engine.lit import qty_for
    rows = []
    for u in AF.units():
        if u["day"] >= ATLAS_GAP[0]:
            continue
        dr, risk, pts = int(u["dir"]), float(u["risk"]), float(u["pts"])
        pt, po = np.asarray(u["pt"], np.int64), np.asarray(u["po"], float)
        if len(pt):
            B = bars_for(int(pt[0]))
            k0 = int(np.searchsorted(B.t, int(pt[0])))
            e_dr = float(B.o[k0]) * dr - float(po[0])
        else:                                   # no minute path (out inside its first minute): entry bar open + 1 tick
            B = bars_for(int(u["entry_t"]))
            k0 = int(np.searchsorted(B.t, int(u["entry_t"]), side="right")) - 1
            e_dr = float(B.o[k0]) * dr + TICK
        e = e_dr * dr
        rows.append(dict(_atlas_common(u["day"], int(u["entry_t"]), int(u["exit_t"]), dr, e, risk, str(u["exit"]).upper(), pts,
                                       pts * PV - COMM, min(20, qty_for(risk)))))
    A = json.load(open(os.path.join(HERE, "regen_atlas.json"), encoding="utf-8"))
    for t in A["atlas"]:
        if t.get("one_position_skip"):
            continue
        risk = float(t["risk"])
        usd = float(t["r"]) * risk * PV                                  # the twin's R is net of costs
        pts = (usd + COMM) / PV
        rows.append(dict(_atlas_common(t["day"], int(t["entry_t"]), int(t["exit_t"]), int(t["dir"]), float(t["entry"]), risk,
                                       str(t["exit"]).upper(), pts, usd, min(20, qty_for(risk)))))
    return rows


def _atlas_common(day, et, xt, dr, e, risk, ex, pts, usd, qb):
    stop = e - dr * risk
    rp = replay(et, xt, dr, e, stop, risk)
    touch = rp["touch_t"] is not None
    if touch:
        rest = -TICK if rp["back"] else pts
        usd_scale = (0.5 * (risk - TICK) + 0.5 * rest) * PV - COMM
    else:
        usd_scale = usd
    usd_time = usd
    if rp["tclose"] is not None and xt > et + TSTOP and not (touch and rp["touch_t"] < et + TSTOP):
        usd_time = (rp["tclose"] - e * dr - TICK) * PV - COMM
    return {"bot": "atlas", "day": day, "entry_t": et, "exit_t": xt, "dir": dr, "entry": e, "risk_pts": risk, "qty_base": qb,
            "exit": ex, "usd": usd, "usd_scale": usd_scale, "usd_time": usd_time, "touch1": int(touch), "touch_replay": int(touch),
            "lit_stop": 0}


def context(t):
    """A+ (daily bias) and the VOL multiplier, from the prior session's NQ daily bar / VIX close (nothing from the trade day)."""
    d1 = pd.read_csv(os.path.join(ROOT, "data", "NQ_1d.csv"))
    d1["date"] = pd.to_datetime(d1.time, unit="s").dt.strftime("%Y-%m-%d")
    vx = pd.read_csv(os.path.join(ROOT, "data", "VIX_1d.csv"))
    dd, do, dc = d1.date.to_numpy(), d1.open.to_numpy(float), d1.close.to_numpy(float)
    vd, vc = vx.date.to_numpy(), vx.close.to_numpy(float)
    ap, vm = [], []
    for r in t.itertuples():
        i = int(np.searchsorted(dd, r.day, side="left")) - 1
        a = 0
        if i >= 0:
            a = int(r.dir * (dc[i] - do[i]) > 0 and r.dir * (r.entry - dc[i]) > 0)
        ap.append(a)
        j = int(np.searchsorted(vd, r.day, side="left")) - 1
        m = 1.0
        if j >= 19:
            med = float(np.median(vc[max(0, j - 251):j + 1]))
            m = float(np.clip(med / vc[j], 0.5, 1.5))
        vm.append(round(m, 4))
    t["aplus"], t["vix_m"] = ap, vm
    return t


def main():
    lr, sess = lit_rows()
    t = pd.DataFrame(lr + atlas_rows())
    t = t.sort_values(["day", "entry_t"], kind="stable").reset_index(drop=True)
    t = context(t)
    t.to_csv(os.path.join(HERE, "trades.csv.gz"), index=False)
    # sessions: the LIT run's session list (ATLAS gap days are dropped for ATLAS only, in run.py)
    # checks
    lit = t[t.bot == "lit"]
    j = [json.loads(x) for x in open(os.path.join(ROOT, "data", "lit_journal.jsonl"), encoding="utf-8") if x.strip()]
    jm = {int(x["entry_t"]): float(x["mfe"]) >= 1.0 for x in j if x.get("mfe") is not None}
    both = [(int(r.touch1), int(jm[r.entry_t])) for r in lit.itertuples() if r.entry_t in jm]
    g = pd.read_csv(os.path.join(ROOT, "research", "kit", "golden", "mc_trades_1207.csv.gz"))
    g["yr"] = g.day.str[:4]
    t["yr"] = t.day.str[:4]
    cmp = {}
    for b in ("lit", "atlas"):
        for y in sorted(set(t.yr)):
            a = t[(t.bot == b) & (t.yr == y) & (t.day <= "2026-10-13")]
            gg = g[(g.bot == b) & (g.yr == y)]
            cmp[f"{b} {y}"] = {"regen_n": int(len(a)), "golden_n": int(len(gg)), "regen_usd": round(float(a.usd.sum())),
                               "golden_usd": round(float(gg.usd_1mnq.sum()))}
    info = {"trades": int(len(t)), "lit": int(len(lit)), "atlas": int((t.bot == "atlas").sum()), "sessions": len(sess),
            "first": t.day.min(), "last": t.day.max(),
            "journal_touch_agree": {"n": len(both), "agree": sum(a == b for a, b in both)},
            "lit_touch_replay_vs_engine_mfe": {"n": int(len(lit)), "agree": int((lit.touch1 == lit.touch_replay).sum())},
            "aplus_share": {b: round(float(t[t.bot == b].aplus.mean()), 3) for b in ("lit", "atlas")},
            "vs_golden_to_2026-10-13": cmp,
            "scale_changed": {b: int((t[t.bot == b].usd_scale != t[t.bot == b].usd).sum()) for b in ("lit", "atlas")},
            "time_changed": {b: int((t[t.bot == b].usd_time != t[t.bot == b].usd).sum()) for b in ("lit", "atlas")}}
    json.dump({"info": info, "sessions": sess}, open(os.path.join(HERE, "build.json"), "w"), indent=1)
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
