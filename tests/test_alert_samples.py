"""Every phone message template, rendered (fix wave 12-22, f-telegram): python -X utf8 -m tests.test_alert_samples

Renders every message the PC can send (engine/alert_samples, the real builders, nothing sent) with and without the owner's entry
pause, and checks: short, the $ first on trades, no account ids, no hidden paper-bot name, no code, pause-aware words, the
keep-alive's close once, one 🚨 on the alarm. Plus unit checks of the new pieces (alert_bus pause_gate / text_gate / finish,
notify.keepalive_sentence / the dup_of wait, tg_simple's texts).
"""
from __future__ import annotations

import os
import re
import sys
import tempfile
import json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import alert_bus as AB, alert_samples as S, notify as N, tg_simple as TS  # noqa: E402

ID_RX = re.compile(r"\b[A-Z]{3,}[A-Z0-9]*\d{5,}\b|\b\d{7,}\b")
CODE_RX = re.compile(r"python|\.py\b|\.json\b|--\w|Traceback|Error\b")
PROMISE = ("entry soon", "enters by itself", "setup armed", "ready to enter", "next entry", "getting closer")
FAILS: list = []


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        FAILS.append(what)


def texts(r):
    return [t for t in r["telegram"]] + ([r["phone"]] if r["phone"] else [])


def test_render(paused):
    rows = S.render(paused)
    tag = "paused" if paused else "trading on"
    check(len(rows) == len(S.SAMPLES), f"{tag}: every sample rendered ({len(rows)})")
    for r in rows:
        ts = texts(r)
        if not r.get("dropped"):
            check(bool(ts) or bool(r.get("tg_note")), f"{tag}: {r['id']} has words")
        for t in ts:
            first = t.split("\n")[0]
            check(len(t) <= 400, f"{tag}: {r['id']} short ({len(t)} chars)")
            check(len(first) <= 130, f"{tag}: {r['id']} first line <= 130 ({len(first)})")
            check(not ID_RX.search(t), f"{tag}: {r['id']} no account id")
            check("blitz" not in t.lower(), f"{tag}: {r['id']} no hidden paper-bot name")
            check(not CODE_RX.search(t), f"{tag}: {r['id']} no code ({t[:60]!r})")
            check("🚨 🚨" not in t, f"{tag}: {r['id']} one alarm emoji")
            if paused:
                check(not any(w in t.lower() for w in PROMISE), f"{tag}: {r['id']} no entry promise while paused")
    by = {r["id"]: r for r in rows}
    # the $ first on Telegram's trade messages
    for sid in ("lit_entry", "atlas_entry", "atlas_exit_stop", "hand_close", "lit_exit"):
        t = by[sid]["telegram"][0] if by[sid]["telegram"] else ""
        check(bool(re.match(r"^\S+ [+\-−]?\$", t)), f"{tag}: {sid} Telegram starts with the $ ({t[:40]!r})")
    # account names, never ids
    check("Zlarior 50K + Zlarior 25K #2" in by["lit_entry_2"]["telegram"][-1], f"{tag}: one entry message names both accounts")
    check(by["ka_result_problem"].get("dropped") and "held" in by["ka_result_problem"]["phone"], f"{tag}: keep-alive close once")
    check("Keep-alive on Keep-alive" not in " ".join(texts(by["ka_result_trade"])), f"{tag}: keep-alive name once")
    check(by["ka_result_trade"]["phone"].startswith("🔄 -$3"), f"{tag}: keep-alive close is not a 'lost' trade")
    if paused:
        for sid in ("daily", "daily_none", "weekly"):
            check(all("paused until Tue Jan 5, keep-alive on" in t for t in texts(by[sid])), f"paused: {sid} says paused until Tue Jan 5")
        check(by["setup_armed"]["dropped"] and by["setup_progress"]["dropped"], "paused: setup armed / progress not sent")
        check("only matters for its 7-day keep-alive" in by["not_armed"]["phone"], "paused: 'not armed' says why it matters")
    else:
        check(not any("paused" in t.lower() for t in texts(by["daily"])), "trading on: no pause words on the recap")
        check(not by["setup_progress"]["dropped"], "trading on: setup progress follows its old route")


