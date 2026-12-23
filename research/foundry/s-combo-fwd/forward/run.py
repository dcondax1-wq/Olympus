"""Forward paper log for s-combo book A (O5 + WVB + S4-5m + ACDC, PREREG a3f5f577) and its intraday neighbour A- (O5 + S4-5m +
ACDC). Paper only: no orders, no broker, nothing live. Pattern = research/foundry/s-regime-fwd/forward/run.py (frozen hashes,
pre-registered decision, nightly re-run, --parity).

Each member is produced by its OWN lane code (never a copy, never the lanes' stored CSVs): s-overnight o5(), s-volbreak wvb(),
ict s4_po3(), orb s_acd(kind="C"); $250 risk a trade (net $ / $ at risk x 250, costs in as each lane simulates them). The harness
data cap (H.END) is lifted to the last complete day (data only, no rule) and only trades whose trading day is on/after START and
that have closed are counted. Every rule piece is hashed in FROZEN; any edit stops the log (exit 2, status BROKEN).

    python -X utf8 research/foundry/s-combo-fwd/forward/run.py            # -> forward.json + FORWARD.md (nightly)
    python -X utf8 research/foundry/s-combo-fwd/forward/run.py --parity   # backtest parity: must reproduce A and A- period nets
    python -X utf8 research/foundry/s-combo-fwd/forward/run.py --hashes   # print hashes (diagnostic; never paste them in to "fix")

Decision (pre-registered 2026-12-23, before any forward trade): DECISION below, judged separately for A and A-.
Env for tests only: FWD_START, FWD_OUT, FWD_NPLAC.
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

START = os.environ.get("FWD_START", "2026-12-23")    # the day of the red team: everything before is the backtest
OUT = os.environ.get("FWD_OUT", HERE)
RISK = 250.0
N_PLAC = int(os.environ.get("FWD_NPLAC", "1000"))
SEED = 7
BACKTEST_END = "2026-12-17"                           # s-combo's H.END
BOOKS = {"A": ["O5", "WVB", "S4-5m", "ACDC"], "A-": ["O5", "S4-5m", "ACDC"]}
PARITY = {"A": {"2021-10..2025-12": 57311.0, "2026H1": 1124.0, "2026Jul1-Oct16": 2278.0, "FRESH Oct17-Dec17": 1656.0},
          "A-": {"2021-10..2025-12": 33480.0, "2026H1": 2473.0, "2026Jul1-Oct16": 1110.0, "FRESH Oct17-Dec17": 1494.0}}
RATE_2026 = {"A": 6.7, "A-": 3.2}                     # trades a week in 2026 (s-combo RESULT.md)

DECISION = {
    "card_at": 40,
    "yes_if": "net > 0 AND PF >= 1.15 AND forward random-side placebo p < 0.10 (each forward trade rebuilt with a random "
              "side, same entry bar, stop distance, target and exit, 1000 draws)",
    "net_min": 0.0, "pf_min": 1.15, "placebo_p_max": 0.10,
    "early_reject": {"min_trades": 20, "net_at_or_below": -2000.0},
    "deadline": "2027-12-31", "deadline_min_trades": 30,
    "after": "PASS -> a yes/no card for the owner via the lead (paper first; never a live change by itself; the red team's "
             "MFFU result stands). FAIL -> rejected for good (docs/TESTED_AND_REJECTED.md line), never re-tuned. "
             "A and A- are judged separately, each at its own 40th forward trade.",
}

FROZEN_FILE = os.path.join(HERE, "frozen.json")


class FrozenRuleError(RuntimeError):
    pass


# ------------------------------------------------------------------------------------------------ data end + lane modules
def complete_through():
    b = H.load_bars("NQ", "5m")
    last_day, last_mod = b["day"].iloc[-1], int(b["mod"].iloc[-1])
    if 955 <= last_mod < 18 * 60:
        return pd.Timestamp(last_day)
    days = sorted(set(b["day"]))
    return pd.Timestamp(days[-2]) if len(days) > 1 else pd.Timestamp(last_day)


_MODS = {}


def _load(name, rel):
    if name in _MODS:
        return _MODS[name]
    path = os.path.join(FOUNDRY, rel)
    d = os.path.dirname(path)
    if d not in sys.path:
        sys.path.insert(0, d)
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    argv, sys.argv = sys.argv, [path]          # lanes read flags at import: always their default no-flag state
    try:
        spec.loader.exec_module(m)
    finally:
        sys.argv = argv
    _MODS[name] = m
    return m


def lanes(end):
    """H.END lifted BEFORE any lane loads (lanes may copy it at import)."""
    H.END = str(pd.Timestamp(end).date())
    return {"ON": _load("scf_overnight", "s-overnight/run.py"), "V": _load("scf_volbreak", "s-volbreak/run.py"),
            "ICT": _load("scf_ict", "ict/run.py"), "ORB": _load("scf_orb", "orb/orb_run.py")}


# ------------------------------------------------------------------------------------------------ hashing
def _src(obj):
    s = inspect.getsource(obj).replace("\r\n", "\n")
    return "\n".join(line.rstrip() for line in s.split("\n"))


def parts(L):
    ON, V, R, O = L["ON"], L["V"], L["ICT"], L["ORB"]
    I = R.I
    return {
        "book": ([member, book, eq_risk], repr((RISK, sorted((k, tuple(v)) for k, v in BOOKS.items())))),
        "O5": ([ON.frame, ON.o5, ON.row, ON.sig_df], repr((ON.TK, ON.RULES[[r[0] for r in ON.RULES].index("O5")][4]))),
        "WVB": ([V.wvb, V.ctx, V.stop_trigger, V.qty_for, V.step], repr((V.TF, V.TICK, V.RISK, "k", 0.5))),
        "S4-5m": ([I.s4_po3, I.mk_market, I.rng, I.Bars, R.bars], repr((I.EOD, I.MAXSTOP, I.MAXQ, I.RISK, I.TICK, 660))),
        "ACDC": ([O.Mkt, O.load, O.frame, O.finish, O.walk, O.make_trade, O.end_index, O._rng, O._acd_events, O.s_acd,
                  O._daily_feats], repr((O.STRATS["ACDC"][4], O.RISK_USD, O.FILLBAR))),
        "simulator": ([H.simulate, H.load_bars, H._arrays, H._ts, H.day_table],
                      repr((H.TICK, sorted(H.PV.items()), H.COMM, H.SLIP_TICKS))),
    }


def hashes(L):
    out = {}
    for k, (fns, consts) in parts(L).items():
        blob = "\n#----\n".join(_src(f) for f in fns) + "\n#consts " + consts
        out[k] = hashlib.sha256(blob.encode("utf-8")).hexdigest()
    return out


def verify(L):
    got = hashes(L)
    frozen = json.load(open(FROZEN_FILE))["sha256"] if os.path.exists(FROZEN_FILE) else None
    if frozen is None:
        raise FrozenRuleError("frozen.json missing: the forward log cannot prove its rules are unchanged")
    bad = [f"{k}: {got.get(k, '?')[:12]} != frozen {v[:12]}" for k, v in frozen.items() if got.get(k) != v]
    if bad:
        raise FrozenRuleError("A FROZEN RULE WAS EDITED - forward log stopped:\n  " + "\n  ".join(bad))
    return got


# ------------------------------------------------------------------------------------------------ member trades (lane code)
def eq_risk(tr, mid, sym="NQ"):
    """s-combo members.py: r = net $ / ($ at risk = risk_pts x $/pt x qty); $ = r x 250."""
    if tr is None or len(tr) == 0:
        return pd.DataFrame(columns=["day", "entry_t", "exit_t", "side", "risk_pts", "target_pts", "reason", "r", "usd", "member"])
    t = tr[np.isfinite(tr["r"])].copy()
    risk_usd = t["risk_pts"].astype(float) * H.pv_of(sym) * t["qty"].astype(float)
    o = pd.DataFrame({"day": pd.to_datetime(t["day"]), "entry_t": t["entry_t"].astype(np.int64), "exit_t": t["exit_t"].astype(np.int64),
                      "side": t["side"].astype(int), "risk_pts": t["risk_pts"].astype(float),
                      "target_pts": ((t["target"] - t["entry"]).abs() if "target" in t else np.nan),
                      "reason": t["reason"].astype(str), "r": t["usd"].astype(float) / risk_usd})
    o = o[np.isfinite(o["r"]) & (o["day"] <= pd.Timestamp(H.END))]
    o["usd"] = o["r"] * RISK
    o["member"] = mid
    return o.sort_values("entry_t").reset_index(drop=True)


def member(L, mid):
    if mid == "O5":
        ON = L["ON"]
        return eq_risk(H.simulate(ON.o5(ON.frame("NQ"), "NQ", k=0.50), "NQ"), mid)
    if mid == "WVB":
        V = L["V"]
        return eq_risk(H.simulate(V.wvb("NQ", k=0.5), "NQ", one_at_a_time=True), mid)
    if mid == "S4-5m":
        R = L["ICT"]
        return eq_risk(H.simulate(pd.DataFrame(R.I.s4_po3(R.bars("NQ"), deadline=660)), "NQ", eod_mod=R.I.EOD), mid)
    if mid == "ACDC":
        O = L["ORB"]
        m = O.Mkt("NQ", "5m")
        O.PV_CUR = m.pv
        st = O.STRATS["ACDC"]
        return eq_risk(O.frame(st[3](m, st[4]), m), mid)
    raise KeyError(mid)


def book(L):
    allm = {m: member(L, m) for m in BOOKS["A"]}
    return {k: pd.concat([allm[m] for m in ms], ignore_index=True).sort_values("entry_t").reset_index(drop=True)
            for k, ms in BOOKS.items()}


# ------------------------------------------------------------------------------------------------ decision
def pf_of(x):
    g, l_ = float(x[x > 0].sum()), float(-x[x < 0].sum())
    return None if l_ == 0 and g == 0 else (round(g / l_, 2) if l_ > 0 else math.inf)


def placebo_side(T, n, seed=SEED):
    """forward random-side null: every forward trade rebuilt with a random side (same entry bar, stop distance, target
    distance, planned exit). Planned exit = the trade's own exit; a STOP / TARGET exit bar stays inside the window (+1 bar) so the
    rebuild with the real side reproduces the trade. p compares the null with that rebuild (same machinery both sides)."""
    if len(T) < 3:
        return None
    sig = pd.DataFrame({"time": T["entry_t"].to_numpy(np.int64), "side": T["side"].to_numpy(int),
                        "stop_pts": T["risk_pts"].to_numpy(float), "target_pts": T["target_pts"].to_numpy(float),
                        "exit_time": (T["exit_t"] + np.where(T["reason"].isin(["STOP", "TARGET"]), 300, 0)).to_numpy(np.int64)})
    base = H.simulate(sig, "NQ")
    eq = lambda tr: float((tr["usd"] / (tr["risk_pts"] * 2.0 * tr["qty"]) * RISK).sum()) if len(tr) else 0.0
    actual = eq(base)
    rng = np.random.default_rng(seed)
    null = []
    for _ in range(n):
        p = sig.copy()
        p["side"] = rng.choice([-1, 1], len(p))
        null.append(eq(H.simulate(p, "NQ")))
    null = np.array(null)
    return {"p": round(float((1 + (null >= actual).sum()) / (n + 1)), 4), "rebuilt_actual_side": round(actual, 0), "actual": round(float(T["usd"].sum()), 0)}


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
    ok = net > D["net_min"] and pf is not None and pf >= D["pf_min"] and p is not None and p < D["placebo_p_max"]
    why = f"{n} trades, net ${net:,.0f}, PF {pf}, placebo p {p}"
    return ("CARD", "passed: " + why) if ok else ("REJECTED", "failed: " + why + " -> rejected for good")


def judge(T, today=None):
    """first 40 forward trades only (the decision is taken at the 40th; later trades are shown but do not change it)."""
    T = T.sort_values("entry_t").reset_index(drop=True)
    J = T.iloc[:DECISION["card_at"]]
    x = J["usd"].to_numpy(float)
    n, net = int(len(J)), round(float(x.sum()), 2)
    pf = pf_of(x) if n else None
    pl = placebo_side(J, N_PLAC) if n >= DECISION["card_at"] else None
    status, why = decide(n, net, None if pf is None or (isinstance(pf, float) and math.isinf(pf)) else pf,
                         pl["p"] if pl else None, today)
    if n >= DECISION["card_at"] and pf is not None and isinstance(pf, float) and math.isinf(pf):
        status, why = decide(n, net, 99.0, pl["p"] if pl else None, today)
    return {"forward_trades": int(len(T)), "judged_trades": n, "wins": int((x > 0).sum()) if n else 0, "net_usd": net,
            "net_usd_all": round(float(T["usd"].sum()), 2),
            "pf": None if pf is None or (isinstance(pf, float) and math.isinf(pf)) else pf,
            "pf_all_wins": bool(pf is not None and isinstance(pf, float) and math.isinf(pf)), "placebo": pl,
            "status": status, "why": why}


def build(today=None):
    end = complete_through()
    L = lanes(end)
    hs = verify(L)
    B = book(L)
    last_t = int(H.load_bars("NQ", "5m")["t"].iloc[-1])
    doc = {"id": "foundry_forward_s_combo", "strategy": "s-combo book A (PREREG a3f5f577) + neighbour A- (cap 0.20)",
           "start": START, "data_complete_through": str(end.date()),
           "asof": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "risk_usd": RISK,
           "costs": "$1.90 per micro round trip + 1 tick every fill (each lane's own simulator)", "decision": DECISION,
           "sha256": hs, "books": {}, "orders": "never: paper log only",
           "prop_note": "WVB (in A only) holds overnight and over weekends: no MFFU account allows it; A- is intraday."}
    for k, T in B.items():
        F = T[(T["day"] >= pd.Timestamp(START)) & (T["day"] <= end) & (T["exit_t"] < last_t)]
        j = judge(F, today)
        j["members"] = BOOKS[k]
        j["by_member"] = F.groupby("member")["usd"].agg(["size", "sum"]).round(0).to_dict("index")
        j["weeks_to_card_2026_rate"] = round(max(0, DECISION["card_at"] - j["judged_trades"]) / RATE_2026[k], 1)
        j["trades"] = [{"day": str(r.day.date()), "member": r.member, "side": int(r.side), "reason": r.reason,
                        "r": round(float(r.r), 3), "usd": round(float(r.usd), 2)} for r in F.itertuples()][-80:]
        doc["books"][k] = j
    return doc


def parity():
    """the forward machinery on the backtest span must reproduce s-combo's committed A and A- period nets."""
    L = lanes(BACKTEST_END)
    B = book(L)
    got, ok = {}, True
    for k, T in B.items():
        got[k] = {nm: round(float(T[(T["day"] >= pd.Timestamp(a)) & (T["day"] <= pd.Timestamp(b))]["usd"].sum()), 0)
                  for nm, a, b in H.PERIODS}
        ok &= all(abs(got[k][nm] - v) <= 1 for nm, v in PARITY[k].items())
    return ok, got


