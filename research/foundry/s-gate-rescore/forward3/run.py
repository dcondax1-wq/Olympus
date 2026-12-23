"""Forward paper log for the CG-1 passes of wave 4 (lane s-gate-rescore, night 12-23). Paper only: no orders, nothing live.

CG-1 passes (research/foundry/s-gate-rescore/RESCORE.md):
  IBX   IB extension in the gap's direction, no news days      (research/foundry/s-ibext, PREREG 043650cd)
  PBIB  d-playbook cell: IB_EXT when the entry is 12:00-14:00  (research/discretion/d-playbook, PREREG 4287fdea)
  PBOD  d-playbook cell: OPEN_DRIVE_A when prior-day VIX change is within +-5%  (same lane)
Same idea as research/foundry/forward2: import each lane's OWN code (never a copy), run it with its pre-registered parameters
on the same bars + the same simulator, count only trades whose trading day is on/after START (2026-12-23, the first day no
lane saw). Each rule's source is sha256-hashed in FROZEN; any edit (or a change to the shared simulator) stops the log
(exit 2, status BROKEN). Decision rule = forward2's DECISION, imported unchanged.

Lane code is read from the repo path; when a lane is not landed on this branch yet, from its pushed branch (git show, pinned
commit) into a temp folder. Data (data/news/events.csv, bars) always from this repo.

    python -X utf8 research/foundry/s-gate-rescore/forward3/run.py            # -> forward.json + FORWARD.md beside this file
    python -X utf8 research/foundry/s-gate-rescore/forward3/run.py --hashes   # diagnostic only; never paste them in to "fix"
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
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools", "quant"), ROOT]
import harness as H  # noqa: E402

START = os.environ.get("FOUNDRY_FWD_START", "2026-12-23")
OUT = os.environ.get("FOUNDRY_FWD_OUT", HERE)
RISK = 250.0
N_PLAC = int(os.environ.get("FOUNDRY_FWD_NPLAC", "1000"))
SEED = 7

LANES = {"ibext": ("research/foundry/s-ibext/run.py", "cfcbf9f3", "night-1223-s-ibext"),
         "playbook": ("research/discretion/d-playbook/run.py", "d63a40a5", "night-1223-d-playbook"),
         "overnight": ("research/foundry/s-overnight/run.py", "0c0bce22", "night-1223-s-overnight"),
         "volbreak": ("research/foundry/s-volbreak/run.py", None, None),
         "combo": ("research/foundry/s-combo/members.py", "c5fc85ec", "night-1223-s-combo")}
FROZEN = {
    "IBX": {"name": "IB extension in the gap's direction, no news days", "lane": "s-ibext", "prereg": "043650cd",
            "params": {"gap": 0.10, "tgt": 2.0, "qty": "250"}, "rate_2021_25": 1.67, "rate_2026": 1.76,
            "rule_sha256": "a01bc95886fe8f762b4ef5c71a3bebe13c8abccc19dec3b659a3546267d16e43"},
    "PBIB": {"name": "IB break at midday (entry 12:00-14:00)", "lane": "d-playbook", "prereg": "4287fdea",
             "params": {"setup": "IB_EXT", "context": "tod", "bin": "1200-1400"}, "rate_2021_25": 0.97, "rate_2026": 0.92,
             "rule_sha256": "99d426b57fd4e4dbd475d9fbb1f2d55f552bf6fd2c013f1029c5e699a7780dd8"},
    "COMBOA": {"name": "s-combo book A: O5 + WVB + S4-5m + ACDC, equal $250 risk", "lane": "s-combo", "prereg": "a3f5f577",
               "params": {"members": ["O5 k=0.5", "WVB k=0.5", "S4-5m deadline=660", "ACDC"]}, "rate_2021_25": 7.12,
               "rate_2026": 6.5, "rule_sha256": "fcb2276a7b0bf94a4794e0a1852f9968a9af6a32a355bf2781efe73107952275"},
    "PBOD": {"name": "Opening drive on a flat-VIX day (prior-day VIX change within +-5%)", "lane": "d-playbook",
             "prereg": "4287fdea", "params": {"setup": "OPEN_DRIVE_A", "context": "vixchg", "bin": "flat"},
             "rate_2021_25": 0.90, "rate_2026": 0.62, "rule_sha256": "51669d964fc86bb2cfa6bec4d546793a6548514ca7b8d75f8f96ccd9e1852c8a"},
}


class FrozenRuleError(RuntimeError):
    pass


def _forward2():
    spec = importlib.util.spec_from_file_location("fwd2_for_fwd3", os.path.join(ROOT, "research", "foundry", "forward2", "run.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


F2 = _forward2()
DECISION = F2.DECISION            # unchanged: 40 trades, net > 0, PF >= 1.15, forward side placebo p < 0.10; early reject; deadline


def _lane_path(key):
    rel, commit, branch = LANES[key]
    p = os.path.join(ROOT, rel)
    if os.path.exists(p):
        return p
    d = tempfile.mkdtemp(prefix=f"fwd3_{key}_")
    sub = os.path.join(d, os.path.dirname(rel))
    os.makedirs(sub, exist_ok=True)
    folder = os.path.dirname(rel)
    for ref in [x for x in (commit, branch and f"origin/{branch}") if x]:
        data = subprocess.run(["git", "-C", ROOT, "archive", ref, folder], capture_output=True).stdout
        if data:
            subprocess.run(["tar", "-x", "-C", d], input=data, check=True)
            return os.path.join(d, rel)
    raise FileNotFoundError(f"{rel}: not in the repo and commit {commit} / branch {branch} not fetched")


def lanes():
    out = {}
    for k in LANES:
        p = _lane_path(k)
        sys.path.insert(0, os.path.dirname(p))
        spec = importlib.util.spec_from_file_location(f"fwd3_lane_{k}", p)
        m = importlib.util.module_from_spec(spec)
        argv, sys.argv = sys.argv, [p]
        try:
            spec.loader.exec_module(m)
        finally:
            sys.argv = argv
        m.ROOT = ROOT          # data/news + bars from this repo even when the code came from a temp copy
        if k == "combo":
            m.FOUNDRY = os.path.join(ROOT, "research", "foundry")   # members re-run ict / orb from this repo
            m.CACHE = tempfile.mkdtemp(prefix="fwd3_combo_cache_")    # never the lane's backtest cache
        out[k] = m
    return out


def _src(obj):
    s = inspect.getsource(obj).replace("\r\n", "\n")
    return "\n".join(line.rstrip() for line in s.split("\n"))


def rule_parts(L, sid):
    if sid == "COMBOA":
        O, V, C = L["overnight"], L["volbreak"], L["combo"]
        R = C._load("scombo_ict", "ict/run.py")
        Ob = C._load("scombo_orb", "orb/orb_run.py")
        return ([O.frame, O.o5, V.ctx, V.stop_trigger, V.qty_for, V.wvb, C.from_regen, R.I.s4_po3, Ob.STRATS["ACDC"][3], Ob.frame],
                {"O5": [r[4] for r in O.RULES if r[0] == "O5"][0], "WVB": [r[4] for r in V.STRATS if r[0] == "WVB"][0],
                 "ACDC": repr(Ob.STRATS["ACDC"][4])})
    if sid == "IBX":
        I = L["ibext"]
        return [I.build, I.signals, I.with_qty, I.sim], {"TICK": I.TICK, "MAIN": I.MAIN}
    P = L["playbook"]
    return [P.build, P.signals, P.tag], {"TICK": P.TICK, "PV": P.PV, "COMM": P.COMM}


def rule_hash(L, sid):
    fns, consts = rule_parts(L, sid)
    blob = "\n#----\n".join(_src(f) for f in fns) + "\n#consts " + repr(sorted(consts.items())) + \
        "\n#params " + repr(sorted(FROZEN[sid]["params"].items()))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def verify(L):
    bad, got = [], {}
    for sid, f in FROZEN.items():
        h = rule_hash(L, sid)
        got[sid] = h
        if h != f["rule_sha256"]:
            bad.append(f"{sid} ({f['name']}): rule source hash {h[:12]} != frozen {f['rule_sha256'][:12]}")
    s = F2.sim_hash()
    got["SIM"] = s
    if s != F2.SIM_SHA256:
        bad.append(f"shared simulator hash {s[:12]} != frozen {F2.SIM_SHA256[:12]}")
    if bad:
        raise FrozenRuleError("A FROZEN RULE WAS EDITED - forward log stopped:\n  " + "\n  ".join(bad))
    return got


# ------------------------------------------------------------------------------------------------ trades per strategy
def _fwd(tr, end):
    d = pd.to_datetime(tr["day"].astype(str)).dt.normalize()
    return tr[((d >= pd.Timestamp(START)) & (d <= end)).to_numpy()].reset_index(drop=True)


def run_ibx(L, end):
    I = L["ibext"]
    b, d = I.build("NQ")
    sig = I.with_qty(I.signals(b, d, **{k: FROZEN["IBX"]["params"][k] for k in ("gap", "tgt")}), "250", H.pv_of("NQ"))
    sig = sig[sig["time"] >= pd.Timestamp(START, tz=H.ET).timestamp() - 86400]
    if len(sig) == 0:
        return pd.DataFrame(), None
    tr = _fwd(I.sim(sig, "NQ"), end)
    p = None
    if len(tr) >= 3:
        s2 = sig[sig["sig_t"].isin(tr["entry_t"] - 300)][["time", "side", "stop", "target", "qty"]]
        p = H.placebo(s2, "NQ", N_PLAC, "direction", seed=SEED, sim_kw={"eod_mod": 955})["p"]
    return tr, p


_PB = {}


def _playbook_all(L):
    if "tr" not in _PB:
        P = L["playbook"]
        b, d = P.build()
        sig = P.signals(b, d)
        sig = sig[sig["time"] >= pd.Timestamp(START, tz=H.ET).timestamp() - 86400]
        rows = []
        for _, s in sig.iterrows():           # the lane simulates every signal on its own (eod 15:55)
            one = pd.DataFrame([s.drop(["setup", "sig_t"]).dropna().to_dict()])
            t = H.simulate(one, "NQ", eod_mod=955)
            if len(t):
                r = t.iloc[0].to_dict()
                r["setup"], r["sig_t"] = s["setup"], s["sig_t"]
                rows.append(r)
        tr = pd.DataFrame(rows)
        if len(tr):
            tr["et"] = pd.to_datetime(tr["entry_t"], unit="s", utc=True).dt.tz_convert(H.ET)
            q = np.clip(np.floor(250.0 / (tr["risk_pts"] * P.PV)), 1, 40)
            tr["qty250"] = q
            tr["usd250"] = (tr["pts"] * P.PV - P.COMM) * q
            tr = P.tag(tr, d, {})
        _PB["tr"] = tr
    return _PB["tr"]


def run_pb(L, end, sid):
    f = FROZEN[sid]["params"]
    tr = _playbook_all(L)
    if len(tr) == 0:
        return pd.DataFrame(), None
    tr = _fwd(tr[(tr.setup == f["setup"]) & (tr[f["context"]].astype(str) == f["bin"])], end)
    tr = tr.assign(usd=tr["usd250"]) if len(tr) else tr
    p = None
    if len(tr) >= 3:
        s2 = pd.DataFrame({"time": tr["sig_t"] + 300, "side": tr["side"], "stop": tr["stop"], "target": tr["target"],
                           "qty": tr["qty250"]})
        p = H.placebo(s2, "NQ", N_PLAC, "direction", seed=SEED, sim_kw={"eod_mod": 955})["p"]
    return tr, p


def _r_of(tr, sym="NQ"):
    return tr["usd"].astype(float) / (tr["risk_pts"].astype(float) * H.pv_of(sym) * tr["qty"].astype(float))


def run_combo(L, end):
    """The book = each member's own code (s-overnight o5, s-volbreak wvb, s-combo from_regen for S4-5m / ACDC), equal $250 risk
    (usd = r x 250, as s-combo's book). A swing trade (WVB) still open at the data end is not counted until it closes."""
    O, V, C = L["overnight"], L["volbreak"], L["combo"]
    last_t = int(H.load_bars("NQ", "5m")["t"].iloc[-1])
    parts = []
    t = H.simulate(O.o5(O.frame("NQ"), "NQ", k=0.5), "NQ")
    parts.append(pd.DataFrame({"day": t["day"], "entry_t": t["entry_t"], "exit_t": t["exit_t"], "side": t["side"],
                               "reason": t.get("reason"), "r": _r_of(t), "member": "O5"}))
    sig = V.wvb("NQ", k=0.5)
    sig = sig[sig["exit_time"] <= last_t]
    t = V.SIM(sig, "NQ")
    parts.append(pd.DataFrame({"day": t["day"], "entry_t": t["entry_t"], "exit_t": t["exit_t"], "side": t["side"],
                               "reason": t.get("reason"), "r": _r_of(t), "member": "WVB"}))
    for lane, mid in (("ict", "S4-5m"), ("orb", "ACDC")):
        t = C.from_regen(lane, mid, "NQ")
        if t is not None and len(t):
            parts.append(t.assign(member=mid)[["day", "entry_t", "exit_t", "side", "reason", "r", "member"]])
    tr = pd.concat(parts, ignore_index=True)
    tr = tr[np.isfinite(tr["r"])]
    tr["usd"] = tr["r"] * RISK
    tr = _fwd(tr.sort_values("entry_t").reset_index(drop=True), end)
    return tr, None          # no single-signal placebo for a book: decided on net / PF; placebo shown as "-"


RUNNERS = {"COMBOA": lambda L, e: run_combo(L, e), "IBX": lambda L, e: run_ibx(L, e), "PBIB": lambda L, e: run_pb(L, e, "PBIB"),
           "PBOD": lambda L, e: run_pb(L, e, "PBOD")}


def build(today=None):
    L = lanes()
    hashes = verify(L)
    end = F2.complete_through()
    out = []
    for sid, f in FROZEN.items():
        tr, p = RUNNERS[sid](L, end)
        rows = [] if len(tr) == 0 else [
            {"day": str(pd.Timestamp(r["day"]).date()), "side": "long" if int(r["side"]) == 1 else "short",
             "reason": str(r.get("reason", "")), "r": None if pd.isna(r.get("r")) else round(float(r["r"]), 3),
             "usd": round(float(r["usd"]), 2)} for _, r in tr.iterrows()]
        x = np.array([r["usd"] for r in rows], float)
        n, net = len(rows), round(float(x.sum()), 2) if rows else 0.0
        pf = F2.pf_of(x) if n else None
        p = None if p is None else round(float(p), 4)
        if sid == "COMBOA":   # a book has no single-signal placebo: net / PF / early-reject / deadline as forward2, then REVIEW
            status, why = F2.decide(n, net, pf, 0.0, today)
            if status == "CARD":
                status, why = "REVIEW", why.replace("placebo p 0.0", "no book placebo") + " (the lead checks member placebos)"
        else:
            status, why = F2.decide(n, net, pf, p, today)
        out.append({"id": sid, "name": f["name"], "lane": f["lane"], "prereg_commit": f["prereg"], "params": f["params"],
                    "rule_sha256": hashes[sid], "forward_trades": n, "wins": int((x > 0).sum()) if n else 0, "net_usd": net,
                    "pf": None if pf is None or (isinstance(pf, float) and math.isinf(pf)) else pf,
                    "pf_all_wins": bool(pf is not None and isinstance(pf, float) and math.isinf(pf)),
                    "placebo_p_side": p, "status": status, "why": why,
                    "prop_note": "intraday, flat 15:55 ET: fits every MFFU account",
                    "rate_per_week": {"2021_25": f["rate_2021_25"], "2026": f["rate_2026"]},
                    "weeks_to_card": {"at_2021_25_rate": F2.weeks_to(f["rate_2021_25"], n),
                                      "at_2026_rate": F2.weeks_to(f["rate_2026"], n)}, "trades": rows[-60:]})
    tot = sum(s["forward_trades"] for s in out)
    return {"id": "foundry_forward3_cg1", "start": START, "data_complete_through": str(end.date()),
            "asof": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "risk_usd": RISK,
            "costs": "$1.90 per micro round trip + 1 tick slippage every fill (harness.simulate, eod 15:55)",
            "decision": DECISION, "sim_sha256": hashes["SIM"], "forward_trades": tot,
            "status": "waiting for the first forward trade" if tot == 0 else "running", "strategies": out,
            "orders": "never: paper log only"}


def write(doc):
    os.makedirs(OUT, exist_ok=True)
    json.dump(doc, open(os.path.join(OUT, "forward.json"), "w", encoding="utf-8"), indent=1, default=str)
    md = [f"# CG-1 passes forward log (paper) - {doc['status']}", ""]
    if doc["status"].startswith("BROKEN"):
        md += ["**STOPPED: a frozen rule was edited.** " + doc.get("error", ""), "",
               "Fix = put the lane's code back exactly as committed; never re-freeze the hashes."]
        open(os.path.join(OUT, "FORWARD.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
        return
    D = doc["decision"]
    md += [f"The 3 strategies that passed CG-1 tonight, on NEW data only: trades on/after **{doc['start']}**, data complete through "
           f"{doc['data_complete_through']}. Same rules, same simulator, costs in, ${doc['risk_usd']:.0f} risk a trade. Nothing here trades.", "",
           "| strategy | lane (PREREG) | forward trades | wins | net $ | PF | placebo p | status | weeks to 40 (2026 rate) |",
           "|---|---|---|---|---|---|---|---|---|"]
    for s in doc["strategies"]:
        pf = "all wins" if s["pf_all_wins"] else ("-" if s["pf"] is None else f"{s['pf']:.2f}")
        md.append(f"| {s['name']} | {s['lane']} ({s['prereg_commit']}) | {s['forward_trades']} | {s['wins']} | {s['net_usd']:+,.0f} | "
                  f"{pf} | {'-' if s['placebo_p_side'] is None else s['placebo_p_side']} | {s['status']} | {s['weeks_to_card']['at_2026_rate']} |")
    md += ["", "## Decision rule (forward2's, imported unchanged; fixed before any forward trade)", "",
           f"- Judged alone at **{D['card_at']} forward trades**: {D['yes_if']} -> a yes/no card for the owner (via the lead). Else rejected for good.",
           f"- Early reject: after >= {D['early_reject']['min_trades']} trades, net <= ${D['early_reject']['net_at_or_below']:,.0f}.",
           f"- Deadline {D['deadline']}: judged on what exists if >= {D['deadline_min_trades']} trades, else rejected (too slow).",
           "- COMBOA is a 4-member book: no single-signal placebo, so at 40 trades it gets REVIEW (lead checks member placebos), "
           "not CARD. WVB holds overnight / weekends: no MFFU account allows it (paper only by design).",
           "- PBIB and IBX share the IB-break setup (daily $ correlation 0.26): if both pass, they count as one idea, not two.",
           "- Slow: ~1-1.8 trades a week each, so 40 trades takes 5-12 months. That is the honest price of proving a small edge.",
           "", "## Frozen rules", "", "| id | PREREG | params | rule sha256 |", "|---|---|---|---|"]
    md += [f"| {s['id']} | {s['prereg_commit']} | {s['params']} | `{s['rule_sha256'][:16]}` |" for s in doc["strategies"]]
    md += ["", f"Shared simulator sha256 `{doc['sim_sha256'][:16]}` (= forward2's). Re-run nightly: "
           "`python -X utf8 research/foundry/s-gate-rescore/forward3/run.py`."]
    open(os.path.join(OUT, "FORWARD.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hashes", action="store_true")
    a = ap.parse_args(argv)
    if a.hashes:
        L = lanes()
        print({sid: rule_hash(L, sid) for sid in FROZEN}, "SIM", F2.sim_hash())
        return 0
    try:
        doc = build()
    except FrozenRuleError as e:
        write({"status": "BROKEN", "error": str(e)})
        print(e)
        return 2
    write(doc)
    print(doc["status"], [(s["id"], s["forward_trades"], s["net_usd"], s["status"]) for s in doc["strategies"]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
