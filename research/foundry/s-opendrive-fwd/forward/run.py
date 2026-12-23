"""Forward paper log for the opening drive (d-native 'OD-N template' = d-playbook OPEN_DRIVE_A at $250 risk, 2R), a CG-1 pass
red-teamed as FRAGILE in research/foundry/s-opendrive-fwd/RESULT.md. Paper only: no orders, no broker, nothing live.
Pattern = research/foundry/s-ibext-fwd/forward/run.py (frozen hashes, pre-registered decision, nightly).

Rule: NQ RTH, full days with >= 70 5m bars. At the 09:45 close (3 bars) the move from the 09:30 open is >= 0.10 x ADR20 (prior 20
RTH ranges) and the 09:30-09:45 opposite extreme is no more than 0.05 x ADR20 through the open -> enter with the move at the next
bar's open, stop 1 tick beyond that opposite extreme, target 2R from the 09:45 close, flat 15:55. $250 risk (floor(250 / (stop pts
x $2)), 1-40 micros), $1.90 a micro + 1 tick every fill (stop fills in fast bars no extra; d-native engine). This file imports
d-native's engine.py and families.py (never a copy); only trades whose trading day is on/after START count. Every rule piece is
hashed in FROZEN; any edit stops the log (exit 2, status BROKEN). ORB-C native (Crabel stretch ORB) is logged next to it as a
WATCH line only: it failed CG-1 (Jul-Oct -$417) and has no decision.

    python -X utf8 research/foundry/s-opendrive-fwd/forward/run.py            # -> forward.json + FORWARD.md (nightly)
    python -X utf8 research/foundry/s-opendrive-fwd/forward/run.py --parity   # must reproduce d-native's 4 period nets
    python -X utf8 research/foundry/s-opendrive-fwd/forward/run.py --hashes   # diagnostic; never paste hashes in to "fix"

Env for tests only: FWD_START, FWD_OUT, FWD_NPLAC.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import inspect
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FOUNDRY = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(os.path.dirname(FOUNDRY))
DN = os.path.join(ROOT, "research", "discretion", "d-native")
sys.path[:0] = [DN, ROOT, os.path.join(ROOT, "tools", "quant")]
import engine as E  # noqa: E402
import families as F  # noqa: E402
import harness as H  # noqa: E402

START = os.environ.get("FWD_START", "2026-12-23")    # the red-team day: everything before is the backtest
OUT = os.environ.get("FWD_OUT", HERE)
N_PLAC = int(os.environ.get("FWD_NPLAC", "1000"))
PARITY = {"2021-10..2025-12": 11406.0, "2026H1": 1107.0, "2026Jul1-Oct16": 493.0, "FRESH Oct17-Dec17": -1210.0}
PARITY_ORBC = {"2021-10..2025-12": 19200.0, "2026H1": 2996.0, "2026Jul1-Oct16": -417.0, "FRESH Oct17-Dec17": 2481.0}

DECISION = {
    "card_at": 40,
    "yes_if": "net > 0 AND PF >= 1.15 AND forward placebo p < 0.10 for BOTH random side and random time (d-native engine.placebo "
              "on the forward signals only, 1000 draws each)",
    "net_min": 0.0, "pf_min": 1.15, "placebo_p_max": 0.10,
    "early_reject": {"min_trades": 20, "net_at_or_below": -2000.0},
    "deadline": "2027-12-31", "deadline_min_trades": 30,
    "after": "PASS -> a yes/no card for the owner via the lead (paper first; never a live change by itself; live still needs "
             "CLAUDE.md's proof). FAIL -> rejected for good (docs/TESTED_AND_REJECTED.md line), never re-tuned.",
}
FROZEN_FILE = os.path.join(HERE, "frozen.json")


class FrozenRuleError(RuntimeError):
    pass


def complete_through():
    b = H.load_bars("NQ", "5m")
    last_day, last_mod = b["day"].iloc[-1], int(b["mod"].iloc[-1])
    if 955 <= last_mod < 18 * 60:
        return pd.Timestamp(last_day)
    days = sorted(set(b["day"]))
    return pd.Timestamp(days[-2]) if len(days) > 1 else pd.Timestamp(last_day)


# ------------------------------------------------------------------------------------------------ hashing
def _src(obj):
    s = inspect.getsource(obj).replace("\r\n", "\n")
    return "\n".join(line.rstrip() for line in s.split("\n"))


def parts():
    return {
        "rule": ([F.ctx, F.iter_days, F.tmpl, F.od_signals, F.od_n], repr((E.TICK,))),
        "simulator": ([E.arrays, E.sim_one, E.simulate, E.placebo, H.load_bars, H.arrays, H._arrays],
                      repr((E.TICK, E.COMM, E.EOD, sorted(H.PV.items())))),
        "watch_orbc": ([F.orb_c], ""),
    }


def hashes():
    out = {}
    for k, (fns, consts) in parts().items():
        blob = "\n#----\n".join(_src(f) for f in fns) + "\n#consts " + consts
        out[k] = hashlib.sha256(blob.encode("utf-8")).hexdigest()
    return out


def verify():
    got = hashes()
    frozen = json.load(open(FROZEN_FILE))["sha256"] if os.path.exists(FROZEN_FILE) else None
    if frozen is None:
        raise FrozenRuleError("frozen.json missing: the forward log cannot prove its rules are unchanged")
    bad = [f"{k}: {got.get(k, '?')[:12]} != frozen {v[:12]}" for k, v in frozen.items() if got.get(k) != v]
    if bad:
        raise FrozenRuleError("A FROZEN RULE WAS EDITED - forward log stopped:\n  " + "\n  ".join(bad))
    return got


# ------------------------------------------------------------------------------------------------ trades + decision
def pf_of(x):
    g, l_ = float(x[x > 0].sum()), float(-x[x < 0].sum())
    return None if l_ == 0 and g == 0 else (round(g / l_, 2) if l_ > 0 else math.inf)


def decide(n, net, pf, p, today=None):
    D = DECISION
    today = pd.Timestamp(today or dt.date.today())
    past = today > pd.Timestamp(D["deadline"])
    er = D["early_reject"]
    if n >= er["min_trades"] and net <= er["net_at_or_below"] and n < D["card_at"]:
        return "REJECTED", f"early reject: {n} trades, net ${net:,.0f} <= ${er['net_at_or_below']:,.0f}"
    if n < D["card_at"] and not past:
        return "RUNNING", f"{n} of {D['card_at']} forward trades"
    if n < D["card_at"] and n < D["deadline_min_trades"]:
        return "REJECTED", f"deadline {D['deadline']} passed with only {n} trades: too slow to prove"
    ok = (net > D["net_min"] and pf is not None and pf >= D["pf_min"] and p is not None
          and max(p) < D["placebo_p_max"])
    why = f"{n} trades, net ${net:,.0f}, PF {pf}, placebo p side/time {p}"
    return ("CARD", "passed: " + why) if ok else ("REJECTED", "failed: " + why + " -> rejected for good")


def forward_part(specs, end, last_t):
    A = E.arrays("NQ")
    tr = E.simulate(specs, "NQ")
    day = pd.to_datetime(tr["day"]) if len(tr) else pd.Series(dtype="datetime64[ns]")
    keep = ((day >= pd.Timestamp(START)) & (day <= end) & (tr["exit_t"] < last_t)).to_numpy() if len(tr) else np.zeros(0, bool)
    T = tr[keep]
    sday = pd.to_datetime(A["T"][[s["i"] for s in specs]], unit="s", utc=True).tz_convert(H.ET)
    sday = (sday + pd.Timedelta(hours=6)).tz_localize(None).normalize()
    fs = [s for s, d in zip(specs, sday) if pd.Timestamp(START) <= d <= end and A["T"][s["i"]] < last_t]
    return T, fs


def build(today=None):
    end = complete_through()
    hs = verify()
    b = H.load_bars("NQ", "5m")
    last_t = int(b["t"].iloc[-1])
    T, fs = forward_part(F.od_n("NQ")[1], end, last_t)
    x = T["usd"].to_numpy(float)
    n, net = int(len(T)), round(float(x.sum()), 2)
    pf = pf_of(x) if n else None
    p = None
    if n >= 3:
        p = [E.placebo(fs, "NQ", N_PLAC, m)["p"] for m in ("direction", "time")]
    status, why = decide(n, net, pf, p, today)
    Tw, _ = forward_part(F.orb_c("NQ")[0], end, last_t)
    xw = Tw["usd"].to_numpy(float)
    rows = [{"day": str(pd.Timestamp(r.day).date()), "side": "long" if r.side == 1 else "short", "micros": int(r.qty),
             "stop_pts": round(float(r.risk_pts), 2), "reason": r.reason, "r": round(float(r.r), 3), "usd": round(float(r.usd), 2)}
            for r in T.itertuples()]
    c = F.ctx("NQ")
    dd = c["d"][(c["d"].index >= pd.Timestamp(START)) & (c["d"].index <= end)]
    days = [{"day": str(k.date()), "adr20": None if not np.isfinite(r.adr20) else round(float(r.adr20), 1),
             "full_day": bool(r.full and r.nbars >= 70)} for k, r in dd.iterrows()]
    return {"id": "foundry_forward_s_opendrive", "strategy": "Opening drive (d-native OD-N template = d-playbook OPEN_DRIVE_A, 2R)",
            "start": START, "data_complete_through": str(end.date()),
            "asof": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "risk_usd": 250.0,
            "costs": "$1.90 per micro round trip + 1 tick every fill (d-native engine)", "decision": DECISION, "sha256": hs,
            "forward_trades": n, "wins": int((x > 0).sum()) if n else 0, "net_usd": net,
            "pf": None if pf is None or (isinstance(pf, float) and math.isinf(pf)) else pf,
            "pf_all_wins": bool(pf is not None and isinstance(pf, float) and math.isinf(pf)), "placebo_p_side_time": p,
            "status": status, "why": why, "forward_days": days, "rate_per_week": {"2021_25": 1.46, "2026": 1.16},
            "weeks_to_card": round(max(0, 40 - n) / 1.3, 1),
            "watch_orbc": {"note": "ORB-C native (Crabel stretch ORB): failed CG-1 on Jul-Oct (-$417); logged only, no decision",
                           "trades": int(len(Tw)), "net_usd": round(float(xw.sum()), 2), "pf": pf_of(xw) if len(xw) else None},
            "red_team": "research/foundry/s-opendrive-fwd/RESULT.md", "trades": rows[-80:], "orders": "never: paper log only"}


def parity():
    out = {}
    ok = True
    for nm, specs, want in (("OD", F.od_n("NQ")[1], PARITY), ("ORBC", F.orb_c("NQ")[0], PARITY_ORBC)):
        tr = E.simulate(specs, "NQ")
        day = pd.to_datetime(tr["day"])
        got = {p: round(float(tr.loc[((day >= pd.Timestamp(a)) & (day <= pd.Timestamp(z))).to_numpy(), "usd"].sum()), 0)
               for p, a, z in H.PERIODS}
        ok &= all(abs(got[k] - v) <= 1 for k, v in want.items())
        out[nm] = got
    return ok, out


def write(doc):
    os.makedirs(OUT, exist_ok=True)
    json.dump(doc, open(os.path.join(OUT, "forward.json"), "w", encoding="utf-8"), indent=1, default=str)
    md = [f"# Opening-drive forward log (paper) - {doc['status']}", ""]
    if str(doc.get("status", "")).startswith("BROKEN"):
        md += ["**STOPPED: a frozen rule was edited.** " + doc.get("error", ""), "",
               "Fix = put the code back exactly as committed; never re-freeze the hashes.", ""]
        open(os.path.join(OUT, "FORWARD.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
        return
    D = doc["decision"]
    pf = "all wins" if doc["pf_all_wins"] else ("-" if doc["pf"] is None else f"{doc['pf']:.2f}")
    p = doc["placebo_p_side_time"]
    w = doc["watch_orbc"]
    md += [f"Forward test of the opening drive (with a 09:30-09:45 drive of >= 10% of the 20-day range, stop past the 15-minute "
           f"extreme, 2R) on NEW data only: trades on/after **{doc['start']}**, data complete through {doc['data_complete_through']}. "
           f"Same frozen rules, same simulator, costs in, $250 risk a trade. Research only: nothing here trades.", "",
           "| forward trades | wins | net $ | PF | placebo p side / time | status | weeks to 40 |", "|---|---|---|---|---|---|---|",
           f"| {doc['forward_trades']} | {doc['wins']} | {doc['net_usd']:+,.0f} | {pf} | {'-' if p is None else f'{p[0]} / {p[1]}'} | "
           f"{doc['status']} | {doc['weeks_to_card']} |", "",
           f"Watch line (no decision): Crabel stretch ORB {w['trades']} trades, ${w['net_usd']:+,.0f}, PF {w['pf']}.", "",
           "## Decision rule (pre-registered 2026-12-23, before any forward trade)", "",
           f"- Judged at **{D['card_at']} forward trades**: {D['yes_if']} -> a yes/no card for the owner via the lead.",
           f"- Early reject: after >= {D['early_reject']['min_trades']} trades, net <= ${D['early_reject']['net_at_or_below']:,.0f} (-8R).",
           f"- Deadline {D['deadline']}: under {D['card_at']} trades -> judged if >= {D['deadline_min_trades']}, else rejected.",
           "- Rules frozen (frozen.json: d-native's ctx / iter_days / tmpl / od_signals / od_n, the engine and placebo); any edit stops this log.",
           "- Red team (research/foundry/s-opendrive-fwd/RESULT.md): FRAGILE. Selection-adjusted evidence is at luck level and the "
           "2026 profit is one trade, so only these forward days count.", "",
           "## Last forward days", "", "| day | ADR20 | full day |", "|---|---|---|"]
    md += [f"| {x['day']} | {x['adr20']} | {'yes' if x['full_day'] else 'no (skipped)'} |" for x in doc["forward_days"][-15:]] or ["| - | | |"]
    md += ["", "## Forward trades", "", "| day | side | micros | stop pts | exit | R | $ |", "|---|---|---|---|---|---|---|"]
    md += [f"| {t['day']} | {t['side']} | {t['micros']} | {t['stop_pts']} | {t['reason']} | {t['r']} | {t['usd']:+,.0f} |"
           for t in doc["trades"][-30:]] or ["| - | | | | | | |"]
    md += ["", "Re-run nightly: `python -X utf8 research/foundry/s-opendrive-fwd/forward/run.py` (parity: `--parity`)."]
    open(os.path.join(OUT, "FORWARD.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hashes", action="store_true")
    ap.add_argument("--parity", action="store_true")
    ap.add_argument("--freeze", action="store_true", help="write frozen.json ONCE (refuses if it exists)")
    a = ap.parse_args(argv)
    if a.hashes or a.freeze:
        h = hashes()
        print(json.dumps(h, indent=1))
        if a.freeze:
            if os.path.exists(FROZEN_FILE):
                print("frozen.json exists: never re-freeze", file=sys.stderr)
                return 2
            json.dump({"frozen": "2026-12-23", "sha256": h}, open(FROZEN_FILE, "w"), indent=1)
        return 0
    if a.parity:
        ok, got = parity()
        print("parity", "OK" if ok else "FAILED", got, "want", {"OD": PARITY, "ORBC": PARITY_ORBC})
        return 0 if ok else 1
    try:
        doc = build()
    except FrozenRuleError as e:
        print(str(e), file=sys.stderr)
        write({"status": "BROKEN: frozen rule edited", "error": str(e),
               "asof": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")})
        return 2
    write(doc)
    print(f"opening-drive forward ({doc['start']} -> {doc['data_complete_through']}): {doc['forward_trades']} trades "
          f"${doc['net_usd']:+,.0f} {doc['status']} | watch ORB-C {doc['watch_orbc']['trades']} trades "
          f"${doc['watch_orbc']['net_usd']:+,.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
