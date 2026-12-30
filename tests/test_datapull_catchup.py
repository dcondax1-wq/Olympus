"""night-1215-datapull: the PC's late answers are caught up, a missed night is backfilled, the cloud's stale bars alarm once.

  tools/bars_fresh.py              sessions behind (weekends + CME full closures skipped), stale = more than 1 session old
  tools/data_pull.py --catchup     nothing asked when current; an open ask of ours is waited for (no second ask); an expired
                                   answer on the topic is asked again instead of failing
  tools/data_pull.py --commit-data append-only price files committed; a roll rewrite / *_rolls.json change refused
  tools/claude_watch.py            ONE warn line "data:bars" while stale, words stable across hours and days of the same spell

    python -X utf8 -m tests.test_datapull_catchup
Temp folders + a scratch git repo only; no network (ntfy replaced by fakes).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import datafeed as DF  # noqa: E402
from tools import bars_fresh as BF  # noqa: E402
from tools import claude_watch as CW  # noqa: E402
from tools import data_pull as DP  # noqa: E402

ET = ZoneInfo("America/New_York")
RES = []


def check(name, ok, info=None):
    print(f"{'ok  ' if ok else 'FAIL'} {name}{(': ' + str(info)[:300]) if not ok and info is not None else ''}", flush=True)
    RES.append(bool(ok))


def et(y, mo, d, h, mi=0):
    return int(dt.datetime(y, mo, d, h, mi, tzinfo=ET).timestamp())


def write_bars(folder, last_t, files=BF.FILES):
    os.makedirs(folder, exist_ok=True)
    for nm in files:
        with open(os.path.join(folder, f"{nm}.csv"), "w", encoding="utf-8") as fh:
            fh.write("time,open,high,low,close,volume\n")
            for k in range(3):
                fh.write(f"{last_t - 300 * (2 - k)},26600,26610,26590,26605,100\n")


def msg(t, body):
    return {"id": f"m{t}", "time": t, "event": "message", "message": json.dumps(body)}


def req(rid, since, t, what=None):
    b = {"v": DF.VERSION, "kind": DF.REQ_KIND, "id": rid, "since": since, "t": t, "want": ["bars", "trades"]}
    if what:
        b["what"] = what
    return msg(t, b)


def ans(rid, t):
    return msg(t, {"kind": DF.ANS_KIND, "req": rid})


# ------------------------------------------------------------------------------------------------ bars_fresh
def t_sessions():
    check("last_session: Mon 22:29 ET = Mon", BF.last_session(et(2026, 12, 14, 22, 29)) == "2026-12-14")
    check("last_session: Tue 10:00 ET = Mon", BF.last_session(et(2026, 12, 15, 10)) == "2026-12-14")
    check("last_session: Tue 17:04 ET = Mon (closes 17:05)", BF.last_session(et(2026, 12, 15, 17, 4)) == "2026-12-14")
    check("last_session: Sat = Fri", BF.last_session(et(2026, 12, 12, 12)) == "2026-12-11")
    check("last_session: Sun 20:00 = Fri", BF.last_session(et(2026, 12, 13, 20)) == "2026-12-11")
    check("last_session: Fri Dec 25 (closed) 18:00 = Thu Dec 24", BF.last_session(et(2026, 12, 25, 18)) == "2026-12-24")
    check("last_session: Mon Dec 28 09:00 = Thu Dec 24", BF.last_session(et(2026, 12, 28, 9)) == "2026-12-24")
    check("behind: Fri -> Mon = 1", BF.sessions_behind("2026-12-11", "2026-12-14") == 1)
    check("behind: Thu -> Mon = 2", BF.sessions_behind("2026-12-10", "2026-12-14") == 2)
    check("behind: Christmas skipped (Thu 24 -> Mon 28 = 1)", BF.sessions_behind("2026-12-24", "2026-12-28") == 1)
    check("behind: same day = 0", BF.sessions_behind("2026-12-14", "2026-12-14") == 0)
    check("behind: unreadable = 99", BF.sessions_behind(None, "2026-12-14") == 99)
    check("bar_day: Sun 18:00 ET bar = Mon", BF.bar_day(et(2026, 12, 13, 18)) == "2026-12-14")
    check("bar_day: Fri 16:59 ET bar = Fri", BF.bar_day(et(2026, 12, 11, 16, 59)) == "2026-12-11")


def t_check(tmp):
    d = os.path.join(tmp, "fresh")
    write_bars(d, et(2026, 12, 11, 16, 55))
    r = BF.check(d, et(2026, 12, 14, 22))                 # the real 12-14 night: bars to Fri, Mon closed = 1 behind
    check("check: Fri bars on Mon night = 1 behind, not stale", r["behind"] == 1 and not r["stale"], r)
    r = BF.check(d, et(2026, 12, 15, 18))                 # Tue evening, Mon missed = 2 behind
    check("check: Fri bars on Tue evening = stale", r["behind"] == 2 and r["stale"], r)
    r2 = BF.check(d, et(2026, 12, 15, 10))                # Tue morning: Mon is the last closed one
    check("check: Fri bars on Tue 10:00 = 1 behind (no morning alarm)", r2["behind"] == 1 and not r2["stale"], r2)
    # night-1217: bars that stop mid-session (Wed 05:00 ET) are NOT current on Wed evening: the catch-up must ask for the rest
    p = os.path.join(tmp, "partial")
    write_bars(p, et(2026, 12, 16, 5, 0))
    r = BF.check(p, et(2026, 12, 16, 23, 23))
    check("check: Wed bars to 05:00 on Wed 23:23 = 1 behind (partial), not stale", r["behind"] == 1 and r.get("partial")
          and not r["stale"], r)
    check("line: a partial session says where the bars stop", "05:00 ET" in BF.line(r) and "missing" in BF.line(r), BF.line(r))
    r = BF.check(p, et(2026, 12, 17, 23, 23))             # 12-29: a day later the cut-off Wed must not read "current"
    check("line: bars cut off a session ago say where they stop, never 'current'", r["behind"] == 1 and "05:00 ET" in BF.line(r)
          and "current" not in BF.line(r), BF.line(r))
    r = BF.check(p, et(2026, 12, 16, 12, 0))              # Wed noon: Tue is the last closed one, Wed's partial bars are newer
    check("check: Wed 05:00 bars at Wed noon = current (the session is still running)", r["behind"] == 0 and not r.get("partial"), r)
    write_bars(p, et(2026, 12, 16, 16, 55))
    r = BF.check(p, et(2026, 12, 16, 23, 23))
    check("check: Wed bars to the 16:55 bar on Wed night = current", r["behind"] == 0 and not r.get("partial"), r)
    # lead 12-19: the PC's export ends at the 16:00 ET close by design: bars to the 15:55 bar are complete (info tail, no ask)
    write_bars(p, et(2026, 12, 18, 15, 55))
    r = BF.check(p, et(2026, 12, 19, 1, 23))
    check("check: Fri bars to the 15:55 bar (16:00 close) on Fri night = current, tail as info, not partial",
          r["behind"] == 0 and not r.get("partial") and r.get("tail") and "16:00-17:00" in BF.line(r)
          and "missing" not in BF.line(r), (r, BF.line(r)))
    write_bars(p, et(2026, 12, 18, 14, 30))               # a gap inside 18:00 -> 16:00 ET stays strict
    r = BF.check(p, et(2026, 12, 19, 1, 23))
    check("check: Fri bars that stop at 14:30 (before the 16:00 close) = still partial, 1 behind",
          r["behind"] == 1 and r.get("partial") and not r.get("tail") and "14:30 ET" in BF.line(r), (r, BF.line(r)))
    write_bars(p, et(2026, 12, 24, 13, 10))               # Christmas Eve: CME equity futures halt early (13:15 ET)
    r = BF.check(p, et(2026, 12, 24, 20, 0))
    check("check: an early close's last bar = complete (no endless ask)", r["behind"] == 0 and not r.get("partial"), r)
    write_bars(p, et(2026, 12, 24, 9, 0))
    r = BF.check(p, et(2026, 12, 24, 20, 0))
    check("check: an early-close day cut at 09:00 = partial", r["behind"] == 1 and r.get("partial"), r)
    write_bars(d, et(2026, 12, 14, 16, 55), files=("NQ_1m",))
    r = BF.check(d, et(2026, 12, 14, 22))
    check("check: the OLDEST newest bar counts (NQ_1m new, ES_5m old)", r["last_day"] == "2026-12-11" and r["file"] != "NQ_1m", r)
    os.remove(os.path.join(d, "ES_5m.csv"))
    r = BF.check(d, et(2026, 12, 14, 22))
    check("check: a missing file = stale with why", r["stale"] and "ES_5m" in (r.get("why") or ""), r)
    check("line: unreadable names the file", "ES_5m" in BF.line(r))
    a = BF.line({"stale": True, "last_day": "2026-12-11", "behind": 2})
    b = BF.line({"stale": True, "last_day": "2026-12-11", "behind": 5})
    check("line: same words for the whole stale spell (alarm once)", a == b and "Fri Dec 11" in a, (a, b))
    check("line: within the watch's 120 chars", len(a) <= CW.MAX_TXT, len(a))


# ------------------------------------------------------------------------------------------------ open ask reuse
def t_open_request():
    now = et(2026, 12, 14, 23, 23)
    m = [req("aaaaaa01", "2026-12-11", now - 2 * 3600)]
    r = DP.open_request("2026-12-11", now, m)
    check("open_request: an unanswered ask 2 h old is reused", r and r["id"] == "aaaaaa01", r)
    check("open_request: answered = not reused", DP.open_request("2026-12-11", now, m + [ans("aaaaaa01", now - 3600)]) is None)
    check("open_request: an answer's also list counts as answered",
          DP.open_request("2026-12-11", now, m + [msg(now - 60, {"kind": DF.ANS_KIND, "req": "zzzzzz99", "also": ["aaaaaa01"]})]) is None)
    check("open_request: older than REUSE_S = ask again", DP.open_request("2026-12-11", now,
                                                                      [req("aaaaaa02", "2026-12-11", now - DP.REUSE_S - 120)]) is None)
    check("open_request: it asks from a LATER day than needed = not reused",
          DP.open_request("2026-12-10", now, m) is None)
    check("open_request: an order-flow ask is never reused for bars",
          DP.open_request("2026-12-11", now, [req("aaaaaa03", "2026-12-11", now - 600, what="of")]) is None)
    two = [req("aaaaaa04", "2026-12-11", now - 7000), req("aaaaaa05", "2026-12-11", now - 600)]
    check("open_request: the newest open ask", (DP.open_request("2026-12-11", now, two) or {}).get("id") == "aaaaaa05")


class Patch:
    def __init__(self):
        self.saved = []

    def set(self, mod, name, val):
        self.saved.append((mod, name, getattr(mod, name)))
        setattr(mod, name, val)

    def undo(self):
        for mod, name, val in reversed(self.saved):
            setattr(mod, name, val)


def args(tmp, **kw):
    a = argparse.Namespace(since=None, data=os.path.join(tmp, "d"), out=os.path.join(tmp, "out"), wait=0, no_import=True,
                           dry_run=True, no_context=True, force=False, remote="olympus")
    for k, v in kw.items():
        setattr(a, k, v)
    return a


def t_latest_reuse(tmp):
    P = Patch()
    posted = []
    try:
        P.set(DP, "answers_on_topic", lambda now=None, since="3h": (True, []))
        P.set(DP, "open_request", lambda since, now=None, msgs=None: {"id": "bbbbbb01", "since": "2026-12-11", "t": int(now) - 3600})
        P.set(DF, "post_request", lambda *a, **k: (posted.append(a), (True, "ok"))[1])
        write_bars(os.path.join(tmp, "d"), et(2026, 12, 11, 16, 55))
        rc = DP.latest(args(tmp, since="2026-12-11"), sleep=lambda s: None)
        check("latest: an open ask is waited for, no second ask posted", rc == 2 and not posted, (rc, posted))
        P.set(DP, "open_request", lambda since, now=None, msgs=None: None)
        rc = DP.latest(args(tmp, since="2026-12-11"), sleep=lambda s: None)
        check("latest: no open ask = ONE new ask", rc == 2 and len(posted) == 1, (rc, posted))
    finally:
        P.undo()


def t_latest_expired(tmp):
    """The answer on the topic is from a request 3 h ago: its file is gone (HTTP 404). Old code: return 1, nothing imported,
    nothing asked. Now: ask again."""
    P = Patch()
    posted = []
    try:
        old = {"req": "cccccc01", "days": 3, "from": "2026-12-11", "to": "2026-12-15", "url": "https://x/y", "size": 10,
               "sha256": "0" * 64, "made_t": 1}
        P.set(DP, "answers_on_topic", lambda now=None, since="3h": (True, [old]))
        P.set(DP, "open_request", lambda since, now=None, msgs=None: None)
        P.set(DP, "fetch_bundle", lambda x: (_ for _ in ()).throw(ValueError("download failed (HTTP 404)")))
        P.set(DF, "post_request", lambda *a, **k: (posted.append(a), (True, "ok"))[1])
        rc = DP.latest(args(tmp, since="2026-12-11"), sleep=lambda s: None)
        check("latest: an expired answer on the topic = ask again (not 'problem')", rc == 2 and len(posted) == 1, (rc, posted))
    finally:
        P.undo()


def t_catchup_current(tmp):
    P = Patch()
    try:
        d = os.path.join(tmp, "cur")
        write_bars(d, et(2026, 12, 14, 16, 55))
        P.set(BF, "check", lambda data_dir=None, now=None, files=BF.FILES: {
            "last_day": "2026-12-14", "need": "2026-12-14", "behind": 0, "stale": False, "file": "ES_5m", "last_t": 1})
        P.set(DP, "nightly", lambda a: (_ for _ in ()).throw(AssertionError("asked although current")))
        rc = DP.catchup(args(tmp, data=d, wait=None))
        check("catchup: current bars = 0, nothing asked", rc == 0, rc)
        calls = []
        P.set(BF, "check", lambda data_dir=None, now=None, files=BF.FILES: {
            "last_day": "2026-12-11", "need": "2026-12-14", "behind": 1, "stale": False, "file": "ES_5m", "last_t": 1})
        P.set(DP, "nightly", lambda a: (calls.append(a.wait), 0)[1])
        rc = DP.catchup(args(tmp, data=d, wait=None))
        check("catchup: behind = the nightly run with wait 0, still missing = 2", rc == 2 and calls == [0], (rc, calls))
    finally:
        P.undo()


# ------------------------------------------------------------------------------------------------ commit_data
def g(repo, *a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True)


def t_commit(tmp):
    repo = os.path.join(tmp, "repo")
    os.makedirs(os.path.join(repo, "data"))
    g(repo, "init", "-q")
    g(repo, "config", "user.email", "t@example.com")
    g(repo, "config", "user.name", "t")
    base = "time,o,h,l,c,v\n1,1,1,1,1,1\n2,2,2,2,2,2\n"
    for nm in ("NQ_1m", "NQ_5m", "ES_5m", "NQ_1d", "VIX_1d"):
        open(os.path.join(repo, "data", f"{nm}.csv"), "w").write(base)
    open(os.path.join(repo, "data", "NQ_rolls.json"), "w").write('{"anchor": "NQH27"}\n')
    open(os.path.join(repo, "data", "other.json"), "w").write("{}\n")
    g(repo, "add", "-A")
    g(repo, "commit", "-q", "-m", "base")
    old_repo = DP.REPO
    DP.REPO = repo
    try:
        check("tail_only: rows added", DP.tail_only(base.encode(), (base + "3,3,3,3,3,3\n").encode()))
        check("tail_only: last row rewritten (a daily bar completed)",
              DP.tail_only(base.encode(), base.replace("2,2,2,2,2,2", "2,2,9,2,8,2").encode() + b"3,3,3,3,3,3\n"))
        check("tail_only: an older row changed = no", not DP.tail_only(base.encode(), base.replace("1,1,1", "9,1,1").encode()))
        check("tail_only: truncated = no", not DP.tail_only(base.encode(), b"time,o,h,l,c,v\n"))
        rc, lines = DP.commit_data()
        check("commit_data: nothing changed = 3", rc == 3, (rc, lines))
        for nm in ("NQ_1m", "NQ_5m", "ES_5m"):
            open(os.path.join(repo, "data", f"{nm}.csv"), "a").write("3,3,3,3,3,3\n")
        open(os.path.join(repo, "data", "VIX_1d.csv"), "w").write(base.replace("1,1,1", "7,1,1"))   # context rewrite: skipped
        open(os.path.join(repo, "data", "other.json"), "w").write('{"x": 1}\n')                    # never committed
        rc, lines = DP.commit_data()
        files = g(repo, "show", "--name-only", "--format=", "HEAD").stdout.split()
        check("commit_data: append-only price files committed", rc == 0 and sorted(files) == ["data/ES_5m.csv", "data/NQ_1m.csv",
                                                                                              "data/NQ_5m.csv"], (rc, lines, files))
        check("commit_data: a rewritten context file is skipped, said so", any("VIX_1d" in ln for ln in lines), lines)
        check("commit_data: other data files stay uncommitted", "data/other.json" in g(repo, "diff", "--name-only").stdout)
        check("commit_data: message says data: PC bars to", g(repo, "log", "-1", "--format=%s").stdout.startswith("data: PC bars to"))
        # a roll: older rows of a price file rewritten
        open(os.path.join(repo, "data", "NQ_5m.csv"), "w").write(base.replace("1,1,1,1,1,1", "1,5,5,5,5,1") + "3,3,3,3,3,3\n4,4,4,4,4,4\n")
        head = g(repo, "rev-parse", "HEAD").stdout
        rc, lines = DP.commit_data()
        check("commit_data: back-adjusted older bars = refused (4), nothing committed",
              rc == 4 and g(repo, "rev-parse", "HEAD").stdout == head and "NQ_5m" in lines[0], (rc, lines))
        g(repo, "checkout", "-q", "--", "data/NQ_5m.csv")
        open(os.path.join(repo, "data", "NQ_1m.csv"), "a").write("4,4,4,4,4,4\n")
        open(os.path.join(repo, "data", "NQ_rolls.json"), "w").write('{"anchor": "NQM27"}\n')
        rc, lines = DP.commit_data()
        check("commit_data: a changed roll file = refused for the lead", rc == 4 and "rolls" in lines[0] and
              g(repo, "rev-parse", "HEAD").stdout == head, (rc, lines))
    finally:
        DP.REPO = old_repo


# ------------------------------------------------------------------------------------------------ the watch's alarm
def t_watch():
    old_off = CW.PC_OFF
    CW.PC_OFF = os.path.join(tempfile.gettempdir(), "no-such-dir-dp", "pc_off.json")   # the real file lists 12-16 (PC off)
    try:
        _t_watch()
    finally:
        CW.PC_OFF = old_off


def _t_watch():
    now = et(2026, 12, 15, 18)
    stale = {"stale": True, "last_day": "2026-12-11", "need": "2026-12-15", "behind": 2}
    a = CW._bars_items({"bars": stale}, now)
    check("watch: stale = one warn line data:bars", len(a) == 1 and a[0]["lvl"] == "warn" and a[0]["k"] == "data:bars", a)
    b = CW._bars_items({"bars": dict(stale, behind=3)}, now + 86400)
    check("watch: next day, same spell = same words (no re-push)", a[0]["txt"] == b[0]["txt"], (a, b))
    check("watch: current = no line", CW._bars_items({"bars": {"stale": False, "last_day": "2026-12-15"}}, now) == [])
    check("watch: no bars info = no line", CW._bars_items({}, now) == [])
    # merge + should_push: the line pushes when it appears, not on the next hourly run
    doc1 = CW.merge(None, CW.items({"now": now, "bars": stale}), now)
    doc2 = CW.merge(doc1, CW.items({"now": now + 3600, "bars": stale}), now + 3600)
    m1, m2 = CW.material(doc1), CW.material(doc2)
    check("watch: an hour later the material lines are unchanged (alarm once)", m1 == m2, (m1, m2))
    check("watch: the line is in the material (pushed when it appears)", any("data:bars" in str(x) for x in m1), m1)
    doc3 = CW.merge(doc2, CW.items({"now": now + 7200, "bars": {"stale": False, "last_day": "2026-12-15"}}), now + 7200)
    check("watch: caught up = 'Fixed' line", any(str(it.get("k", "")).startswith("fixed:") and "bars" in it.get("k", "")
                                                 for it in doc3.get("items", [])), doc3.get("items"))


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        t_sessions()
        t_check(tmp)
        t_open_request()
        t_latest_reuse(tmp)
        t_latest_expired(tmp)
        t_catchup_current(tmp)
        t_commit(tmp)
        t_watch()
    bad = RES.count(False)
    print(f"\n{len(RES) - bad}/{len(RES)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