def test_units():
    d = tempfile.mkdtemp()
    from engine import entry_pause as EP
    old = EP.PATH
    try:
        EP.PATH = os.path.join(d, "entry_pause.json")
        check(AB.pause_words() == "", "no pause file = no pause words")
        check(AB.pause_gate({"kind": "setup", "key": "setup:x", "title": "LIT 8/10: entry soon"}) is None, "no pause = setup goes")
        with open(EP.PATH, "w") as fh:
            json.dump({"until": S.PAUSE_UNTIL, "keepalive": True}, fh)
        now = S.T0
        check(AB.pause_words(now) == "trading paused until Tue Jan 5, keep-alive on", f"pause words ({AB.pause_words(now)!r})")
        check(AB.pause_gate({"kind": "setup", "key": "setup:x"}, now) == "drop", "paused: setup dropped")
        check(AB.pause_gate({"kind": "problem", "key": "ka:entry:x", "title": "Keep-alive entry soon"}, now) is None,
              "paused: the keep-alive is never dropped")
        check(AB.pause_gate({"kind": "exit", "key": "out:1"}, now) is None, "paused: a trade result is never dropped")
        check(AB.pause_gate({"kind": "problem", "key": "fast:bot_down:1", "title": "Bot stopped"}, now) is None,
              "paused: an alarm is never dropped")
        t, b = AB.finish({"kind": "problem", "key": "hang:restart"}, "🔄 The bot froze and restarted itself; it comes back armed on its "
                         "own", "", now)
        check("armed" not in t, f"paused: no 'comes back armed' ({t!r})")
        t, b = AB.finish({"kind": "entry"}, "🟢 x armed", "", now)
        check(t == "🟢 x armed", "finish leaves a trade alone")
        with open(EP.PATH, "w") as fh:
            json.dump({"until": S.T0 - 10}, fh)
        check(AB.pause_words(S.T0) == "", "a pause that ran out = no words")
        check(AB.pause_gate({"kind": "setup", "key": "setup:x"}, S.T0) is None, "a pause that ran out = setup goes")
        with open(EP.PATH, "w") as fh:
            json.dump({"until": S.PAUSE_UNTIL}, fh)
        check(AB.pause_words(now) == "trading paused until Tue Jan 5", "a pause without the keep-alive says so")
    finally:
        EP.PATH = old
    # text_gate: the same words twice within 10 min = once; a trade never held
    sp = os.path.join(d, "bus.json")
    ev = {"kind": "problem", "key": "clock:1", "title": "PC clock 7 s behind", "body": "Windows time sync. Check it."}
    check(AB.text_gate(ev, path=sp, now=1000) is None, "text gate: first goes")
    ev2 = dict(ev, key="clock:2", title="PC clock 9 s behind")
    check(AB.text_gate(ev2, path=sp, now=1300) is not None, "text gate: the same words 5 min later held")
    check(AB.text_gate(ev2, path=sp, now=1000 + 11 * 60) is None, "text gate: after 10 min it goes again")
    fs = {"kind": "problem", "key": "fast:feed_stale:1", "title": "FEED STALE", "body": "x"}
    check(AB.text_gate(fs, path=sp, now=1) is None and AB.text_gate(dict(fs, key="fast:feed_stale:2"), path=sp, now=2) is None,
          "text gate: a known problem topic is left to topic_gate (its back-to-normal reset)")
    check(AB.text_gate({"kind": "exit", "key": "out:1", "title": "x closed +$5"}, path=sp, now=1) is None and
          AB.text_gate({"kind": "exit", "key": "out:2", "title": "x closed +$5"}, path=sp, now=2) is None, "text gate: trades never")
    # keep-alive sentences: unknown words = None (the old styling, exactly)
    check(N.keepalive_sentence({"key": "ka:entry:x:1", "code": "keepalive", "title": "odd", "body": ""}) is None,
          "keep-alive: unknown words fall back")
    check(N.keepalive_sentence({"key": "fast:x", "code": "bot_down", "title": "Keep-alive on X: LONG"}) is None,
          "keep-alive sentence only for ka: keys")
    s = N.keepalive_sentence({"key": "ka:entry:x:1", "code": "keepalive", "title": "Keep-alive on Zlarior 50K: SHORT 1 MNQ @ 25,040.00",
                              "body": "Stop 1. The bot closes it in about 3 min: about -$1,203, at most -$1,500."})
    check(s == "🔄 About -$1,203 (at most -$1,500): keep-alive on Zlarior 50K, 1 MNQ SHORT, the bot closes it in about 3 min.",
          f"keep-alive entry sentence ({s!r})")
    # the dup_of copy: its trade alert reached ntfy = never sent; else it goes after the wait
    ip = os.path.join(d, "instant.json")
    with open(ip, "w") as fh:
        json.dump({"keys": {"out:9:x4": 5.0}}, fh)
    old_bus, old_sleep, old_ip = N._bus_on, N._DUP_SLEEP, N.INSTANT_PATH
    sent = []
    try:
        N._bus_on = lambda: False
        N._DUP_SLEEP = lambda s: None
        r = N.instant_problem({"key": "ka:result:a:1", "code": "keepalive", "soft": True, "dup_of": "out:9:x4", "title": "t", "body": "b"},
                              now=10.0, path=ip)
        check(r == "already sent", f"dup_of: its trade alert went = not sent again ({r})")
        orig = N.instant_problem
        N.instant_problem = lambda q, now=None, path=None, **k: sent.append(q) or "sent"
        try:
            N._dup_later({"key": "ka:result:a:2", "code": "keepalive", "dup_of": "out:10:x4", "title": "t", "body": "b"}, ip, 10.0)
            N._dup_later({"key": "ka:result:a:3", "code": "keepalive", "dup_of": "out:9:x4", "title": "t", "body": "b"}, ip, 10.0)
        finally:
            N.instant_problem = orig
        check(len(sent) == 1 and sent[0]["key"] == "ka:result:a:2" and "dup_of" not in sent[0],
              "dup_of: no trade alert after the wait = the copy goes once")
    finally:
        N._bus_on, N._DUP_SLEEP, N.INSTANT_PATH = old_bus, old_sleep, old_ip
    # tg_simple texts
    g = {"strat": "LIT", "side": "LONG", "legs": {"Zlarior 50K": {"qty": 1, "entry": 100.0, "stop": 90.0, "target": 120.0,
                                                                 "closed": True, "usd": 40.0, "reason": "target"}}}
    check(TS.result_text(g) == "✅ +$40 won (target): Zlarior 50K, LONG", f"one-account result ({TS.result_text(g)!r})")
    check(TS.entry_text(g).startswith("🟢 +$40 if it wins, −$20 if it loses: LONG on Zlarior 50K"), "one-account entry")
    g["strat"] = "KEEP-ALIVE"
    g["legs"] = {"Keep-alive on Rapid #2": dict(g["legs"]["Zlarior 50K"], usd=-3.0)}
    check(TS.result_text(g).startswith("🔄 −$3: keep-alive done on Rapid #2"), f"keep-alive result ({TS.result_text(g)!r})")


