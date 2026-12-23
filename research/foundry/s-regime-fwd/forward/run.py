"""Forward paper log for RG-MAIN (research/foundry/s-regime, PREREG 17e7c779): the foundry's first WATCH. Paper only: no orders,
no broker, nothing live. Pattern = research/foundry/forward2/run.py (frozen hashes, pre-registered decision, nightly re-run).

RG-MAIN = a fixed pre-session day classifier (gamma sign, prior range / ATR20, 20-day slope, VXN stretch; thresholds frozen from
2021-25 inputs; VXN above its 2021-25 q90 = stand aside) routing 11 TREND members to TREND days and 6 REVERSION members to RANGE days,
$250 risk a trade (r x $250, costs in). This file imports s-regime's regime.py and every member's OWN lane code (never a copy),
lifts the harness data cap (H.END) to the last complete day (data only, no rule), and counts only trades whose trading day is
on/after START. Every rule piece is hashed in FROZEN; any edit stops the log (exit 2, status BROKEN).

    python -X utf8 research/foundry/s-regime-fwd/forward/run.py            # -> forward.json + FORWARD.md (nightly)
    python -X utf8 research/foundry/s-regime-fwd/forward/run.py --parity   # backtest parity: must reproduce RG-MAIN's 4 period nets
    python -X utf8 research/foundry/s-regime-fwd/forward/run.py --hashes   # print hashes (diagnostic; never paste them in to "fix")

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
RISK = 250.0
N_PLAC = int(os.environ.get("FWD_NPLAC", "1000"))
SEED = 7
BACKTEST_END = "2026-12-17"                           # s-regime's H.END
PARITY = {"2021-10..2025-12": 21927.0, "2026H1": 6564.0, "2026Jul1-Oct16": 4973.0, "FRESH Oct17-Dec17": 826.0}

DECISION = {
    "card_at": 40,
    "yes_if": "net > 0 AND PF >= 1.15 AND forward random-day placebo p < 0.10 (day classes permuted over the forward days, "
              "all member trades of those days, 1000 draws)",
    "net_min": 0.0, "pf_min": 1.15, "placebo_p_max": 0.10,
    "early_reject": {"min_trades": 20, "net_at_or_below": -2000.0},
    "deadline": "2027-12-31", "deadline_min_trades": 30,
    "after": "PASS -> a yes/no card for the owner via the lead (paper first; never a live change by itself; the red team's "
             "prop result stands: ~5% eval payout odds at $250/$500 risk). FAIL -> rejected for good "
             "(docs/TESTED_AND_REJECTED.md line), never re-tuned.",
}

FAMILY = {"TREND": ["ACDA", "DUAL", "ZBA5", "auction-OD", "auction-OTD", "WVB", "C6s", "C7s", "C8s", "N5", "s-volume-W5"],
          "REVERSION": ["S4-5m", "S10-5m", "ACDC", "auction-POC", "auction-IBW", "auction-ONI"]}
FAM = {m: f for f, ms in FAMILY.items() for m in ms}
THRESH = {"NR_q33": 0.7884068465560077, "NR_q67": 1.1020650881035239, "ASLOPE_q33": 0.09865924414842506,
          "ASLOPE_q67": 0.19783526449805144, "VXN_q90": 33.05}            # s-regime raw_results.json, full precision (frozen)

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
    """H.END lifted BEFORE any lane loads (s-trend copies it into a module constant at import)."""
    H.END = str(pd.Timestamp(end).date())
    RG = _load("rgf_regime", "s-regime/regime.py")
    return {"RG": RG, "B": RG.B, "V": _load("rgf_volbreak", "s-volbreak/run.py"), "T": _load("rgf_strend", "s-trend/run_strend.py"),
            "TR": _load("rgf_trend", "trend/run_trend.py"), "SV": _load("rgf_svolume", "s-volume/run.py"),
            "ICT": RG.B.lane("ict"), "AUC": RG.B.lane("auction"), "ORB": RG.B.lane("orb")}


# ------------------------------------------------------------------------------------------------ hashing
def _src(obj):
    s = inspect.getsource(obj).replace("\r\n", "\n")
    return "\n".join(line.rstrip() for line in s.split("\n"))


def parts(L):
    RG, B, V, T, TR, SV, I, A, O = (L[k] for k in ("RG", "B", "V", "T", "TR", "SV", "ICT", "AUC", "ORB"))
    n5 = [s for s in TR.STRATS if s[0] == "N5"][0]
    return {
        "classifier": ([RG.ctx_before, RG.features, RG.votes, RG.classify, RG.route], repr(sorted(THRESH.items()))),
        "book": ([RG.from_code, B.gen, B.eq_risk], repr((RG.RISK, B.RISK))),
        "ict": ([I.I.s4_po3, I.I.s10_nyam, I.bars], repr(I.I.EOD)),
        "auction": ([A.sessions, A.session_facts, A.build, A._sig, A.vol_profile, A.tpo_rows, A.single_zones],
                    repr((A.ROW_MAIN, {k: A.RULES[k][:2] for k in ("OD", "OTD", "POC", "IBW", "ONI")}))),
        "orb": ([O.Mkt, O.frame, O.finish, O.walk, O.make_trade, O.end_index, O.stop_entry_oco, O.s_zba5, O._acd_events, O.s_acd,
                 O.s_dual, O._first_candle], repr({k: O.STRATS[k][4] for k in ("ZBA5", "ACDA", "ACDC", "DUAL")})),
        "WVB": ([V.wvb, V.ctx], repr(("k", 0.5))),
        "s-trend": ([T.Mkt, T.finish, T.session_form] + [T.STRATS[k]["fn"] for k in ("C6", "C7", "C8")],
                    repr({k: T.STRATS[k]["main"] for k in ("C6", "C7", "C8")})),
        "N5": ([n5[3]], repr((n5[4], TR.FLAT))),
        "s-volume-W5": ([SV.build, SV.feats, SV.rth_frame, SV.sim], repr((SV.RULES["W5"][:3], SV.SIM))),
        "simulator": ([H.simulate, H.load_bars, H._arrays, H._ts, H.day_table, H.context_1d],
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
def _std(tr, mid, et_col=None):
    if tr is None or len(tr) == 0:
        return pd.DataFrame(columns=["day", "entry_t", "exit_t", "r", "usd", "member"])
    t = tr[tr["r"].notna()].copy()
    if "entry_t" not in t or et_col:
        t["entry_t"] = pd.to_datetime(t["entry_et"], utc=True).map(lambda x: int(x.timestamp()))
        t["exit_t"] = pd.to_datetime(t["exit_et"], utc=True).map(lambda x: int(x.timestamp()))
    o = pd.DataFrame({"day": pd.to_datetime(t["day"]), "entry_t": t["entry_t"].astype(np.int64),
                      "exit_t": t["exit_t"].astype(np.int64), "r": t["r"].astype(float)})
    o["usd"] = o["r"] * RISK
    o["member"] = mid
    return o[o["day"] <= pd.Timestamp(H.END)].reset_index(drop=True)


def member(L, mid):
    RG = L["RG"]
    if mid == "WVB":
        V = L["V"]
        return _std(V.SIM(V.wvb("NQ", k=0.5), "NQ"), mid)
    if mid in ("C6s", "C7s", "C8s"):
        T = L["T"]
        T.END = pd.Timestamp(H.END)
        m = T._fwd_mkt if hasattr(T, "_fwd_mkt") else T.Mkt("NQ")
        T._fwd_mkt = m
        sid = mid[:-1]
        tr, _ = T.run_one(m, sid, T.STRATS[sid]["main"], "s")
        return _std(tr, mid, et_col=True)
    if mid == "N5":
        TR = L["TR"]
        s = [x for x in TR.STRATS if x[0] == "N5"][0]
        return _std(H.simulate(s[3]("NQ", **s[4]), "NQ", one_at_a_time=True, eod_mod=TR.FLAT), mid)
    if mid == "s-volume-W5":
        SV = L["SV"]
        fr = {("NQ", "5m"): SV.feats(SV.rth_frame("NQ")), ("NQ", "1d"): SV.feats(SV.daily_frame("NQ"))}
        return _std(SV.sim(SV.build("NQ", "W5", SV.RULES["W5"][2], fr), "NQ"), mid)
    t = RG.from_code(mid, "NQ")
    return t[["day", "entry_t", "exit_t", "r", "usd", "member"]]


def book(L, end):
    RG = L["RG"]
    allt = pd.concat([member(L, m) for m in FAM], ignore_index=True).sort_values("entry_t").reset_index(drop=True)
    f = RG.features("NQ")
    v = RG.votes(f, {**THRESH, "VIX_q90": 27.482}, "NQ")
    cls = RG.classify(v, "score2")
    return allt, cls, f.join(v)


# ------------------------------------------------------------------------------------------------ decision
def pf_of(x):
    g, l_ = float(x[x > 0].sum()), float(-x[x < 0].sum())
    return None if l_ == 0 and g == 0 else (round(g / l_, 2) if l_ > 0 else math.inf)


def placebo_time(allt, cls, n, seed=SEED):
    """forward random-day null: day classes permuted over the forward days, all member trades of those days."""
    days = pd.Index(sorted(cls.index))
    if len(allt) == 0 or len(days) < 3:
        return None
    want = allt["member"].map(FAM).map({"TREND": "T", "REVERSION": "R"}).to_numpy()
    di = allt["day"].map({d: i for i, d in enumerate(days)}).to_numpy()
    ok = ~pd.isna(di)
    want, di, usd = want[ok], di[ok].astype(int), allt["usd"].to_numpy()[ok]
    lab = cls.reindex(days).fillna("A").to_numpy()
    actual = float(usd[lab[di] == want].sum())
    rng = np.random.default_rng(seed)
    null = np.array([float(usd[rng.permutation(lab)[di] == want].sum()) for _ in range(n)])
    return round(float((1 + (null >= actual).sum()) / (n + 1)), 4)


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


def build(today=None):
    end = complete_through()
    L = lanes(end)
    hs = verify(L)
    allt, cls, feats = book(L, end)
    last_t = int(H.load_bars("NQ", "5m")["t"].iloc[-1])
    fwd_days = cls[(cls.index >= pd.Timestamp(START)) & (cls.index <= end)]
    fa = allt[(allt["day"] >= pd.Timestamp(START)) & (allt["day"] <= end) & (allt["exit_t"] < last_t)]   # closed trades only
    T = L["RG"].route(fa, FAM, fwd_days)
    x = T["usd"].to_numpy(float)
    n, net = int(len(T)), round(float(x.sum()), 2)
    pf = pf_of(x) if n else None
    p = placebo_time(fa, fwd_days, N_PLAC) if n >= 3 else None
    status, why = decide(n, net, pf, p, today)
    rows = [{"day": str(r.day.date()), "member": r.member, "family": FAM[r.member], "r": round(float(r.r), 3),
             "usd": round(float(r.usd), 2)} for r in T.itertuples()]
    days = [{"day": str(d.date()), "class": c, **{k: (None if pd.isna(feats.loc[d, k]) else round(float(feats.loc[d, k]), 4))
                                                  for k in ("GEX", "V", "STRETCH", "NR", "ASLOPE", "S")}}
            for d, c in fwd_days.items()]
    return {"id": "foundry_forward_rg_main", "strategy": "RG-MAIN regime switch (s-regime PREREG 17e7c779)", "start": START,
            "data_complete_through": str(end.date()), "asof": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "risk_usd": RISK, "costs": "$1.90 per micro round trip + 1 tick every fill (each lane's own simulator)",
            "decision": DECISION, "sha256": hs, "forward_trades": n, "wins": int((x > 0).sum()) if n else 0, "net_usd": net,
            "pf": None if pf is None or (isinstance(pf, float) and math.isinf(pf)) else pf,
            "pf_all_wins": bool(pf is not None and isinstance(pf, float) and math.isinf(pf)), "placebo_p_time": p,
            "status": status, "why": why, "forward_days": days, "class_counts": fwd_days.value_counts().to_dict(),
            "rate_per_week": {"2021_25": 3.5, "2026": 3.0}, "weeks_to_card_2026_rate": round(max(0, 40 - n) / 3.0, 1),
            "prop_note": "WVB holds up to 5 days (no MFFU account allows it); the other 16 members are intraday",
            "trades": rows[-80:], "orders": "never: paper log only"}


def parity():
    """the forward machinery on the backtest span must reproduce RG-MAIN's committed period nets."""
    L = lanes(BACKTEST_END)
    allt, cls, _ = book(L, BACKTEST_END)
    T = L["RG"].route(allt, FAM, cls)
    got = {nm: round(float(T[(T["day"] >= pd.Timestamp(a)) & (T["day"] <= pd.Timestamp(b))]["usd"].sum()), 0) for nm, a, b in H.PERIODS}
    ok = all(abs(got[k] - v) <= 1 for k, v in PARITY.items())
    return ok, got


