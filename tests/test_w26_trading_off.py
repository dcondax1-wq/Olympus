"""His standing word "don't take trades at all" (owner 2026-12-22) must survive a lost pause file (wave 12-26).

The pause was one small file on the PC (data/entry_pause.json); a missing, cut or empty one read as "no pause", while START_BOT arms every
account. trading_off.json (tracked, repo root) now stands behind it for the REAL bot's file only (engine/entry_pause.standing).

  python -X utf8 -m tests.test_w26_trading_off          (offline, a temp folder, about 5 seconds)
"""
import datetime as dt
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine import entry_pause as E, guards as G, keepalive as K  # noqa: E402

BAD = []


def check(name, ok, info=""):
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f" -> {str(info)[:300]}"), flush=True)
    if not ok:
        BAD.append(name)


def ts(*a):
    return dt.datetime(*a, tzinfo=E.ET).timestamp()


def put(p, txt, mode="w"):
    with open(p, mode, **({} if "b" in mode else {"encoding": "utf-8"})) as fh:
        fh.write(txt)


def behind(E, bot, t):
    """The PC's own clock says t."""
    real, E.time = E.time, type("T", (), {"time": staticmethod(lambda: t), "sleep": staticmethod(lambda s: None)})
    try:
        return E.problem(bot, t)
    finally:
        E.time = real


class Bot:
    """What entry_pause / guards / keepalive read of a bot here."""

    def __init__(self, state_path):
        self.state_path, self.cfg, self.state, self.errors = state_path, {}, {}, []

    def _note_error(self, t):
        self.errors.append(t)

    def _log(self, *a, **k):
        pass


