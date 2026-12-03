"""The account kill's CLOSEPOSITION names every contract the way the bot's own closes do (find-bot 2026-12-02).

    python -X utf8 -m tests.test_nt_kill_suffix        (~1 s, offline: engine/ninjatrader._FakeNT, Sim101)

NinjaTraderAdapter._kill_account adds the contracts NinjaTrader shows a position on beyond the bot's own (the old 12-26
after the Dec 10 roll, an NQ mini) by their raw position-file name ('MNQ 12-26 Globex', 'MNQ DEC26 Globex') and then
appended nt_close_suffix: with the suffix " Globex" set (the install fix for CLOSEPOSITION) the line read 'MNQ 12-26
Globex Globex', and without it a display-style 'MNQ DEC26 Globex' went out as such. Now the raw name is normalized to
'MNQ 12-26' first, then the suffix: the same spelling as every other close.
"""
from __future__ import annotations

import datetime as dt
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine.ninjatrader import ET, NinjaTraderAdapter, _FakeNT  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  -- {detail}" if detail and not ok else ""), flush=True)


def kill_lines(suffix, pos_file):
    tmp = tempfile.mkdtemp(prefix="nt_killsfx_")
    try:
        folder = os.path.join(tmp, "NinjaTrader 8")
        fake = _FakeNT(folder)
        now = [dt.datetime(2026, 12, 11, 10, 5, tzinfo=ET).timestamp()]       # after the Dec 10 roll: orders on 03-27
        cfg = {"adapter": "ninjatrader", "sym": "NQ", "nt_folder": folder, "params": {"max_micros": 40, "flat_mod": 955},
               "nt_session_from": 480, "nt_max_entries_day": 999, "nt_state_path": os.path.join(tmp, "s.json"),
               "nt_audit_log": os.path.join(tmp, "a.log")}
        if suffix:
            cfg["nt_close_suffix"] = suffix
        ad = NinjaTraderAdapter(cfg, clock=lambda: now[0])
        ad._alert_fn = lambda *a, **k: None
        ad._sleep = lambda s: (fake.process(), now.__setitem__(0, now[0] + s))
        fake._write(f"{pos_file}_Sim101_Position.txt", "LONG;2;25020")       # a contract that is not today's order contract
        sent = []
        orig = ad._send_lines
        ad._send_lines = lambda lines, label: (sent.extend(lines), orig(lines, label))[1]
        ad.kill("account")
        return [ln for ln in sent if ln.startswith("CLOSEPOSITION")]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    c = kill_lines(" Globex", "MNQ 12-26 Globex")
    check("suffix ' Globex': the old contract is closed as 'MNQ 12-26 Globex' (never 'Globex Globex')",
          any(";MNQ 12-26 Globex;" in ln for ln in c) and not any("Globex Globex" in ln for ln in c), str(c))
    c = kill_lines("", "MNQ DEC26 Globex")
    check("no suffix, display-style file 'MNQ DEC26 Globex': closed as 'MNQ 12-26'", any(";MNQ 12-26;" in ln for ln in c), str(c))
    c = kill_lines("", "MNQ 12-26 Globex")
    check("no suffix, 'MNQ 12-26 Globex' file: closed as 'MNQ 12-26'", any(";MNQ 12-26;" in ln for ln in c), str(c))
    bad = [n for n, ok in RESULTS if not ok]
    print(f"nt kill suffix: {len(RESULTS) - len(bad)}/{len(RESULTS)} PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
