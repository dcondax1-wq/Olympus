"""Forward paper log for the foundry's four near-misses (day-1221-f-forward). Paper only: no orders, no broker, nothing live.

The wave (2026-12-21) tested 69 published strategies, 0 survived. Four passed most of the gauntlet but failed the wave-wide luck
correction and/or one period. The only honest test left without tuning is NEW data nobody fitted on, so this file re-runs each
lane's OWN signal code with its PRE-REGISTERED parameters on the same bars + same simulator, and counts only trades whose trading
day is on/after START (2026-12-22). Nothing here may change a rule: every rule's source is hashed in FROZEN below and any edit
(lane code, parameter, constant or the shared simulator) stops the log with exit code 2 and status "BROKEN" in forward.json.

    python -X utf8 research/foundry/forward/run.py            # -> forward.json + FORWARD.md (beside this file)
    python -X utf8 research/foundry/forward/run.py --hashes   # print the current hashes (diagnostic; never paste them in to "fix")

Decision rule (pre-registered 2026-12-21, before any forward trade exists): see DECISION below and FORWARD.md.
Env for tests only: QUANT_DATA (fixture bars), FOUNDRY_FWD_START, FOUNDRY_FWD_OUT, FOUNDRY_FWD_NPLAC.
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
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FOUNDRY = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(ROOT, "tools", "quant")]
import harness as H  # noqa: E402  (the same module object every lane imports)

START = os.environ.get("FOUNDRY_FWD_START", "2026-12-22")   # the day after the wave: everything before is the backtest
OUT = os.environ.get("FOUNDRY_FWD_OUT", HERE)
RISK = 250.0                                                # $ risk a trade (size follows the stop), costs in
N_PLAC = int(os.environ.get("FOUNDRY_FWD_NPLAC", "1000"))   # random-side placebo draws on the forward trades
SEED = 7

# ------------------------------------------------------------------------------------------------ the pre-registered decision
DECISION = {
    "card_at": 40,                 # forward trades per strategy
    "yes_if": "net > 0 AND PF >= 1.15 AND forward random-side placebo p < 0.10 (same simulator, 1000 draws)",
    "net_min": 0.0, "pf_min": 1.15, "placebo_p_max": 0.10,
    "early_reject": {"min_trades": 20, "net_at_or_below": -2000.0},   # -8R after >= 20 trades: rejected early, no card
    "deadline": "2027-12-31",      # still < card_at by then: judged on what exists if >= 30 trades, else rejected (too slow)
    "deadline_min_trades": 30,
    "after": "PASS -> a yes/no card for the owner via the lead (paper first; never a live change by itself). "
             "FAIL -> rejected for good (docs/TESTED_AND_REJECTED.md line), never re-tuned or re-tested on the same idea.",
}

# ------------------------------------------------------------------------------------------------ frozen rules (2026-12-21)
# prereg = the lane's PREREG.md commit (written before any run). rule_sha256 = sha256 of the rule's source + constants + the
# pre-registered parameter; sim_sha256 = the shared harness simulator. rate_* = trades/week in the backtest (for the weeks estimate).
FROZEN = {
    "AMD": {"name": "ICT Power of Three / AMD (5m)", "lane": "ict", "prereg": "7bd18bf6", "params": {"deadline": 660},
            "source": "ICT 'Power of Three' (accumulation-manipulation-distribution)",
            "rate_2021_25": 1.76, "rate_2026": 0.82, "rule_sha256": "9feb6175439212fdf416a21474bf1e2acbf04fa54114c3d6091eaf89edcde8cb"},
    "ACDA": {"name": "Fisher ACD A trade (opening range)", "lane": "orb", "prereg": "54fe96c0", "params": {"a_frac": 0.10},
             "source": "M. Fisher, The Logical Trader (2002)",
             "rate_2021_25": 4.25, "rate_2026": 3.84, "rule_sha256": "6418e18aea7a710d965a0bcce613138918ff3e56a4f2545cf8e16f787c4e95b3"},
    "OD": {"name": "Dalton Open-Drive", "lane": "auction", "prereg": "98a17de7", "params": {"param": 0.10},
           "source": "Dalton, Mind over Markets: open types (open-drive)",
           "rate_2021_25": 0.82, "rate_2026": 0.78, "rule_sha256": "5acb04d8f40aebb6da23eb888e4750fcaf719d3095f9f310708ce6edbd654d76"},
    "N4": {"name": "Raschke trend day after the first hour", "lane": "trend", "prereg": "f9bf2e17", "params": {"k": 0.15},
           "source": "Linda Raschke trend-day rules (LBR Group)",
           "rate_2021_25": 0.72, "rate_2026": 0.68, "rule_sha256": "57a18954da49b9f52f04c33336a2b3c3a714d3ae2cbfd9fa2dc309251c2fe15c"},
}
SIM_SHA256 = "81628e917fbf3409e559dac8895387b27cba4ae5f84c4d26371af8eb4eb40e1f"


class FrozenRuleError(RuntimeError):
    pass


# ------------------------------------------------------------------------------------------------ lane modules
_MODS = {}


def _load(name, path):
    if name in _MODS:
        return _MODS[name]
    d = os.path.dirname(path)
    if d not in sys.path:
        sys.path.insert(0, d)
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    _MODS[name] = m
    return m


def lanes(paths=None):
    """The four lanes' own code (paths overridable for the tests' edited copies)."""
    p = {"ict": os.path.join(FOUNDRY, "ict", "run.py"), "orb": os.path.join(FOUNDRY, "orb", "orb_run.py"),
         "auction": os.path.join(FOUNDRY, "auction", "run.py"), "trend": os.path.join(FOUNDRY, "trend", "run_trend.py")}
    p.update(paths or {})
    out = {k: _load(f"fwd_lane_{k}_{abs(hash(v)) % 10**8}", v) for k, v in p.items()}
    out["ict_core"] = out["ict"].I
    return out


# ------------------------------------------------------------------------------------------------ hashing
def _src(obj):
    s = inspect.getsource(obj).replace("\r\n", "\n")
    return "\n".join(line.rstrip() for line in s.split("\n"))


def rule_parts(L, sid):
    """(functions, constants) that define strategy sid. Any change in any of them changes its hash."""
    if sid == "AMD":
        I, R = L["ict_core"], L["ict"]
        return ([I.s4_po3, I.mk_market, I.rng, I.Bars, R.bars, R.sim],
                {"TICK": I.TICK, "RISK": I.RISK, "MAXQ": I.MAXQ, "MAXSTOP": I.MAXSTOP, "EOD": I.EOD, "S4": I.STRATS["S4"][2:5]})
    if sid == "ACDA":
        O = L["orb"]
        return ([O.s_acd, O._acd_events, O._daily_feats, O._rng, O.make_trade, O.end_index, O.walk, O.finish, O.Mkt, O.load,
                 O.frame, O.placebo],
                {"RISK_USD": O.RISK_USD, "FILLBAR": O.FILLBAR, "ACDA": (O.STRATS["ACDA"][4], O.STRATS["ACDA"][6])})
    if sid == "OD":
        A = L["auction"]
        return ([A.build, A._sig, A.sessions, A.session_facts, A.vol_profile, A.tpo_rows],
                {"TICK": A.TICK, "ROW_MAIN": A.ROW_MAIN, "RISK_USD": A.RISK_USD, "QMAX": A.QMAX, "PV": A.PV, "OD": A.RULES["OD"][:2]})
    if sid == "N4":
        T = L["trend"]
        return ([T.n4_trend_day, T.first_hour, T.rth5, T.et_epoch, T.sig_frame],
                {"FLAT": T.FLAT, "N4": [s[4] for s in T.STRATS if s[0] == "N4"][0]})
    raise KeyError(sid)


def rule_hash(L, sid):
    fns, consts = rule_parts(L, sid)
    blob = "\n#----\n".join(_src(f) for f in fns) + "\n#consts " + repr(sorted(consts.items())) + \
        "\n#params " + repr(sorted(FROZEN[sid]["params"].items()))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def sim_hash():
    blob = "\n#----\n".join(_src(f) for f in (H.simulate, H.placebo, H.load_bars, H._arrays, H._ts)) + \
        repr((H.TICK, sorted(H.PV.items()), H.COMM, H.SLIP_TICKS))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def verify(L, frozen=None, sim=None):
    """Raise FrozenRuleError if any rule (or the simulator) differs from the frozen hash. Returns the hashes on success."""
    frozen = frozen or {k: v["rule_sha256"] for k, v in FROZEN.items()}
    bad, got = [], {}
    for sid, want in frozen.items():
        h = rule_hash(L, sid)
        got[sid] = h
        if h != want:
            bad.append(f"{sid} ({FROZEN[sid]['name']}): rule source hash {h[:12]} != frozen {want[:12]}")
    s = sim_hash()
    got["SIM"] = s
    if s != (sim or SIM_SHA256):
        bad.append(f"shared simulator (tools/quant/harness.py simulate/placebo/load_bars): hash {s[:12]} != frozen {(sim or SIM_SHA256)[:12]}")
    if os.environ.get("ORB_FILLBAR", "worst") != "worst":
        bad.append("ORB_FILLBAR is set to a diagnostic mode: the forward log only runs the pre-registered 'worst' fill")
    if bad:
        raise FrozenRuleError("A FROZEN RULE WAS EDITED - forward log stopped (rules may never change after the wave):\n  "
                              + "\n  ".join(bad))
    return got


# ------------------------------------------------------------------------------------------------ trades per strategy
def complete_through():
    """Last trading day whose bars reach 15:55 ET (a later partial day would cut trades short)."""
    b = H.load_bars("NQ", "5m")
    last_day, last_mod = b["day"].iloc[-1], int(b["mod"].iloc[-1])
    if 955 <= last_mod < 18 * 60:
        return pd.Timestamp(last_day)
    days = sorted(set(b["day"]))
    return pd.Timestamp(days[-2]) if len(days) > 1 else pd.Timestamp(last_day)


def _fwd_mask(days, end):
    d = pd.to_datetime(pd.Series(days)).dt.normalize()
    return ((d >= pd.Timestamp(START)) & (d <= end)).to_numpy()


def _rows(tr, usd_col):
    return [{"day": str(pd.Timestamp(r["day"]).date()), "side": "long" if int(r["side"]) == 1 else "short",
             "reason": str(r.get("reason", "")), "r": None if pd.isna(r.get("r")) else round(float(r["r"]), 3),
             "usd": round(float(r[usd_col]), 2)} for _, r in tr.iterrows()]


def _sig_day(times):
    """trading day (18:00 ET starts the next) of signal epochs."""
    et = pd.to_datetime(pd.Series(times).astype(np.int64), unit="s", utc=True).dt.tz_convert(H.ET)
    return (et + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()


def run_amd(L, end, rng_draws):
    I, R = L["ict_core"], L["ict"]
    rows = I.s4_po3(R.bars("NQ"), **FROZEN["AMD"]["params"])
    rows = [s for s, keep in zip(rows, _fwd_mask(_sig_day([s["time"] for s in rows]), end)) if keep]
    tr = R.sim(rows, "NQ")
    tr = tr[_fwd_mask(tr["day"], end)] if len(tr) else tr
    p = R.placebo(rows, "NQ", "direction", n=rng_draws, seed=SEED) if len(tr) else None
    return tr, "usd", p


def run_acda(L, end, rng_draws):
    O = L["orb"]
    m = O.Mkt("NQ", "5m")
    O.PV_CUR = m.pv
    tr = O.frame(O.s_acd(m, a_frac=FROZEN["ACDA"]["params"]["a_frac"], kind="A"), m)
    tr = tr[_fwd_mask(tr["day"], end)].reset_index(drop=True) if len(tr) else tr
    p = O.placebo(m, tr, rng_draws, "side", seed=SEED) if len(tr) else None
    return tr, "usd", p


def run_od(L, end, rng_draws):
    A = L["auction"]
    S = A.sessions("NQ", "5m")
    sig = A.build("NQ", "OD", FROZEN["OD"]["params"]["param"], S, A.ROW_MAIN["NQ"])
    if len(sig) == 0:
        return pd.DataFrame(), "usd", None
    sig = sig[_fwd_mask(_sig_day(sig["time"]), end)].reset_index(drop=True) if isinstance(sig, pd.DataFrame) else \
        pd.DataFrame([s for s, k in zip(sig, _fwd_mask(_sig_day([s["time"] for s in sig]), end)) if k])
    if len(sig) == 0:
        return pd.DataFrame(), "usd", None
    tr = H.simulate(sig, "NQ")
    tr = tr[_fwd_mask(tr["day"], end)] if len(tr) else tr
    p = H.placebo(sig, "NQ", rng_draws, "direction", seed=SEED)["p"] if len(tr) else None
    return tr, "usd", p


def run_n4(L, end, rng_draws):
    T = L["trend"]
    sig = T.n4_trend_day("NQ", **FROZEN["N4"]["params"])
    if len(sig) == 0:
        return pd.DataFrame(), "usd", None
    sig = sig[_fwd_mask(_sig_day(sig["time"]), end)].reset_index(drop=True)
    if len(sig) == 0:
        return pd.DataFrame(), "usd", None
    # the lane sims 1 micro; $250 risk = qty RISK / (stop distance x $/pt) from the entry bar open (same trades, scaled)
    Tt, Oo, *_ = H.arrays("NQ")
    ref = Oo[np.clip(np.searchsorted(Tt, sig["time"].astype(np.int64).to_numpy()), 0, len(Oo) - 1)]
    dist = np.abs(ref - sig["stop"].to_numpy(float))
    sig = sig.assign(qty=np.where(dist > 0, RISK / (np.maximum(dist, 1e-9) * H.pv_of("NQ")), 1.0))
    kw = {"one_at_a_time": True, "eod_mod": T.FLAT}
    tr = H.simulate(sig, "NQ", **kw)
    tr = tr[_fwd_mask(tr["day"], end)] if len(tr) else tr
    p = H.placebo(sig, "NQ", rng_draws, "direction", seed=SEED, sim_kw=kw)["p"] if len(tr) else None
    return tr, "usd", p


RUNNERS = {"AMD": run_amd, "ACDA": run_acda, "OD": run_od, "N4": run_n4}


# ------------------------------------------------------------------------------------------------ decision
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
        return "REJECTED", f"deadline {D['deadline']} passed with only {n} trades (< {D['deadline_min_trades']}): too slow to prove"
    ok = net > D["net_min"] and pf is not None and pf >= D["pf_min"] and p is not None and p < D["placebo_p_max"]
    why = f"{n} trades, net ${net:,.0f}, PF {pf}, placebo p {p}"
    return ("CARD", "passed: " + why + " -> yes/no card for the owner") if ok else ("REJECTED", "failed: " + why + " -> rejected for good")


def weeks_to(rate, have=0):
    need = max(0, DECISION["card_at"] - have)
    return None if not rate else round(need / rate, 1)


def build(today=None, paths=None):
    L = lanes(paths)
    hashes = verify(L)
    end = complete_through()
    out = []
    for sid, f in FROZEN.items():
        tr, col, p = RUNNERS[sid](L, end, N_PLAC)
        rows = _rows(tr, col) if len(tr) else []
        x = np.array([r["usd"] for r in rows], float)
        n, net = len(rows), round(float(x.sum()), 2) if len(rows) else 0.0
        pf = pf_of(x) if n else None
        status, why = decide(n, net, pf, p, today)
        out.append({"id": sid, "name": f["name"], "lane": f["lane"], "source": f["source"], "prereg_commit": f["prereg"],
                    "params": f["params"], "rule_sha256": hashes[sid], "forward_trades": n, "wins": int((x > 0).sum()) if n else 0,
                    "net_usd": net, "pf": None if pf is None or (isinstance(pf, float) and math.isinf(pf)) else pf,
                    "pf_all_wins": bool(pf is not None and isinstance(pf, float) and math.isinf(pf)),
                    "placebo_p_side": p, "status": status, "why": why,
                    "rate_per_week": {"2021_25": f["rate_2021_25"], "2026": f["rate_2026"]},
                    "weeks_to_card": {"at_2021_25_rate": weeks_to(f["rate_2021_25"], n), "at_2026_rate": weeks_to(f["rate_2026"], n)},
                    "trades": rows[-60:]})
    tot = sum(s["forward_trades"] for s in out)
    return {"id": "foundry_forward", "start": START, "data_complete_through": str(end.date()),
            "asof": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "risk_usd": RISK,
            "costs": "$1.90 per micro round trip + 1 tick slippage every fill (each lane's own simulator)",
            "decision": DECISION, "sim_sha256": hashes["SIM"], "forward_trades": tot,
            "status": "waiting for the first forward trade" if tot == 0 else "running",
            "strategies": out, "orders": "never: paper log only"}


# ------------------------------------------------------------------------------------------------ output
def _pf_txt(s):
    return "all wins" if s.get("pf_all_wins") else ("-" if s.get("pf") is None else f"{s['pf']:.2f}")


def write(doc):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "forward.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, default=str)
    D = doc.get("decision", DECISION)
    md = [f"# Foundry forward log (paper) - {doc['status']}", ""]
    if doc.get("status", "").startswith("BROKEN"):
        md += ["**STOPPED: a frozen rule was edited.** " + doc.get("error", ""), "",
               "Fix = put the lane's code back exactly as committed (git log the lane file); never re-freeze the hashes.", ""]
        open(os.path.join(OUT, "FORWARD.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
        return
    md += [f"Forward test of the wave's 4 near-misses on NEW data only: trades on/after **{doc['start']}**, data complete through "
           f"{doc['data_complete_through']}. Same pre-registered rules, same simulator, costs in, ${doc['risk_usd']:.0f} risk a trade. "
           "Research only: nothing here trades.", "",
           "| strategy | lane (PREREG) | forward trades | wins | net $ | PF | placebo p | status | weeks to 40 (2026 rate) |",
           "|---|---|---|---|---|---|---|---|---|"]
    for s in doc["strategies"]:
        w = s["weeks_to_card"]["at_2026_rate"]
        md.append(f"| {s['name']} | {s['lane']} ({s['prereg_commit']}) | {s['forward_trades']} | {s['wins']} | {s['net_usd']:+,.0f} | "
                  f"{_pf_txt(s)} | {'-' if s['placebo_p_side'] is None else s['placebo_p_side']} | {s['status']} | {w} |")
    md += ["", "## Decision rule (pre-registered 2026-12-21, before any forward trade)", "",
           f"- Each strategy is judged alone at **{D['card_at']} forward trades**: {D['yes_if']} -> a yes/no card for the owner "
           "(via the lead). Otherwise rejected for good.",
           f"- Early reject: after >= {D['early_reject']['min_trades']} trades, net <= ${D['early_reject']['net_at_or_below']:,.0f} (-8R).",
           f"- Deadline {D['deadline']}: under {D['card_at']} trades by then -> judged on what exists if >= {D['deadline_min_trades']}, "
           "else rejected (too slow to prove).",
           "- Rules frozen: each rule's source is sha256-hashed (run.py FROZEN); any edit stops this log (exit 2, status BROKEN).",
           "", "## Expected time to a verdict (40 trades)", "",
           "| strategy | trades/week 2021-25 | weeks | trades/week 2026 | weeks |", "|---|---|---|---|---|"]
    for s in doc["strategies"]:
        r, w = s["rate_per_week"], s["weeks_to_card"]
        md.append(f"| {s['name']} | {r['2021_25']} | {w['at_2021_25_rate']} | {r['2026']} | {w['at_2026_rate']} |")
    md += ["", "ACD reaches 40 in about 10 weeks (early March 2027). The other three trade under once a week: about a year, so they "
           "will most likely be judged at the 2027-12-31 deadline on 30-40 trades.", "",
           "## Frozen rules", "", "| strategy | PREREG commit | params | rule sha256 |", "|---|---|---|---|"]
    md += [f"| {s['id']} {s['name']} | {s['prereg_commit']} | {s['params']} | `{s['rule_sha256'][:16]}` |" for s in doc["strategies"]]
    md += ["", f"Shared simulator sha256 `{doc['sim_sha256'][:16]}`. Re-run: `python -X utf8 research/foundry/forward/run.py` (nightly)."]
    open(os.path.join(OUT, "FORWARD.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hashes", action="store_true", help="print the current rule hashes (diagnostic only)")
    a = ap.parse_args(argv)
    if a.hashes:
        L = lanes()
        print(json.dumps({**{sid: rule_hash(L, sid) for sid in FROZEN}, "SIM": sim_hash()}, indent=1))
        return 0
    try:
        doc = build()
    except FrozenRuleError as e:
        print("\n" + "!" * 100 + "\n" + str(e) + "\n" + "!" * 100, file=sys.stderr)
        write({"id": "foundry_forward", "status": "BROKEN: frozen rule edited", "error": str(e),
               "asof": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")})
        return 2
    write(doc)
    print(f"foundry forward ({doc['start']} -> {doc['data_complete_through']}): " + " | ".join(
        f"{s['id']} {s['forward_trades']}tr ${s['net_usd']:+,.0f} {s['status']}" for s in doc["strategies"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
