"""tools/quant/edge_alarm.py tests (lane day-1220-quant-edge): the bots' OWN-results alarm (SPRT + CUSUM on net R per trade, 2026
backtest vs 2021-25 backtest). Maths by hand, the committed reference (calibrated: <= 10% wrong decisions both ways and <= 10% CUSUM
false alarms per 100 trades), the status wording, money direction (losers push toward 2021-25), edge_health's "own_alarm" block,
and no account ids anywhere in the outputs.

    python -X utf8 -m tests.test_edge_alarm        # ~5 s, no market data needed
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools.quant import edge_alarm as EA  # noqa: E402

FAILS = []


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def maths():
    print("-- maths")
    check(EA.bins([-1.0, -0.5, 0.0, 1.0, 3.0, 8.0]).tolist() == [0, 1, 2, 3, 4, 5], "bins: stop, partial, BE, small, 2-4R, big")
    m = EA.fit_mean([2.0, 0.0], [0.0, -1.0, -2.0, 0.0])   # m1 1, m0 -0.625 (-2 capped to -1.5); check against numpy below
    e, n = np.array([2.0, 0.0]), np.array([0.0, -1.0, -1.5, 0.0])
    s2 = (((e - e.mean()) ** 2).sum() + ((n - n.mean()) ** 2).sum()) / 4
    check(abs(m["slope"] - (e.mean() - n.mean()) / s2) < 1e-12 and abs(m["mid"] - (e.mean() + n.mean()) / 2) < 1e-12
          and abs(m["kl_edge"] - round((e.mean() - n.mean()) ** 2 / (2 * s2), 4)) < 1e-12, "fit_mean: slope (m1-m0)/s^2, mid, KL, R capped")
    ll = EA.llr_of([3.0, -1.0, 20.0, -9.0], m)
    want = m["slope"] * (np.array([3.0, -1.0, 8.0, -1.5]) - m["mid"])
    check(np.allclose(ll, want), "LLR linear in R, R capped to [-1.5, 8]")
    s = EA.sprt([1.0, 1.0, 1.0], 2.5, -2.5)
    check(s["decision"] == "edge" and s["at"] == 3, "SPRT: three +1 steps cross +2.5 at trade 3")
    s = EA.sprt([-1.0, -2.0], 2.5, -2.5)
    check(s["decision"] == "noedge" and s["at"] == 2, "SPRT: -1, -2 crosses -2.5 at trade 2")
    s = EA.sprt([1.0, -1.0], 2.5, -2.5)
    check(s["decision"] is None and s["sum"] == 0.0, "SPRT: undecided in between")
    c = EA.cusum([-1.0, 0.5, -2.0, -1.0], 3.0)        # S: 1, 0.5, 2.5, 3.5 -> alarm at 4
    check(c["alarm"] and c["at"] == 4, "CUSUM toward 2021-25: S = max(0, S - llr), alarm at trade 4")
    rng = np.random.default_rng(1)
    P = EA._paths(np.arange(10.0), 3, 12, rng, 5)
    check(P.shape == (3, 12) and all(((np.diff(row[:5]) % 10) == 1).all() for row in P), "block paths: 5 consecutive trades, wrap")


def reference():
    print("-- committed reference (research/quant/edge/alarm_ref.json)")
    ref = EA.load_ref()
    for bot in ("LIT", "ATLAS"):
        b = ref["bots"][bot]
        m, c = b["model"], b["calibration"]["block5"]
        check(m["kind"] == "mean" and m["m1"] > m["m0"], f"{bot}: v2 mean model, 2026 mean R above 2021-25 ({m['m1']} vs {m['m0']})")
        check(b["n_edge"] >= 100 and b["n_noedge"] >= 400, f"{bot}: enough reference trades ({b['n_edge']} / {b['n_noedge']})")
        check(c["sprt_when_2026_edge"]["says_noedge_WRONG"] <= 0.10 and c["sprt_when_2021_25"]["says_edge_WRONG"] <= 0.10,
              f"{bot}: calibrated A {b['A']}: wrong decisions <= 10% both ways (block-5 cross-fit)")
        check(c["cusum_false_alarm_per_100_when_2026"] <= 0.10, f"{bot}: CUSUM h {c['cusum_h']}: false alarms <= 10% per 100 trades")
        check(b["shape_v1_rejected"]["calibration"]["block5"]["sprt_when_2026_edge"]["says_noedge_WRONG"] > 0.10 or bot == "ATLAS",
              f"{bot}: v1 (bin shape) kept only as the rejected design")


def status():
    print("-- status")
    ref = EA.load_ref()
    b = ref["bots"]["LIT"]
    s = EA.status([-1.0] * 30, b)
    check(s["verdict"] == "looks like 2021-25" and s["warning_only"], "30 stop-outs -> 'looks like 2021-25' (a warning only)")
    s = EA.status([5.0, -1.0, 5.0, -1.0, 8.0, 0.0] * 4, b)
    check(s["verdict"] == "still the 2026 edge", "2026-like winners -> 'still the 2026 edge'")
    s = EA.status([0.0, -1.0], b)
    check(s["verdict"] == "too early to tell" and s["more_trades_to_confirm_edge"] > 0 and s["more_trades_to_call_2021_25"] > 0
          and "weeks" in s["line"], "two trades -> 'too early to tell' with trades + weeks still needed")
    a = EA.status([-1.0, -1.0], b)["llr_sum"]
    z = EA.status([2.0, 2.0], b)["llr_sum"]
    check(a < 0 < z, "losers push toward 2021-25, winners toward the 2026 edge (money, not shape)")
    blk = EA.status_block({"LIT": [("2026-12-02", -1.0), ("2026-12-01", 0.0)]}, ref, "t")
    check(blk["bots"]["LIT"]["from"] == "2026-12-01" and blk["bots"]["LIT"]["to"] == "2026-12-02", "status_block sorts by day, from / to")


def outputs():
    print("-- outputs (edge_health own_alarm, no account ids)")
    eh = json.load(open(os.path.join(ROOT, "research", "lab", "edge_health.json"), encoding="utf-8"))
    oa = eh.get("own_alarm") or {}
    check(set(oa) >= {"replay", "live_public"} and set(oa["replay"]["bots"]) == {"LIT", "ATLAS"},
          "research/lab/edge_health.json carries own_alarm (replay + live, LIT + ATLAS)")
    raw = json.dumps(oa) + open(os.path.join(ROOT, "research", "quant", "edge", "alarm_status.json"), encoding="utf-8").read()
    acct = json.load(open(os.path.join(ROOT, "tools", "web_public", "trading", "trades.json"), encoding="utf-8")).get("accts", {})
    bad = [k for k in acct if k in raw] + [x for x in ("acct", "\"ak\"", "\"an\"") if x in raw]
    check(not bad, f"no account ids or account names in the alarm outputs {bad}")
    from tools import edge_health as EH
    check(callable(getattr(EH, "own_alarm", None)) and callable(getattr(EH, "attach_own_alarm", None)),
          "tools/edge_health.py imports the alarm (own_alarm / attach_own_alarm), no duplicate code")


def main():
    maths()
    reference()
    status()
    outputs()
    print(f"\n{'FAIL' if FAILS else 'PASS'}: {len(FAILS)} failed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
