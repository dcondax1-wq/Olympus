"""ATLAS restored with an OPEN trade but not started is loud (find-bot 2026-12-02).

    python -X utf8 -m tests.test_atlas_unmanaged        (~2 s, paper fakes, temp files only)

AccountB.start() reads its state file first (open_t restored: "managed to its exit") and only then returns on a missing
start day / a spec problem, before any adapter exists: that trade had no stop check and no 15:55 flat (only MFFU's 16:10
auto-close), and the only notice was "did not start". Now one alert a day says an open trade is NOT managed (check
NinjaTrader Positions); no order is ever sent. Control: the same start problem with no open trade = no such alert.
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import account_b as AB  # noqa: E402
from tests.test_account_b_start import NOW, FakeBot, eval_block  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  -- {detail}" if detail and not ok else ""), flush=True)


def run(tmp, with_trade):
    path = os.path.join(tmp, f"b_{int(with_trade)}.json")
    first = AB.AccountB(FakeBot(), AB.normalize(eval_block(eval_start="2026-11-18")), state_path=path).start()
    if with_trade:
        et_ = NOW - 1800
        first.open_t = et_
        first.prov[et_] = {"key": "macd_sweep", "short": "MACD", "dir": 1, "qty": 3}
    first.save()
    got = []
    keep = AB.PROBLEM_SENDER
    AB.PROBLEM_SENDER = lambda p: got.append(p) or "sent"
    try:
        fb = FakeBot()
        B = AB.AccountB(fb, AB.normalize(eval_block()), state_path=path).start()      # no eval_start: does not start
    finally:
        AB.PROBLEM_SENDER = keep
    return B, fb, got


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="atlas_unmanaged_")
    try:
        B, fb, got = run(tmp, True)
        um = [p for p in got if p.get("code") == "atlas_unmanaged"]
        check("did not start, trade restored: B has a problem, no adapter", B.problem is not None and B.adapter is None, B.problem)
        check("one 'open trade NOT managed' alert, not soft", len(um) == 1 and um[0].get("soft") is False, got)
        txt = " ".join(str(p.get("body")) for p in fb.pushed) + str(um)
        check("the alert names the trade and says to close it by hand", "LONG 3 MNQ" in txt and "by hand" in txt, txt[:300])
        B2, fb2, got2 = run(tmp, False)
        check("control: no open trade = no unmanaged alert", not [p for p in got2 if p.get("code") == "atlas_unmanaged"], got2)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [n for n, ok in RESULTS if not ok]
    print(f"atlas unmanaged: {len(RESULTS) - len(bad)}/{len(RESULTS)} PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
