"""engine/roll_auto eve safety net (WORKLIST #12, 2026-12-03): LE_Feed not verified (2 equal shadow days) by the roll eve 18:00 ET
-> ONE phone push "Tonight: TRADE HOME -> R (roll) after 5 PM", and it really reaches the phone (alert bus / zero-setup path).
    python -X utf8 -m tests.test_roll_eve
a. fake clock, temp NinjaTrader folder, shadow mode with 1 equal day: nothing before Dec 9 18:00 ET; ONE push at 18:05 naming
   TRADE HOME, R and MNQ 03-27; not again at 19:05 / 23:05 / after midnight; after the roll day nothing
b. no push when the roll is covered: LE_Feed verified + live and fresh; the owner's own no-chart mode; the chart already on 03-27
c. after the fallback (LE_Feed went silent in live mode the evening before): the push still goes (the roll is manual again)
d. reach: the event has no alert-bus topic (a morning "Contract roll tonight" push can never send it to the silent digest);
   bus set up -> alert_bus.send; bus not set up -> engine/autoupdate.notify -> alert_bus.send_critical (ntfy + the app);
   a bus that answers 'bad' / 'off' falls back to the zero-setup path
"""
from __future__ import annotations

import datetime as dt
import os
import shutil
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import roll_auto as RA  # noqa: E402

ET = ZoneInfo("America/New_York")
RES = []


def check(name, ok, info=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}{(': ' + str(info)[:400]) if info and not ok else ''}")
    RES.append(bool(ok))


def et(y, m, d, hh=0, mm=0) -> float:
    return dt.datetime(y, m, d, hh, mm, tzinfo=ET).timestamp()


def world(tmp, name, mode="shadow", equal_days=1):
    """A bot root + NinjaTrader folder: LE_Feed installed, `mode`, chart + shadow bars with `equal_days` equal sessions."""
    from engine import ns_sync as NS
    root, nt = os.path.join(tmp, name, "bot"), os.path.join(tmp, name, "nt")
    os.makedirs(os.path.join(root, "ninjatrader"))
    os.makedirs(os.path.join(nt, "le_feed", "shadow"))
    os.makedirs(os.path.dirname(NS.dest(nt, "LE_Feed.cs")))
    shutil.copy(os.path.join(ROOT, "ninjatrader", "LE_Feed.cs"), NS.dest(nt, "LE_Feed.cs"))
    if mode:
        RA.write_mode(nt, mode)
    days = [et(2026, 12, 8, 9, 30), et(2026, 12, 7, 9, 30)][:equal_days]
    lines = ["time,open,high,low,close,volume"]
    for t0 in sorted(days) + [et(2026, 12, 9, 9, 30)]:
        for i in range(400):
            p = 21000 + (i % 37) * 0.25
            lines.append(f"{int(t0) + 60 * i},{p},{p + 1},{p - 1},{p + 0.5},10")
    txt = "\n".join(lines) + "\n"
    open(os.path.join(nt, "le_feed", "MNQ_1m.csv"), "w").write(txt)
    open(os.path.join(nt, "le_feed", "shadow", "MNQ_1m.csv"), "w").write(txt)
    open(os.path.join(nt, "le_feed", "MNQ_instrument.txt"), "w").write("MNQ 12-26")
    return root, nt