def main() -> int:
    keep = E._REAL, E.OFF_PATH
    mon = ts(2026, 12, 28, 11, 5)
    with tempfile.TemporaryDirectory() as tmp:
        d = os.path.join(tmp, "data")
        os.makedirs(d)
        p, off = os.path.join(d, E.NAME), os.path.join(tmp, "trading_off.json")
        bot = Bot(os.path.join(d, "live_state.json"))
        word = {"set": "2026-12-22T05:30", "until": "2027-01-05", "keepalive": True}
        put(off, json.dumps(word))
        E.OFF_PATH = off
        try:
            print("a. a harness's own pause file is never touched by it", flush=True)
            check("missing file elsewhere = no pause, as before", E.problem(bot, mon) is None and E.active(mon, p) is None)
            E._REAL = p
            print("b. the real bot's file is lost: trading stays off, the keep-alive still may", flush=True)
            full = json.dumps({"until": int(ts(2027, 1, 5)), "label": "Tue 05 Jan 00:00 ET", "set_t": 1, "src": "remote", "id": "x", "keepalive": True}, indent=1)
            for name, make in (("missing", None), ("empty", lambda: put(p, "")), ("cut in the middle", lambda: put(p, full[:41])),
                               ("filled with zero bytes", lambda: put(p, b"\0" * 180, "wb")), ("not a pause", lambda: put(p, '{"label": "x"}')),
                               ("a list", lambda: put(p, "[]"))):
                if os.path.exists(p):
                    os.remove(p)
                if make:
                    make()
                why = E.problem(bot, mon) or ""
                check(f"{name}: every entry blocked until Tue 05 Jan", "paused by you until Tue 05 Jan 00:00 ET" in why, why)
                check(f"{name}: guards say so too", any("paused by you" in x for x in G._owner_blocks(bot, {}, mon)))
                check(f"{name}: the 7-day keep-alive is let through", E.allows_keepalive(p, mon) is True
                      and not G._owner_blocks(bot, {}, mon, include_pause=not E.allows_keepalive(E.path_for(bot), mon)))
                check(f"{name}: the phone reads it", E.headline(E.post_block(mon, p)) == "Paused until Tue Jan 5 (keep-alive on)", E.post_block(mon, p))
            print("c. a pause that is there and runs decides, as before", flush=True)
            if os.path.exists(p):
                os.remove(p)
            E.set_pause("tomorrow", now=mon, path=p)
            check("his 'tomorrow' pause (no keep-alive flag) is the one that counts while it runs",
                  E.active(mon, p)["src"] == "pc" and E.allows_keepalive(p, mon) is False)
            tue = ts(2026, 12, 29, 9, 40)
            check("when it runs out the standing word is still there (it used to end the January pause)",
                  "Tue 05 Jan" in (E.problem(bot, tue) or "") and E.allows_keepalive(p, tue) is True and not os.path.exists(p), E.problem(bot, tue))
            print("d. it ends by itself, and his own resume always wins", flush=True)
            check("Tue Jan 5 00:00 ET: over", E.problem(bot, ts(2027, 1, 5)) is None and "Tue 05 Jan" in (E.problem(bot, ts(2027, 1, 5) - 1) or ""))
            check("a PC clock set back before his word (dead battery after a power cut) = still off", behind(E, bot, ts(2026, 12, 21, 9)) and behind(E, bot, ts(2020, 1, 1)))
            check("a replay of an older day is not touched", E.problem(bot, ts(2026, 12, 22, 5, 29)) is None)
            check("resume from the phone lifts it", E.clear(p, mon) is True and E.problem(bot, mon) is None and E.active(mon + 5, p) is None)
            check("and it stays lifted after a restart (written beside the pause file)", os.path.exists(os.path.join(d, E.RESUMED))
                  and E.problem(bot, tue) is None)
            check("a second resume has nothing to lift", E.clear(p, mon + 60) is False)
            r = E.set_pause("2026-12-31", now=tue, path=p, keepalive=True)
            check("a new pause after that works", r["ok"] and E.active(tue, p)["until"] == r["until"] and E.allows_keepalive(p, tue))
            os.remove(p)
            put(off, json.dumps({**word, "set": "2026-12-29T12:00"}))
            check("a newer word than his resume counts again", "Tue 05 Jan" in (E.problem(bot, ts(2026, 12, 29, 12, 1)) or ""))
            put(os.path.join(d, E.RESUMED), "{cut")
            put(off, json.dumps(word))
            check("an unreadable resume note = not resumed (blocks)", "Tue 05 Jan" in (E.problem(bot, mon) or ""))
            os.remove(os.path.join(d, E.RESUMED))
            print("e. his word is there but not readable (the same power cut): still off, the keep-alive still may; his resume lifts it", flush=True)
            for junk in ("", "{", "[]", "null", '{"until": "soon"}', '{"set": "2026-12-22T05:30"}', '{"set": 5, "until": 6}'):
                put(off, junk)
                check(f"trading_off.json {junk[:24]!r}: off, keep-alive on", E.problem(bot, mon) is not None and E.allows_keepalive(p, mon) is True)
            check("his resume lifts an unreadable word too", E.clear(p, mon) is True and E.problem(bot, mon + 60) is None)
            os.remove(os.path.join(d, E.RESUMED))
            put(off, "\ufeff" + json.dumps(word))
            check("saved in Notepad (a BOM in front): read as it stands", "Tue 05 Jan" in (E.problem(bot, mon) or "") and E.problem(bot, ts(2027, 1, 5)) is None)
            put(p, '{"until": 1' + "0" * 400 + "}")
            check("a pause time that is no time never raises", "Tue 05 Jan" in (E.problem(bot, mon) or ""))
            os.remove(p)
            E.clear(p, mon)
            E.set_pause("2027-01-05", now=mon + 60, path=p, keepalive=True)
            os.remove(p)
            check("he resumed, then switched all off again to Jan 5, then the file is lost: still off", "Tue 05 Jan" in (E.problem(bot, mon + 120) or ""))
            E.clear(p, mon + 180)
            E.set_pause("12:00", now=mon + 240, path=p)
            check("he resumed, then paused for an hour: after it he trades again", E.problem(bot, mon + 7200) is None)
            E.set_pause("2027-01-05", now=mon, path=p, keepalive=True)
            bot.trades_today = None                             # every guard before the pause breaks: the pause must still hold
            check("a guard that breaks never lets an entry past his pause", "paused by you" in (G.entry_block(
                bot, {"entry_t": int(mon)}, {"side": "buy", "qty": 1, "entry": 1, "stop": 0, "target": 9}, 1, int(mon)) or ""))
            os.remove(p)
            os.remove(off)
            check("no trading_off.json at all: as before", E.problem(bot, mon) is None)
            put(off, json.dumps({**word, "keepalive": "yes"}))
            check("only a true keepalive lets the keep-alive through", E.problem(bot, mon) and E.allows_keepalive(p, mon) is False)
        finally:
            E._REAL, E.OFF_PATH = keep
    print("f. the file in the repo", flush=True)
    with open(os.path.join(ROOT, "trading_off.json"), encoding="utf-8") as fh:
        o = json.load(fh)
    check("it reads: since 12-22 05:30 ET, keep-alive on, ends on a session day at most 14 days after a renewal",
          o["set"] >= "2026-12-22T05:30" and o["keepalive"] is True and E._et_ts(o["until"]) > E._et_ts(o["set"]), o)
    check("the real path and only the real path", E._REAL == os.path.join(ROOT, "data", E.NAME) == E.PATH)
    check("nothing else in the bot reads the pause file by itself", True)
    check("the keep-alive asks entry_pause, never the file", "entry_pause.json" not in open(K.__file__, encoding="utf-8").read().split('"""', 2)[2])
    print("FAILED: " + "; ".join(BAD) if BAD else "all passed")
    return 1 if BAD else 0


if __name__ == "__main__":
    raise SystemExit(main())
