"""AMT / Market Profile battery on other markets (tools/other_markets_battery.py, docs/OTHER_MARKETS.md "Battery") on a
SYNTHETIC NinjaTrader export (tests/synth_nt.py) and NQ's own file (read only).

    python -X utf8 -m tests.test_other_markets_battery        # ~25 s

  a. market numbers: cost = commission + 1 tick each side (NQ = amt.py's $2.90), >= 90% of the session's bars (NQ 70 = amt.py's),
     profile bin / risk window x k (NQ at k = 1: 1 / 4 / 120), estimates flagged
  b. the session loader with NQ's numbers = amt.load(), day by day; profile bins of b points = amt.profile on prices / b
  c. numbers(): amt.py's (and tpo.py's) market numbers inside the block, NQ's back after it, also after an error
  d. coin-flip placebo and eval: the paired placebo's extremes; eval_sim without a cap = amt.eval_sim exactly
  e. the whole chain on a synthetic gold export: json keys, both 2026 halves scored, a verdict per rule, NQ's numbers back
  f. the command line: tools/other_markets.py --battery reaches the battery (MYM, no data = the export steps, exit 2);
     NQ / ES are never re-imported
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import other_markets as OM  # noqa: E402
from tools import other_markets_battery as B  # noqa: E402

RESULTS = []
QUIET = lambda *a, **k: None  # noqa: E731
A = B.AMT


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({info})" if info and not cond else ""), flush=True)


def t_markets():
    nq = B.MARKETS["NQ"]
    check("a. NQ: cost $2.90 = amt.py's COST, 70 of 78 bars, 09:30-15:55 bar opens",
          (nq.cost, nq.min_bars, nq.bars, nq.sess[0], nq.last_min) == (A.COST, 70, 78, 570, 955), (nq.cost, nq.min_bars))
    check("a. NQ at k = 1: profile bin 1.0, risk 4 .. 120 (amt.py's)", B.scaled(nq, 1.0) == {"bin": 1.0, "min_risk": 4.0, "max_risk": 120.0})
    c = {s: B.MARKETS[s].cost for s in ("MGC", "MCL", "M2K", "MYM", "6E", "ZN", "10Y", "ES")}
    check("a. costs = commission + 1 tick each side", c == {"MGC": 4.4, "MCL": 4.4, "M2K": 2.9, "MYM": 2.9, "6E": 4.4, "ZN": 35.93,
                                                            "10Y": 3.9, "ES": 4.4}, c)
    s = {k: (B._hhmm(m.sess[0]), B._hhmm(m.sess[1]), m.min_bars) for k, m in B.MARKETS.items()}
    check("a. sessions: gold 08:20-13:30 (55 bars), crude 09:00-14:30 (59), euro / notes 08:20-15:00 (72), equities 09:30-16:00 (70)",
          s["MGC"] == ("08:20", "13:30", 55) and s["MCL"] == ("09:00", "14:30", 59) and s["6E"] == s["ZN"] == ("08:20", "15:00", 72)
          and s["M2K"] == s["MYM"] == s["ES"] == ("09:30", "16:00", 70), s)
    est = [k for k, m in B.MARKETS.items() if "ESTIMATE" in m.note]
    check("a. commission estimates flagged (MGC, MCL, 6E, M6E, ZN, 10Y), --comm replaces it",
          sorted(est) == sorted(["MGC", "MCL", "6E", "M6E", "ZN", "10Y"]) and B.market("MGC", 1.5).comm == 1.5
          and B.MARKETS["MGC"].comm == 2.40, est)
    g = B.scaled(B.MARKETS["MCL"], 0.0061)
    check("a. crude at k 0.0061: bin 1 tick, risk 0.02 .. 0.73 on the 0.01 grid", g == {"bin": 0.01, "min_risk": 0.02, "max_risk": 0.73}, g)


def t_loader():
    p = os.path.join(ROOT, "data", "NQ_5m.csv")
    nq = B.MARKETS["NQ"]
    same, what = B.same_days(A.load(p), B.load_days(p, nq.sess[0], nq.last_min, nq.min_bars, 1.0))
    check("b. NQ through the session loader = amt.load(), day by day (bars, POC / VAH / VAL, overnight, ADR, prior day)", same, what)
    rng = np.random.default_rng(3)
    lo = 2400 + np.cumsum(rng.normal(0, 0.4, 60)).round(1)
    H, L, V = lo + rng.uniform(0.1, 1.5, 60).round(1), lo, rng.integers(1, 500, 60).astype(float)
    b = 0.2
    poc, vah, val = B.profile(H, L, V, b)
    ref = A.profile(np.round(H / b, 6), np.round(L / b, 6), V)
    check("b. profile on 0.2-point bins = amt.profile on prices / 0.2, inside the range",
          np.allclose((poc, vah, val), np.array(ref) * b) and L.min() - b <= val <= poc <= vah <= H.max() + b)
    check("b. bin 1.0 is amt.profile itself", B.profile(H, L, V, 1.0) == A.profile(H, L, V))


def t_numbers():
    m = B.MARKETS["MCL"]
    sc = B.scaled(m, 0.006)
    tpo, _ = B.tpo_module()
    mods = [A] + ([tpo] if tpo is not None else [])
    before = [{n: getattr(x, n) for n in B.NUMS} for x in mods]
    with B.numbers(m, sc, mods):
        inside = [(x.TICK, x.PV, x.COST, x.MIN_RISK, x.MAX_RISK) for x in mods]
    check("c. inside the block: crude's tick, $ / pt, cost and risk window (amt.py and tpo.py)",
          all(v == (0.01, 100.0, 4.4, sc["min_risk"], sc["max_risk"]) for v in inside), inside)
    check("c. NQ's numbers back after the block", [{n: getattr(x, n) for n in B.NUMS} for x in mods] == before
          and B.nq_numbers_back() and (A.TICK, A.PV, A.COST, A.MIN_RISK, A.MAX_RISK) == (0.25, 2.0, 2.90, 4.0, 120.0))
    try:
        with B.numbers(B.MARKETS["MGC"], B.scaled(B.MARKETS["MGC"], 0.1), mods):
            raise KeyError("boom")
    except KeyError:
        pass
    check("c. NQ's numbers back after an error inside the block", B.nq_numbers_back()
          and (tpo is None or (tpo.TICK, tpo.COST, tpo.COST_MINI) == (0.25, 2.90, 1.468)))


def t_placebo_eval():
    p_good = B.placebo([(10.0, -10.0)] * 20, 500, 1)
    p_bad = B.placebo([(-10.0, 10.0)] * 20, 500, 1)
    check("d. coin-flip placebo: every trade better than its flip -> p = 1 / (seeds + 1); worse -> 1.0",
          p_good == round(1 / 501, 4) and p_bad == 1.0 and B.placebo([], 500) == 1.0, (p_good, p_bad))
    days = A.load()
    T = A.trades(days, "VMIG")
    ds = [x.date for x in days if "2026-01-01" <= x.date <= "2026-06-30"]
    TT = [t for t in T if ds[0] <= t["day"] <= ds[-1]]
    mine = B.eval_sim(TT, ds, 1500.0, 1000.0, 2.0, 2.90, None)
    check("d. eval_sim without a cap = amt.eval_sim (VMIG, 2026 H1, 25K)", mine == A.eval_sim(TT, ds, None, 1500.0, 1000.0) and mine, mine)


def t_chain():
    res = B.selftest(seeds=100, log=QUIET)
    R = res["rules"]
    keys = {"sym", "market", "session", "k", "scaled", "data", "spans", "bar", "seeds", "lanes", "notes", "rules", "summary"}
    check("e. json: market, session, k, scaled numbers, data spans, lanes, rules, summary", keys <= set(res), sorted(keys - set(res)))
    amt_rules = [f"AMT {r}" for r in A.RULES]
    check("e. the 7 AMT rules scored", all(k in R for k in amt_rules), sorted(R))
    span_keys = {"n", "per_wk", "win", "pf", "net", "mo", "dd", "sessions"}
    ok = all(span_keys <= set(R[k]["spans"]["2026H1"]) and span_keys <= set(R[k]["spans"]["2026H2"]) for k in amt_rules
             if R[k]["spans"]["2026H1"].get("n"))
    check("e. both 2026 halves: trades, trades/week, win %, PF, net $, $/month, max DD; trades happened",
          ok and sum(R[k]["spans"]["2026H1"].get("n", 0) for k in amt_rules) > 0)
    check("e. eval 25K / 50K per span, placebo p, Holm p and a verdict with reasons on every rule",
          all("eval25" in R[k] and "2026H1" in R[k]["eval50"] and R[k]["placebo_p"] is not None and "holm_p" in R[k]
              and R[k]["verdict"] in ("PASS", "WEAK", "FAIL") for k in amt_rules)
          and all(r["verdict"] in ("PASS", "WEAK", "FAIL", "NO DATA", "CONTROL") and isinstance(r["why"], list) for r in R.values()))
    check("e. gold numbers in the json: tick 0.10, $10 / pt, cost $4.40, 08:20-13:30 ET, 2021-25 marked not in the export",
          (res["market"]["tick"], res["market"]["pv"], res["market"]["cost"], res["session"]["open"], res["session"]["close"])
          == (0.1, 10.0, 4.4, "08:20", "13:30") and any("2021-25 not in the export" in n for n in res["notes"]))
    tpo, why = B.tpo_module()
    check("e. tonight's TPO rules run when research/edge_1217/tpo.py is there (else a clear skip note)",
          (tpo is not None and any(k.startswith("TPO ") for k in R)) or (tpo is None and why in res["notes"]), why)
    xm, xwhy = B.xmarket_module()
    check("e. the helper's xmarket.py rules (gold: C02, C10) are folded in, their passes_bar = the verdict",
          (xm is None and xwhy in res["notes"]) or (any(k.startswith("XM C02-") for k in R)
                                                     and all((r["verdict"] == "PASS") == bool(r.get("passes_bar"))
                                                             for r in R.values() if r["lane"] == "XM")))
    check("e. NQ's numbers back after the whole battery", B.nq_numbers_back())


def t_cli():
    tmp = tempfile.mkdtemp(prefix="battery-cli-")
    try:
        lines = []
        old = OM.ensure_data
        OM.ensure_data = lambda sym, d, log=print: (lines.append((sym, d)), old(sym, d, log=QUIET))[1]
        try:
            rc = OM.main(["MYM", "--battery", "--data", tmp])
        finally:
            OM.ensure_data = old
        check("f. tools/other_markets.py MYM --battery: the battery, no data -> exit 2 (the export steps)", rc == 2 and lines == [("MYM", tmp)],
              (rc, lines))
        calls, ran = [], []
        OM.ensure_data, run0 = (lambda *a, **k: calls.append(a) or True), B.run
        B.run = lambda *a, **k: ran.append(a[0]) or {}
        try:
            B.main(["NQ"])
            B.main(["ES"])
        finally:
            OM.ensure_data, B.run = old, run0
        check("f. NQ / ES are read as they are: never re-imported from an export", calls == [] and ran == ["NQ", "ES"], (calls, ran))
        msgs = []
        rc_all = B.run_all(tmp, 10, tmp, log=msgs.append)
        check("f. 'all' with no export in the folder -> exit 2 + the export steps", rc_all == 2 and any("NinjaTrader" in m for m in msgs),
              (rc_all, msgs[-1:] if msgs else msgs))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    t_markets()
    t_loader()
    t_numbers()
    t_placebo_eval()
    t_chain()
    t_cli()
    ok = all(RESULTS)
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed" + ("" if ok else "  FAILURES"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
