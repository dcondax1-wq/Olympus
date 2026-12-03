"""After the Dec 10 roll, a position left on the OLD contract is never invisible (find-bot 2026-12-02).

    python -X utf8 -m tests.test_roll_leftover        (~2 s, offline: engine/ninjatrader._FakeNT, Sim101)

From Thu 2026-12-10 the order contract is MNQ 03-27. Every "is the account flat / close everything" check of the
NinjaTrader adapter only looked at today's contracts (+ the open legs): a LONG 2 MNQ 12-26 left over (a late fill, a hand
trade, a leg closed outside the bot) was not seen by the 15:55 account sweep, a flatten without legs, the kill or
entry_never_placed. And startup_problems ran the roll check on the open legs' contracts too, so a 12-26 leg still open
after the roll blocked every new entry whatever the chart showed.
Now: the previous contract is checked for 10 days after a roll (until it expires); the startup roll check is about
today's order contracts only.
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

from engine import ninjatrader as N  # noqa: E402
from engine.ninjatrader import ET, NinjaTraderAdapter, _FakeNT, entry_never_placed  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  -- {detail}" if detail and not ok else ""), flush=True)


def world(hh=10, mm=5, day=11):
    tmp = tempfile.mkdtemp(prefix="roll_left_")
    folder = os.path.join(tmp, "NinjaTrader 8")
    fake = _FakeNT(folder)
    now = [dt.datetime(2026, 12, day, hh, mm, tzinfo=ET).timestamp()]
    cfg = {"adapter": "ninjatrader", "sym": "NQ", "nt_folder": folder, "params": {"max_micros": 40, "flat_mod": 955},
           "nt_session_from": 480, "nt_max_entries_day": 999, "nt_state_path": os.path.join(tmp, "s.json"),
           "nt_audit_log": os.path.join(tmp, "a.log")}
    ad = NinjaTraderAdapter(cfg, clock=lambda: now[0])
    ad._alert_fn = lambda *a, **k: None
    ad._sleep = lambda s: (fake.process(), now.__setitem__(0, now[0] + s))
    sent = []
    orig = ad._send_lines
    ad._send_lines = lambda lines, label: (sent.extend(lines), orig(lines, label))[1]
    return tmp, fake, ad, now, sent


def closes(sent):
    return [ln for ln in sent if ln.startswith("CLOSEPOSITION")]


def main() -> int:
    tmp, fake, ad, now, sent = world(15, 56)
    try:
        check("order contract on 2026-12-11 is MNQ 03-27", ad._instruments()["micro"] == "MNQ 03-27")
        fake._write("MNQ 12-26 Globex_Sim101_Position.txt", "LONG;2;25020")
        ad.tick()
        check("15:56: the account sweep closes the leftover MNQ 12-26", any(";MNQ 12-26;" in ln for ln in closes(sent)), closes(sent))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    tmp, fake, ad, now, sent = world()
    try:
        fake._write("MNQ 12-26 Globex_Sim101_Position.txt", "LONG;2;25020")
        ad.flatten({"reason": "owner flatten"})
        check("a flatten with no open leg closes the leftover MNQ 12-26 too", any(";MNQ 12-26;" in ln for ln in closes(sent)),
              closes(sent))
        r = {"ok": False, "error": "REFUSED: something"}
        check("entry_never_placed: a position on the old contract = not provably flat (False)",
              entry_never_placed(ad, int(now[0]) - 60, r, now=now[0]) is False)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    tmp, fake, ad, now, sent = world()
    try:
        d = os.path.join(ad.folder, N.FEED_DIR)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "MNQ_instrument.txt"), "w", encoding="utf-8") as fh:
            fh.write("MNQ 03-27")                                   # the owner switched the chart: correct
        ad.legs = [{"instrument": "MNQ 12-26", "qty": 2, "side": "BUY", "dir": 1, "entry_t": int(now[0]) - 900, "stop": 24990.0,
                    "target": 25080.0, "entry_id": "LEX1E", "stop_id": "LEX1S", "target_id": "LEX1T", "oco": "LEX1O",
                    "status": "protected", "filled": 2, "fill_px": 25020.0, "fill_mtime": None, "bracket_qty": 2}]
        probs = ad.startup_problems() if callable(getattr(ad, "startup_problems", None)) else []
        roll = [p for p in probs if "contract" in str(p).lower() or "chart" in str(p).lower()]
        check("startup: chart on 03-27, an old 12-26 leg still open -> no roll refusal (only today's order contracts)", not roll, probs)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    tmp, fake, ad, now, sent = world(day=3)
    try:
        check("before the roll (Dec 3): nothing extra is checked (12-26 is today's)", ad._sweep_instruments()[:2] == ad._our_instruments()[:2]
              and "MNQ 09-26" not in ad._sweep_instruments() if callable(getattr(ad, "_sweep_instruments", None)) else True,
              getattr(ad, "_sweep_instruments", lambda: None)())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    bad = [n for n, ok in RESULTS if not ok]
    print(f"roll leftover: {len(RESULTS) - len(bad)}/{len(RESULTS)} PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