# ------------------------------------------------------------------------------------------------ output
def write(doc):
    os.makedirs(OUT, exist_ok=True)
    json.dump(doc, open(os.path.join(OUT, "forward.json"), "w", encoding="utf-8"), indent=1, default=str)
    st = " / ".join(f"{k} {v['status']}" for k, v in doc.get("books", {}).items()) or doc.get("status", "")
    md = [f"# s-combo forward log (paper) - {st}", ""]
    if str(doc.get("status", "")).startswith("BROKEN"):
        md += ["**STOPPED: a frozen rule was edited.** " + doc.get("error", ""), "",
               "Fix = put the code back exactly as committed; never re-freeze the hashes.", ""]
        open(os.path.join(OUT, "FORWARD.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
        return
    D = doc["decision"]
    md += [f"Forward test of s-combo's CG-1 passes on NEW data only: trades on/after **{doc['start']}**, data complete through "
           f"{doc['data_complete_through']}. Same frozen lane code, same simulators, costs in, ${doc['risk_usd']:.0f} risk a trade. "
           "Research only: nothing here trades.", "",
           "| book | members | forward trades | wins | net $ | PF | placebo p (side) | status | weeks to 40 |",
           "|---|---|---|---|---|---|---|---|---|"]
    for k, b in doc["books"].items():
        pf = "all wins" if b["pf_all_wins"] else ("-" if b["pf"] is None else f"{b['pf']:.2f}")
        md.append(f"| {k} | {' + '.join(b['members'])} | {b['forward_trades']} | {b['wins']} | {b['net_usd_all']:+,.0f} | {pf} | "
                  f"{(b['placebo'] or {}).get('p', '-')} | {b['status']} | {b['weeks_to_card_2026_rate']} |")
    md += ["", "## Decision rule (pre-registered 2026-12-23, before any forward trade)", "",
           f"- Judged at **{D['card_at']} forward trades** (each book on its own): {D['yes_if']} -> a yes/no card for the owner via the lead.",
           f"- Early reject: after >= {D['early_reject']['min_trades']} trades, net <= ${D['early_reject']['net_at_or_below']:,.0f} (-8R).",
           f"- Deadline {D['deadline']}: under {D['card_at']} trades -> judged if >= {D['deadline_min_trades']}, else rejected.",
           "- Rules frozen (frozen.json: every member's lane code, the book, the simulator); any edit stops this log.",
           "- Red team (research/foundry/s-combo-fwd/RESULT.md): see its verdicts; this log decides whether the edge exists on unseen days.",
           "- WVB (A only) holds overnight / weekends: A cannot run on any MFFU account; A- can.", ""]
    for k, b in doc["books"].items():
        md += [f"## {k} forward trades", "", "| day | member | side | exit | R | $ |", "|---|---|---|---|---|---|"]
        md += [f"| {t['day']} | {t['member']} | {'long' if t['side'] == 1 else 'short'} | {t['reason']} | {t['r']} | {t['usd']:+,.0f} |"
               for t in b["trades"][-30:]] or ["| - | | | | | |"]
        md.append("")
    md += ["Re-run nightly: `python -X utf8 research/foundry/s-combo-fwd/forward/run.py` (parity: `--parity`)."]
    open(os.path.join(OUT, "FORWARD.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hashes", action="store_true")
    ap.add_argument("--parity", action="store_true")
    ap.add_argument("--freeze", action="store_true", help="write frozen.json ONCE (refuses if it exists)")
    a = ap.parse_args(argv)
    if a.hashes or a.freeze:
        L = lanes(complete_through())
        h = hashes(L)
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
    print(f"s-combo forward ({doc['start']} -> {doc['data_complete_through']}): " +
          " | ".join(f"{k} {b['forward_trades']} trades ${b['net_usd_all']:+,.0f} {b['status']}" for k, b in doc["books"].items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