# ------------------------------------------------------------------------------------------------ output
def write(doc):
    os.makedirs(OUT, exist_ok=True)
    json.dump(doc, open(os.path.join(OUT, "forward.json"), "w", encoding="utf-8"), indent=1, default=str)
    md = [f"# RG-MAIN forward log (paper) - {doc['status']}", ""]
    if str(doc.get("status", "")).startswith("BROKEN"):
        md += ["**STOPPED: a frozen rule was edited.** " + doc.get("error", ""), "",
               "Fix = put the code back exactly as committed; never re-freeze the hashes.", ""]
        open(os.path.join(OUT, "FORWARD.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
        return
    D = doc["decision"]
    pf = "all wins" if doc["pf_all_wins"] else ("-" if doc["pf"] is None else f"{doc['pf']:.2f}")
    cc = doc["class_counts"]
    md += [f"Forward test of the foundry's first WATCH (regime switch over 17 members) on NEW data only: trades on/after "
           f"**{doc['start']}**, data complete through {doc['data_complete_through']}. Same frozen rules, same simulators, costs in, "
           f"${doc['risk_usd']:.0f} risk a trade. Research only: nothing here trades.", "",
           "| forward trades | wins | net $ | PF | placebo p (time) | TREND / RANGE / stand-aside days | status | weeks to 40 |",
           "|---|---|---|---|---|---|---|---|",
           f"| {doc['forward_trades']} | {doc['wins']} | {doc['net_usd']:+,.0f} | {pf} | {doc['placebo_p_time'] or '-'} | "
           f"{cc.get('T', 0)} / {cc.get('R', 0)} / {cc.get('A', 0)} | {doc['status']} | {doc['weeks_to_card_2026_rate']} |", "",
           "## Decision rule (pre-registered 2026-12-23, before any forward trade)", "",
           f"- Judged at **{D['card_at']} forward trades**: {D['yes_if']} -> a yes/no card for the owner via the lead.",
           f"- Early reject: after >= {D['early_reject']['min_trades']} trades, net <= ${D['early_reject']['net_at_or_below']:,.0f} (-8R).",
           f"- Deadline {D['deadline']}: under {D['card_at']} trades -> judged if >= {D['deadline_min_trades']}, else rejected.",
           "- Rules frozen (frozen.json: classifier, thresholds, every member lane, the simulator); any edit stops this log.",
           "- Red team (research/foundry/s-regime-fwd/RESULT.md): the backtest profit sits in ~3 trades per period and the "
           "MFFU payout odds are ~5%; this log decides whether the edge exists at all on unseen days.", "",
           "## Last forward days", "", "| day | class | GEX | VXN | stretch | NR | slope | score |", "|---|---|---|---|---|---|---|---|"]
    for d in doc["forward_days"][-15:]:
        md.append(f"| {d['day']} | {d['class']} | {d['GEX']} | {d['V']} | {d['STRETCH']} | {d['NR']} | {d['ASLOPE']} | {d['S']} |")
    md += ["", "## Forward trades", "", "| day | member | family | R | $ |", "|---|---|---|---|---|"]
    md += [f"| {t['day']} | {t['member']} | {t['family']} | {t['r']} | {t['usd']:+,.0f} |" for t in doc["trades"][-30:]] or ["| - | | | | |"]
    md += ["", "Re-run nightly: `python -X utf8 research/foundry/s-regime-fwd/forward/run.py` (parity: `--parity`)."]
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
    print(f"RG-MAIN forward ({doc['start']} -> {doc['data_complete_through']}): {doc['forward_trades']} trades "
          f"${doc['net_usd']:+,.0f} {doc['status']} | days {doc['class_counts']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