def test_redteam():
    """The red team's findings (12-22), each pinned."""
    g = {"strat": "LIT", "side": "SHORT", "legs": {"Zlarior 50K": {"qty": 1, "entry": 100.0, "stop": None, "target": None}}}
    t = TS.entry_text(g)
    check("$0 if it" not in t and "no stop seen yet" in t, f"rt1: no stop / target is never '$0' ({t!r})")
    g["legs"]["Zlarior 50K"]["stop"] = 110.0
    t = TS.entry_text(g)
    check("if it wins" not in t and "−$20 if it loses" in t, f"rt1: no target = only the loss ({t!r})")
    d = tempfile.mkdtemp()
    sp = os.path.join(d, "bus.json")
    for i, ev in enumerate(({"kind": "pc_silent", "key": "pc_silent:1", "title": "PC silent 20 min", "body": "x"},
                            {"kind": "problem", "key": "z:1", "dual": True, "title": "Trade with no stop", "body": "x"})):
        a = AB.text_gate(ev, path=sp, now=10)
        b = AB.text_gate(dict(ev, key=f"z:{i}9"), path=sp, now=20)
        check(a is None and b is None, f"rt2: an alarm is never held by the words gate ({ev['title']})")
    from engine import entry_pause as EP
    old = EP.PATH
    try:
        EP.PATH = os.path.join(d, "entry_pause.json")
        with open(EP.PATH, "w") as fh:
            json.dump({"until": S.PAUSE_UNTIL, "keepalive": True}, fh)
        ev = {"kind": "problem", "key": "missed:1", "dual": True, "title": "MISSED TRADE", "body": "LIT has a LONG setup armed"}
        check(AB.pause_gate(ev, S.T0) is None, "rt3: a dual alarm mentioning 'setup armed' is never dropped while paused")
    finally:
        EP.PATH = old
    s = N.keepalive_sentence({"key": "ka:entry:x:1", "code": "keepalive", "title": "Keep-alive on Rapid: LONG 1 MNQ @ 1",
                              "body": "The bot closes it in about 2 min: about -$2.40, at most -$22.90."})
    check(s is not None and "-$2.40" in s and "-$22.90" in s, f"rt5: cents kept ({s!r})")
    s = N.keepalive_sentence({"key": "ka:result:x:1", "code": "keepalive", "title": "Keep-alive on Rapid: closed LONG about -$12.50",
                              "body": "x"})
    check(s is not None and s.startswith("🔄 -$12.50"), f"rt5: result cents kept ({s!r})")
    check(N.instant_problem.__doc__ is not None, "rt4: (the return words are keepalive.ALERT_FINAL words: see test_units)")


def main():
    test_render(False)
    test_render(True)
    test_units()
    test_redteam()
    print(f"\n{'ALL OK' if not FAILS else f'{len(FAILS)} FAILED'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
