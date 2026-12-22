"""Forward paper log for Strategy Foundry WAVE 2 (night-1222-s-trend, for the lead). Paper only: no orders, no broker, nothing live.

Wave 2 (2026-12-22) left two MFFU-fitting rules that make money in every backtest period but fail the luck correction / ES:
  C8s  Turtle System 1 rules on 1h bars, MFFU session form (research/foundry/s-trend, PREREG 84f1a39f + addendum A e6b20c47)
  WVBD Williams volatility breakout, single CME session (research/foundry/s-volbreak, PREREG2 e2c99411, run.py --set 2 form)
The only honest test left without tuning is NEW data nobody fitted on. This file imports each lane's OWN code (never a copy),
runs it with its PRE-REGISTERED parameters on the same bars + the same simulator, and counts only trades whose trading day is
on/after START (2026-12-22). Every rule's source is hashed in FROZEN; any edit (lane code, parameter, constant or the shared
simulator) stops the log with exit code 2 and status "BROKEN" in forward.json.

    python -X utf8 research/foundry/forward2/run.py            # -> forward.json + FORWARD.md (beside this file)
    python -X utf8 research/foundry/forward2/run.py --hashes   # print the current hashes (diagnostic; never paste them in to "fix")

Decision rule: DECISION below = the wave-1 forward log's rule (research/foundry/forward/run.py), unchanged, pre-registered here
2026-12-22 before any forward trade exists.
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

START = os.environ.get("FOUNDRY_FWD_START", "2026-12-22")   # the day after wave 2: everything before is the backtest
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

# ------------------------------------------------------------------------------------------------ frozen rules (2026-12-22)
FROZEN = {
    "C8s": {"name": "Turtle System 1 rules on 1h, MFFU session form", "lane": "s-trend", "prereg": "84f1a39f+e6b20c47",
            "params": {"tf": "1h", "n_in": 20, "n_out": 10, "skip_winner": True},
            "source": "Curtis Faith, Way of the Turtle (2007); session form = flat 16:00 ET, re-enter 18:00",
            "rate_2021_25": 3.73, "rate_2026": 3.48, "rule_sha256": "bd11ccefd192f5ec25da6e3fe22b43eac79227371cde9ae2766e1bd56a7823ea"},
    "WVBD": {"name": "Williams volatility breakout, single CME session", "lane": "s-volbreak", "prereg": "e2c99411",
             "params": {"k": 0.5}, "source": "Larry Williams, Long-Term Secrets to Short-Term Trading (1999)",
             "rate_2021_25": 3.57, "rate_2026": 3.83, "rule_sha256": "b17cf18ba906b5ce55ae021b76c03e2cb2fec38bbf8c7732d9bcb4c14ad0bbd7"},
}
SIM_SHA256 = "81628e917fbf3409e559dac8895387b27cba4ae5f84c4d26371af8eb4eb40e1f"   # = the wave-1 forward log's


class FrozenRuleError(RuntimeError):
    pass


# ------------------------------------------------------------------------------------------------ lane modules
_MODS = {}


def _load(name, path):
    """Import a lane file as a module. sys.argv is blanked while it loads: both lanes read flags at import time
    (s-trend argparse, s-volbreak --tf / --set), and the forward log must always load their default 5m / no-flag state."""
    if name in _MODS:
        return _MODS[name]
    d = os.path.dirname(path)
    if d not in sys.path:
        sys.path.insert(0, d)
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    argv = sys.argv
    sys.argv = [path]
    try:
        spec.loader.exec_module(m)
    finally:
        sys.argv = argv
    _MODS[name] = m
    return m


def lanes(paths=None):
    """The two lanes' own code (paths overridable for the tests' edited copies)."""
    p = {"trend": os.path.join(FOUNDRY, "s-trend", "run_strend.py"), "volbreak": os.path.join(FOUNDRY, "s-volbreak", "run.py")}
    p.update(paths or {})
    return {k: _load(f"fwd2_lane_{k}_{abs(hash(v)) % 10**8}", v) for k, v in p.items()}


# ------------------------------------------------------------------------------------------------ hashing
def _src(obj):
    s = inspect.getsource(obj).replace("\r\n", "\n")
    return "\n".join(line.rstrip() for line in s.split("\n"))


def rule_parts(L, sid):
    """(functions, constants) that define strategy sid. Any change in any of them changes its hash."""
    if sid == "C8s":
        T = L["trend"]
        return ([T.Mkt, T.true_range, T.wilder, T.rmax, T.rmin, T.rec, T.turtle, T.finish, T.sess_setup, T.session_form,
                 T.placebos_s],
                {"RISK": T.RISK, "C8": (T.STRATS["C8"]["tf"], T.STRATS["C8"]["main"])})
    if sid == "WVBD":
        V = L["volbreak"]
        return ([V.wvbd, V.ctx_sess, V.stop_trigger_sess, V.qty_for, V.step],
                {"RISK": V.RISK, "TICK": V.TICK, "TF": V.TF, "WVBD": [s[4] for s in V.STRATS2 if s[0] == "WVBD"][0]})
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


def _rows(tr, usd_col, reason_col):
    return [{"day": str(pd.Timestamp(r["day"]).date()), "side": "long" if int(r["side"]) == 1 else "short",
             "reason": str(r.get(reason_col, "")), "r": None if pd.isna(r.get("r")) else round(float(r["r"]), 3),
             "usd": round(float(r[usd_col]), 2)} for _, r in tr.iterrows()]


def _sig_day(times):
    """trading day (18:00 ET starts the next) of signal epochs."""
    et = pd.to_datetime(pd.Series(times).astype(np.int64), unit="s", utc=True).dt.tz_convert(H.ET)
    return (et + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()


def run_c8s(L, end, rng_draws):
    """The lane's own turtle() on the FULL history (its skip-after-winner filter needs the past), then the lane's session form.
    The lane caps its backtest at H.END (2026-12-17) through its module constant END; the forward log lifts that cap to the
    last complete day (data only, no rule). A system trade still open at the data end is not counted until it closes."""
    T = L["trend"]
    T.END = pd.Timestamp(end)
    m = T.Mkt("NQ")
    P = FROZEN["C8s"]["params"]
    tr = T.finish(m, T.turtle(m, P["tf"], P["n_in"], P["n_out"], P["skip_winner"]))
    if len(tr):
        tr = tr[tr["why"] != "OPEN@END"].reset_index(drop=True)
    st, _ = T.session_form(m, tr)
    if len(st) == 0:
        return pd.DataFrame(), "usd", "why", None
    st = st[_fwd_mask(st["day"], end)].reset_index(drop=True)
    p = T.placebos_s(m, st, n=rng_draws, seed=SEED)[0] if len(st) >= 3 else None
    return st, "usd", "why", p


def run_wvbd(L, end, rng_draws):
    V = L["volbreak"]
    sig = V.wvbd("NQ", **FROZEN["WVBD"]["params"])
    if len(sig) == 0:
        return pd.DataFrame(), "usd", "reason", None
    sig = sig[_fwd_mask(_sig_day(sig["time"]), end)].reset_index(drop=True)
    if len(sig) == 0:
        return pd.DataFrame(), "usd", "reason", None
    kw = {"one_at_a_time": True}
    tr = H.simulate(sig, "NQ", **kw)
    tr = tr[_fwd_mask(tr["day"], end)] if len(tr) else tr
    p = H.placebo(sig, "NQ", rng_draws, "direction", seed=SEED, sim_kw=kw)["p"] if len(tr) else None
    return tr, "usd", "reason", p


RUNNERS = {"C8s": run_c8s, "WVBD": run_wvbd}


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
        tr, col, rcol, p = RUNNERS[sid](L, end, N_PLAC)
        rows = _rows(tr, col, rcol) if len(tr) else []
        x = np.array([r["usd"] for r in rows], float)
        n, net = len(rows), round(float(x.sum()), 2) if len(rows) else 0.0
        pf = pf_of(x) if n else None
        p = None if p is None or (isinstance(p, float) and math.isnan(p)) else round(float(p), 4)
        status, why = decide(n, net, pf, p, today)
        out.append({"id": sid, "name": f["name"], "lane": f["lane"], "source": f["source"], "prereg_commit": f["prereg"],
                    "params": f["params"], "rule_sha256": hashes[sid], "forward_trades": n, "wins": int((x > 0).sum()) if n else 0,
                    "net_usd": net, "pf": None if pf is None or (isinstance(pf, float) and math.isinf(pf)) else pf,
                    "pf_all_wins": bool(pf is not None and isinstance(pf, float) and math.isinf(pf)),
                    "placebo_p_side": p, "status": status, "why": why,
                    "prop_note": "fits MFFU (one CME session, flat by 16:05 ET, no weekend)",
                    "rate_per_week": {"2021_25": f["rate_2021_25"], "2026": f["rate_2026"]},
                    "weeks_to_card": {"at_2021_25_rate": weeks_to(f["rate_2021_25"], n), "at_2026_rate": weeks_to(f["rate_2026"], n)},
                    "trades": rows[-60:]})
    tot = sum(s["forward_trades"] for s in out)
    return {"id": "foundry_forward2", "start": START, "data_complete_through": str(end.date()),
            "asof": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "risk_usd": RISK,
            "costs": "$1.90 per micro round trip + 1 tick slippage every fill (each lane's own simulator; C8s: every session piece)",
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
    md = [f"# Foundry wave 2 forward log (paper) - {doc['status']}", ""]
    if doc.get("status", "").startswith("BROKEN"):
        md += ["**STOPPED: a frozen rule was edited.** " + doc.get("error", ""), "",
               "Fix = put the lane's code back exactly as committed (git log the lane file); never re-freeze the hashes.", ""]
        open(os.path.join(OUT, "FORWARD.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
        return
    md += [f"Forward test of wave 2's two MFFU-fitting WATCH / near-miss rules on NEW data only: trades on/after **{doc['start']}**, "
           f"data complete through {doc['data_complete_through']}. Same pre-registered rules, same simulators, costs in, "
           f"${doc['risk_usd']:.0f} risk a trade. Research only: nothing here trades.", "",
           "| strategy | lane (PREREG) | forward trades | wins | net $ | PF | placebo p | status | weeks to 40 (2026 rate) |",
           "|---|---|---|---|---|---|---|---|---|"]
    for s in doc["strategies"]:
        w = s["weeks_to_card"]["at_2026_rate"]
        md.append(f"| {s['name']} | {s['lane']} ({s['prereg_commit']}) | {s['forward_trades']} | {s['wins']} | {s['net_usd']:+,.0f} | "
                  f"{_pf_txt(s)} | {'-' if s['placebo_p_side'] is None else s['placebo_p_side']} | {s['status']} | {w} |")
    md += ["", "## Decision rule (pre-registered 2026-12-22, before any forward trade; same as the wave-1 forward log)", "",
           f"- Each strategy is judged alone at **{D['card_at']} forward trades**: {D['yes_if']} -> a yes/no card for the owner "
           "(via the lead). Otherwise rejected for good.",
           f"- Early reject: after >= {D['early_reject']['min_trades']} trades, net <= ${D['early_reject']['net_at_or_below']:,.0f} (-8R).",
           f"- Deadline {D['deadline']}: under {D['card_at']} trades by then -> judged on what exists if >= {D['deadline_min_trades']}, "
           "else rejected (too slow to prove).",
           "- Rules frozen: each rule's source is sha256-hashed (run.py FROZEN); any edit stops this log (exit 2, status BROKEN).",
           "- Known backtest weakness (why these are forward-only): both lose on ES and miss the deflated-Sharpe bar.",
           "", "## Expected time to a verdict (40 trades)", "",
           "| strategy | trades/week 2021-25 | weeks | trades/week 2026 | weeks |", "|---|---|---|---|---|"]
    for s in doc["strategies"]:
        r, w = s["rate_per_week"], s["weeks_to_card"]
        md.append(f"| {s['name']} | {r['2021_25']} | {w['at_2021_25_rate']} | {r['2026']} | {w['at_2026_rate']} |")
    md += ["", "Both trade 3-4 times a week: about 11 weeks to 40 trades (mid-March 2027).", "",
           "## Frozen rules", "", "| strategy | PREREG commit | params | rule sha256 |", "|---|---|---|---|"]
    md += [f"| {s['id']} {s['name']} | {s['prereg_commit']} | {s['params']} | `{s['rule_sha256'][:16]}` |" for s in doc["strategies"]]
    md += ["", f"Shared simulator sha256 `{doc['sim_sha256'][:16]}`. Re-run: `python -X utf8 research/foundry/forward2/run.py` (nightly)."]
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
        write({"id": "foundry_forward2", "status": "BROKEN: frozen rule edited", "error": str(e),
               "asof": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")})
        return 2
    write(doc)
    print(f"foundry forward2 ({doc['start']} -> {doc['data_complete_through']}): " + " | ".join(
        f"{s['id']} {s['forward_trades']}tr ${s['net_usd']:+,.0f} {s['status']}" for s in doc["strategies"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
