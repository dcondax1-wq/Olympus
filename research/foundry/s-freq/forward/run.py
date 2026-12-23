"""Forward paper log for s-freq BOOK-B (research/foundry/s-freq, PREREG ad36725e): CG-1 pass, 3.6 trades a week. Paper only: no
orders, no broker, nothing live. Pattern = research/foundry/s-ibext-fwd/forward/run.py (frozen hashes, pre-registered decision, nightly).

BOOK-B = d-playbook's five leans (R1 IB break in the gap's direction to 15:45, R2 midday IB break, R3 opening drive after a normal
overnight range, R4 EMA20 pullback after a big overnight range, R5 IB break after a VIX down day), each with the practitioner exit
(R1/R2/R5: stop 1 tick past the other IB side, hold to 15:55; R3: drive stop, hold to 15:55; R4: target the day's swing extreme),
one position at a time (first signal wins, ties in rule order), no high-impact news days, $250 risk (floor(250 / (R x $2)), 1-40
micros), $1.90 a micro + 1 tick every fill. This file imports s-freq's run.py (never a copy) and counts only trades whose trading
day is on/after START. Every rule piece is hashed in FROZEN; any edit stops the log (exit 2, status BROKEN).

    python -X utf8 research/foundry/s-freq/forward/run.py            # -> forward.json + FORWARD.md (nightly)
    python -X utf8 research/foundry/s-freq/forward/run.py --parity   # backtest parity: must reproduce BOOK-B's 4 period nets
    python -X utf8 research/foundry/s-freq/forward/run.py --hashes   # print hashes (diagnostic; never paste them in to "fix")

Decision (pre-registered 2026-12-23, before any forward trade): DECISION below. Env for tests only: FWD_START, FWD_OUT, FWD_NPLAC.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.util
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
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools", "quant")]
import harness as H  # noqa: E402

START = os.environ.get("FWD_START", "2026-12-23")    # the day after the red team: everything before is the backtest
OUT = os.environ.get("FWD_OUT", HERE)
N_PLAC = int(os.environ.get("FWD_NPLAC", "1000"))
PARITY = {"2021-10..2025-12": 25911.0, "2026H1": 212.0, "2026Jul1-Oct16": 903.0, "FRESH Oct17-Dec17": 4703.0}

DECISION = {
    "card_at": 40,
    "yes_if": "net > 0 AND PF >= 1.15 AND forward placebo p < 0.10 for BOTH random side and random time (harness.placebo on the "
              "forward signals only, 1000 draws each)",
    "net_min": 0.0, "pf_min": 1.15, "placebo_p_max": 0.10,
    "early_reject": {"min_trades": 20, "net_at_or_below": -2000.0},
    "deadline": "2027-12-31", "deadline_min_trades": 30,
    "after": "PASS -> a yes/no card for the owner via the lead (paper first; never a live change by itself; live still needs "
             "CLAUDE.md's proof). FAIL -> rejected for good (docs/TESTED_AND_REJECTED.md line), never re-tuned.",
}
FROZEN_FILE = os.path.join(HERE, "frozen.json")
NEWS = os.path.join(ROOT, "data", "news", "events.csv")
NEWS_FROZEN_BEFORE = "2026-12-23"                     # fixed (not START): test runs with FWD_START hash the same rows


class FrozenRuleError(RuntimeError):
    pass


def complete_through():
    b = H.load_bars("NQ", "5m")
    last_day, last_mod = b["day"].iloc[-1], int(b["mod"].iloc[-1])
    if 955 <= last_mod < 18 * 60:
        return pd.Timestamp(last_day)
    days = sorted(set(b["day"]))
    return pd.Timestamp(days[-2]) if len(days) > 1 else pd.Timestamp(last_day)


_X = {}


def lane():
    if "X" not in _X:
        path = os.path.join(FOUNDRY, "s-freq", "run.py")
        d = os.path.dirname(path)
        if d not in sys.path:
            sys.path.insert(0, d)
        spec = importlib.util.spec_from_file_location("sfreq_fwd_run", path)
        m = importlib.util.module_from_spec(spec)
        argv, sys.argv = sys.argv, [path]
        try:
            spec.loader.exec_module(m)
        finally:
            sys.argv = argv
        _X["X"] = m
    return _X["X"]


# ------------------------------------------------------------------------------------------------ hashing
def _src(obj):
    s = inspect.getsource(obj).replace("\r\n", "\n")
    return "\n".join(line.rstrip() for line in s.split("\n"))


def news_history_blob():
    """high-impact rows dated before 2026-12-23 (the rule's past news days). Later rows may be appended by the news job."""
    ev = pd.read_csv(NEWS)
    h = ev[(ev.impact == "high") & (ev.date < NEWS_FROZEN_BEFORE)][["date", "event"]].sort_values(["date", "event"])
    return h.to_csv(index=False)


def parts(X):
    return {
        "rule": ([X.build, X.candidates, X.rule_mask, X.make_sig, X.run_sim], repr((X.MAIN, X.RULES, X.TICK, X.EOD, X.COLS))),
        "simulator": ([H.simulate, H.load_bars, H._arrays, H._ts, H.day_table],
                      repr((H.TICK, sorted(H.PV.items()), H.COMM, H.SLIP_TICKS))),
        "news_history": ([], news_history_blob()),
    }


def hashes(X):
    out = {}
    for k, (fns, consts) in parts(X).items():
        blob = "\n#----\n".join(_src(f) for f in fns) + "\n#consts " + consts
        out[k] = hashlib.sha256(blob.encode("utf-8")).hexdigest()
    return out


def verify(X):
    got = hashes(X)
    frozen = json.load(open(FROZEN_FILE))["sha256"] if os.path.exists(FROZEN_FILE) else None
    if frozen is None:
        raise FrozenRuleError("frozen.json missing: the forward log cannot prove its rules are unchanged")
    bad = [f"{k}: {got.get(k, '?')[:12]} != frozen {v[:12]}" for k, v in frozen.items() if got.get(k) != v]
    if bad:
        raise FrozenRuleError("A FROZEN RULE WAS EDITED - forward log stopped:\n  " + "\n  ".join(bad))
    return got


def book(X):
    """BOOK-B exactly as s-freq main(): candidates from 2021-10-01, rules R1-R5, management B, $250 risk, one position."""
    b, d = X.build("NQ")
    c = X.candidates(b, d)
    c = c[c.day >= pd.Timestamp("2021-10-01")]
    s = X.make_sig(c, X.RULES, X.MAIN, "B", "250", 2.0)
    return b, d, s, X.run_sim(s, "NQ", True)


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


def build(today=None):
    end = complete_through()
    X = lane()
    hs = verify(X)
    b, d, s, tr = book(X)
    last_t = int(b["t"].iloc[-1])
    day = pd.to_datetime(tr["day"]) if len(tr) else pd.Series(dtype="datetime64[ns]")
    keep = ((day >= pd.Timestamp(START)) & (day <= end) & (tr["exit_t"] < last_t)).to_numpy() if len(tr) else np.zeros(0, bool)
    T = tr[keep]
    x = T["usd"].to_numpy(float)
    n, net = int(len(T)), round(float(x.sum()), 2)
    pf = pf_of(x) if n else None
    p = None
    if n >= 3:
        fs = s[pd.to_datetime(s["time"], unit="s", utc=True).dt.tz_convert(H.ET).dt.tz_localize(None).dt.normalize()
               >= pd.Timestamp(START)]
        fs = fs[fs["time"] < last_t]
        cols = ["time", "side", "stop", "target", "qty"]
        p = [H.placebo(fs[cols], "NQ", N_PLAC, m, sim_kw={"eod_mod": 955, "one_at_a_time": True})["p"] for m in ("direction", "time")]
    status, why = decide(n, net, pf, p, today)
    dd = d[(d.index >= pd.Timestamp(START)) & (d.index <= end)]
    days = [{"day": str(k.date()), "gap_adr": None if not np.isfinite(r.adr20) else round(float((r.o - r.pdc) / r.adr20), 3),
             "onr_x": None if not np.isfinite(r.onr20) or r.onr20 <= 0 else round(float(r.onr / r.onr20), 2),
             "vix_chg": None if not np.isfinite(r.vixchg) else round(float(r.vixchg), 3),
             "news_skip": bool(r.news)} for k, r in dd.iterrows()]
    rule_of = s.drop_duplicates("time").set_index("time")["rule"]
    rows = [{"day": str(pd.Timestamp(r.day).date()), "rule": rule_of.get(int(r.entry_t), "?"),
             "side": "long" if r.side == 1 else "short", "micros": int(r.qty),
             "stop_pts": round(float(r.risk_pts), 2), "reason": r.reason, "r": round(float(r.r), 3), "usd": round(float(r.usd), 2)}
            for r in T.itertuples()]
    return {"id": "foundry_forward_s_freq_bookb", "strategy": "s-freq BOOK-B, five d-playbook leans with practitioner exits (PREREG ad36725e)",
            "start": START, "data_complete_through": str(end.date()),
            "asof": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "risk_usd": 250.0,
            "costs": "$1.90 per micro round trip + 1 tick every fill (harness.simulate)", "decision": DECISION, "sha256": hs,
            "forward_trades": n, "wins": int((x > 0).sum()) if n else 0, "net_usd": net,
            "pf": None if pf is None or (isinstance(pf, float) and math.isinf(pf)) else pf,
            "pf_all_wins": bool(pf is not None and isinstance(pf, float) and math.isinf(pf)), "placebo_p_side_time": p,
            "status": status, "why": why, "forward_days": days, "rate_per_week": {"2021_25": 3.6, "2026": 3.6},
            "weeks_to_card": round(max(0, 40 - n) / 3.6, 1),
            "red_team": "research/foundry/s-freq/RESULT.md (Red team section)", "trades": rows[-80:], "orders": "never: paper log only"}


def parity():
    X = lane()
    _, _, _, tr = book(X)
    day = pd.to_datetime(tr["day"])
    got = {nm: round(float(tr.loc[((day >= pd.Timestamp(a)) & (day <= pd.Timestamp(z))).to_numpy(), "usd"].sum()), 0)
           for nm, a, z in H.PERIODS}
    ok = all(abs(got[k] - v) <= 1 for k, v in PARITY.items())
    return ok, got


def write(doc):
    os.makedirs(OUT, exist_ok=True)
    json.dump(doc, open(os.path.join(OUT, "forward.json"), "w", encoding="utf-8"), indent=1, default=str)
    md = [f"# s-freq BOOK-B forward log (paper) - {doc['status']}", ""]
    if str(doc.get("status", "")).startswith("BROKEN"):
        md += ["**STOPPED: a frozen rule was edited.** " + doc.get("error", ""), "",
               "Fix = put the code back exactly as committed; never re-freeze the hashes.", ""]
        open(os.path.join(OUT, "FORWARD.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
        return
    D = doc["decision"]
    pf = "all wins" if doc["pf_all_wins"] else ("-" if doc["pf"] is None else f"{doc['pf']:.2f}")
    p = doc["placebo_p_side_time"]
    md += [f"Forward test of s-freq BOOK-B (five d-playbook leans, practitioner exits, one position at a time; CG-1 pass) on NEW data only: trades on/after "
           f"**{doc['start']}**, data complete through {doc['data_complete_through']}. Same frozen rules, same simulator, costs in, "
           f"$250 risk a trade. Research only: nothing here trades.", "",
           "| forward trades | wins | net $ | PF | placebo p side / time | status | weeks to 40 |", "|---|---|---|---|---|---|---|",
           f"| {doc['forward_trades']} | {doc['wins']} | {doc['net_usd']:+,.0f} | {pf} | {'-' if p is None else f'{p[0]} / {p[1]}'} | "
           f"{doc['status']} | {doc['weeks_to_card']} |", "",
           "## Decision rule (pre-registered 2026-12-23, before any forward trade)", "",
           f"- Judged at **{D['card_at']} forward trades**: {D['yes_if']} -> a yes/no card for the owner via the lead.",
           f"- Early reject: after >= {D['early_reject']['min_trades']} trades, net <= ${D['early_reject']['net_at_or_below']:,.0f} (-8R).",
           f"- Deadline {D['deadline']}: under {D['card_at']} trades -> judged if >= {D['deadline_min_trades']}, else rejected.",
           "- Rules frozen (frozen.json: s-freq's build / candidates / rule_mask / make_sig / run_sim, the simulator, the news days before START); any edit stops this log.",
           "- Red team (research/foundry/s-freq/RESULT.md): the leans were picked by d-playbook on data that ran to 12-22 "
           "(0 of 224 cells significant), so only these forward days are truly unseen.", "",
           "## Last forward days", "", "| day | gap / ADR20 | overnight range / 20d | VIX chg | news skip |", "|---|---|---|---|---|"]
    md += [f"| {x['day']} | {x['gap_adr']} | {x['onr_x']} | {x['vix_chg']} | {'yes' if x['news_skip'] else ''} |"
           for x in doc["forward_days"][-15:]] or ["| - | | | | |"]
    md += ["", "## Forward trades", "", "| day | rule | side | micros | stop pts | exit | R | $ |", "|---|---|---|---|---|---|---|---|"]
    md += [f"| {t['day']} | {t['rule']} | {t['side']} | {t['micros']} | {t['stop_pts']} | {t['reason']} | {t['r']} | {t['usd']:+,.0f} |"
           for t in doc["trades"][-30:]] or ["| - | | | | | | | |"]
    md += ["", "Re-run nightly: `python -X utf8 research/foundry/s-freq/forward/run.py` (parity: `--parity`)."]
    open(os.path.join(OUT, "FORWARD.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hashes", action="store_true")
    ap.add_argument("--parity", action="store_true")
    ap.add_argument("--freeze", action="store_true", help="write frozen.json ONCE (refuses if it exists)")
    a = ap.parse_args(argv)
    if a.hashes or a.freeze:
        h = hashes(lane())
        print(json.dumps(h, indent=1))
        if a.freeze:
            if os.path.exists(FROZEN_FILE):
                print("frozen.json exists: never re-freeze", file=sys.stderr)
                return 2
            json.dump({"frozen": "2026-12-23", "sha256": h}, open(FROZEN_FILE, "w"), indent=1)
        return 0
    if a.parity:
        ok, got = parity()
        print("parity", "OK" if ok else "FAILED", got, "want", PARITY)
        return 0 if ok else 1
    try:
        doc = build()
    except FrozenRuleError as e:
        print(str(e), file=sys.stderr)
        write({"status": "BROKEN: frozen rule edited", "error": str(e),
               "asof": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")})
        return 2
    write(doc)
    print(f"s-freq BOOK-B forward ({doc['start']} -> {doc['data_complete_through']}): {doc['forward_trades']} trades "
          f"${doc['net_usd']:+,.0f} {doc['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
