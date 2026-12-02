"""find-money 2026-12-02: the ATLAS combo switch (data/combo_50k.json, keyed by the NinjaTrader Name) must never stop silently
when an eval moves to its funded account (a new Name). Claude never writes the switch (a live strategy on a real account = the
owner's phrase), so the move to funded says it, with the one line.

    python -X utf8 -m tests.test_find_money_combofunded      (temp files only)

  a. combo50k.funded_note: on for the eval, off for the funded Name -> the line naming both + the --on command; off for the
     eval / already on for the funded / unreadable -> None
  b. go.to_funded (the Start page "Move Zlarior here (funded)" tap and the console): the say carries the line; the switch file
     is never written
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import combo50k as C  # noqa: E402
from engine import go as G  # noqa: E402
from tests import test_new_accounts as TN  # noqa: E402

RESULTS = []


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + ("" if cond else f"  -> {str(info)[:500]}"), flush=True)


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="fm_combofunded_")
    keep = {k: getattr(G, k) for k in ("CFG", "SECOND_PATH", "ALLOW_PATH", "ACCOUNTS_PATH", "ANCHOR_PATH", "bot_running")}
    keep_sw = C.switch_on_for
    env_keep = os.environ.get("NINJATRADER_FOLDER")
    try:
        root = os.path.join(tmp, "root")
        os.makedirs(os.path.join(root, "data"))
        json.dump({"on": True, "accounts": ["SimEV1"]}, open(os.path.join(root, "data", "combo_50k.json"), "w"))
        n = C.funded_note("SimEV1", "SimSF1", root)
        check("a. on for the eval, off for the funded: one line with both Names + the --on line",
              n and "SimEV1" in n and "SimSF1" in n and "--on --account \"SimSF1\"" in n and "I ACCEPT LIVE RISK" in n, n)
        check("a. not on for the eval -> None", C.funded_note("SimEV9", "SimSF1", root) is None)
        json.dump({"on": True, "accounts": ["SimEV1", "SimSF1"]}, open(os.path.join(root, "data", "combo_50k.json"), "w"))
        check("a. already on for the funded -> None", C.funded_note("SimEV1", "SimSF1", root) is None)
        check("a. no switch file -> None", C.funded_note("SimEV1", "SimSF1", os.path.join(tmp, "nowhere")) is None)

        TN.world(tmp)
        G.bot_running = lambda: False
        C.switch_on_for = lambda name, root=None: str(name) == TN.L50
        sw = os.path.join(C.ROOT, "data", "combo_50k.json")
        before = open(sw, "rb").read() if os.path.exists(sw) else None
        r = G.to_funded(TN.L50, TN.NEW50, "2026-12-04")
        check("b. Move to funded: ok, not armed, the say names the combo stop + the line", r.get("ok") and "combo" in r.get("say", "")
              and TN.NEW50 in str(r.get("combo_note")) and "Not armed" in r["say"], r)
        after = open(sw, "rb").read() if os.path.exists(sw) else None
        check("b. the owner's switch file is never written", before == after)
        C.switch_on_for = lambda name, root=None: False
        G.remove_account(TN.NEW50)
        r2 = G.to_funded(TN.L50, TN.NEW50, "2026-12-04")
        check("b. combo off -> today's say, no line", r2.get("ok") and r2.get("combo_note") is None and "combo" not in r2["say"], r2)
    finally:
        C.switch_on_for = keep_sw
        for k, v in keep.items():
            setattr(G, k, v)
        if env_keep is None:
            os.environ.pop("NINJATRADER_FOLDER", None)
        else:
            os.environ["NINJATRADER_FOLDER"] = env_keep
        shutil.rmtree(tmp, ignore_errors=True)
    n, ok = len(RESULTS), sum(RESULTS)
    print(f"\n{ok}/{n} passed", flush=True)
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