def eve_pushes(sent):
    return [s for s in sent if "TRADE HOME" in s[0]]


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="le_rolleve_")
    try:
        # ---- a. not verified -> one push from 18:00 ET on the eve
        root, nt = world(tmp, "a")
        sent = []
        run = lambda now, n=nt, r=root: RA.tick(r, n, now, flat=lambda: None, notify=lambda t, b, k: sent.append((t, b, k)), env={})
        run(et(2026, 12, 8, 18, 5))
        run(et(2026, 12, 9, 12, 0))
        run(et(2026, 12, 9, 17, 55))
        check("a. before the eve 18:00 ET: no roll-by-hand push", not eve_pushes(sent), sent)
        run(et(2026, 12, 9, 18, 5))
        ep = eve_pushes(sent)
        check("a. eve 18:05 ET, LE_Feed not verified: ONE push 'Tonight: TRADE HOME -> R (roll) after 5 PM'",
              len(ep) == 1 and ep[0][0] == "Tonight: TRADE HOME -> R (roll) after 5 PM", sent)
        check("a. ... the body names the new contract, the R key, flat, the missing verification and what skipping costs",
              ep and all(w in ep[0][1] for w in ("MNQ 03-27", "press R", "flat", "not verified", "no new entries")), ep)
        check("a. ... its key is per roll ('rollauto:eve:2026-12-10')", ep and ep[0][2] == "rollauto:eve:2026-12-10", ep)
        for t in (et(2026, 12, 9, 19, 5), et(2026, 12, 9, 23, 5), et(2026, 12, 10, 0, 30), et(2026, 12, 10, 18, 5)):
            run(t)
        check("a. not again at 19:05 / 23:05 / after midnight / the roll day evening", len(eve_pushes(sent)) == 1, sent)

        # ---- b. covered: no push
        root, nt = world(tmp, "b1", mode="live", equal_days=2)
        st = os.path.join(nt, "le_feed", "le_feed_status.txt")
        open(st, "w").write("1,source=addon,mode=live\n")
        t = et(2026, 12, 9, 18, 5)
        os.utime(st, (t - 30, t - 30))
        sent = []
        RA._save(root, {"switched": int(t - 86400), "run": 2})
        RA.tick(root, nt, t, flat=lambda: None, notify=lambda a, b, k: sent.append((a, b, k)), env={})
        check("b. LE_Feed verified, live and fresh: no roll-by-hand push", not eve_pushes(sent), sent)
        root, nt = world(tmp, "b2", mode=None, equal_days=0)
        st = os.path.join(nt, "le_feed", "le_feed_status.txt")
        open(st, "w").write("1,source=addon\n")
        os.utime(st, (t - 30, t - 30))
        sent = []
        RA.tick(root, nt, t, flat=lambda: None, notify=lambda a, b, k: sent.append((a, b, k)), env={})
        check("b. the owner's own no-chart mode (no mode file, add-on feeding): no push", not eve_pushes(sent), sent)
        root, nt = world(tmp, "b3")
        open(os.path.join(nt, "le_feed", "MNQ_instrument.txt"), "w").write("MNQ 03-27")
        sent = []
        RA.tick(root, nt, t, flat=lambda: None, notify=lambda a, b, k: sent.append((a, b, k)), env={})
        check("b. the chart already switched to MNQ 03-27 tonight: no push", not eve_pushes(sent), sent)

        # ---- c. fallback the evening before
        root, nt = world(tmp, "c", mode="live", equal_days=2)
        RA._save(root, {"switched": int(t - 86400), "run": 2})
        st = os.path.join(nt, "le_feed", "le_feed_status.txt")
        open(st, "w").write("1,source=addon,mode=live\n")
        os.utime(st, (t - 3600, t - 3600))
        acc = os.path.join(nt, "le_feed", "accounts.csv")
        open(acc, "w").write("x\n")
        os.utime(acc, (t - 30, t - 30))
        sent = []
        RA.tick(root, nt, t, flat=lambda: None, notify=lambda a, b, k: sent.append((a, b, k)), env={})
        check("c. LE_Feed silent on the eve -> back to the chart AND the roll-by-hand push", RA.read_mode(nt) == "shadow"
              and len(eve_pushes(sent)) == 1, sent)

        # ---- d. reach
        from engine import alert_bus as AB, autoupdate as AU
        title, body, key = "Tonight: TRADE HOME -> R (roll) after 5 PM", "x", "rollauto:eve:2026-12-10"
        ev = {"kind": "remote", "key": key, "title": title, "body": body}
        check("d. the push has no alert-bus topic (a morning roll reminder cannot hold it in the digest)",
              AB.topic_of(ev)[0] is None, AB.topic_of(ev))
        keep = (AB.active, AB.send, AB.send_critical, AU.notify)
        calls = []
        try:
            AB.active = lambda *a, **k: True
            AB.send = lambda e, *a, **k: calls.append(("send", e)) or "queued"
            AU.notify = lambda t_, b_, key=None, **k: calls.append(("au", key))
            RA.default_notify(title, body, key)
            check("d. alert bus set up: alert_bus.send gets it (kind remote, the same key)",
                  calls and calls[0][0] == "send" and calls[0][1]["key"] == key and len(calls) == 1, calls)
            calls.clear()
            AB.send = lambda e, *a, **k: calls.append(("send", e)) or "bad"
            RA.default_notify(title, body, key)
            check("d. the bus answers 'bad': the zero-setup path too (engine/autoupdate.notify)",
                  [c[0] for c in calls] == ["send", "au"], calls)
            calls.clear()
            AB.active = lambda *a, **k: False
            AU.notify = keep[3]
            AB.send_critical = lambda e, *a, **k: calls.append(("crit", e)) or "queued"
            RA.default_notify(title, body, key)
            check("d. no Telegram / Discord: autoupdate.notify -> alert_bus.send_critical (ntfy + the Olympus app)",
                  calls and calls[0][0] == "crit" and calls[0][1]["key"] == key and calls[0][1]["title"] == title, calls)
        finally:
            AB.active, AB.send, AB.send_critical, AU.notify = keep
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
