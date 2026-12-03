"""e3-fastlane (owner 2026-12-03: "get updates asap, not after 4"): engine/autoupdate midday rules.
  a. a real temp repo, Wed 10:00 ET: a site-only update is taken (no restart, no pip, the quick tests at low priority with a cap,
     no PC self-test); bot code is held with NOTHING touched (HEAD, files); a failing test rolls the site update back as today
  b. midday_bot_reason: flag off -> held; flag on + LIT done + flat + Sim -> allowed; LIT not done / an open leg / ATLAS still in
     its window / BLITZ armed / a real eval without auto-resume / an account's open NinjaTrader leg -> held, each named
  c. flag on + everything done: the bot-code update runs midday (restart + crash guard); DailyUpdater: 'midday' every 15 min only
     inside 01:50-16:00 ET (hourly / daily untouched); a bot no longer flat right before the restart = the update is undone
  d. the phone's 'update' (engine/remote_ctl) in the trading hours: site-only applied even with a trade open; bot code refused
     with the flag off; outside the hours the old path
  e. red team: the undo before the restart is the full rollback (a bot-made file the tests rewrote no longer blocks it); a change
     to requirements.txt waits for the evening even with the flag on; one update at a time (file lock, stale lock taken over);
     a site apply keeps the bot's own lines in a bot-written tracked file; research/orderflow/*.py is bot code; a stuck failure
     alerts once per commit
    python -X utf8 -m tests.test_autoupdate_fastlane
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine import autoupdate as au  # noqa: E402
from tests.test_autoupdate_paths import Repo  # noqa: E402

RES = []
OK_T = [["-c", "import sys; sys.exit(0)"]]
BAD_T = [["-c", "import sys; sys.exit(3)"]]
WED10 = dt.datetime(2026, 12, 2, 10, 0, tzinfo=au.ET).timestamp()
WED1545 = dt.datetime(2026, 12, 2, 15, 45, tzinfo=au.ET).timestamp()
WED17 = dt.datetime(2026, 12, 2, 17, 10, tzinfo=au.ET).timestamp()


def ok(cond, name, info=""):
    RES.append(bool(cond))
    print(("  PASS " if cond else "  FAIL ") + name + ("" if cond or not info else f"  -> {str(info)[:400]}"))


class Spy(au.Shell):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.calls = []

    def py(self, args, timeout=600, low=False):
        self.calls.append((list(args), timeout, low))
        return super().py(args, timeout=timeout, low=low)


class Bot:
    def __init__(self, stage_done=True, **kw):
        self.running = True
        self.cfg = {"adapter": "ninjatrader", "nt_account": "Sim101", "armed": True}
        self.state = {"day_trades": 1} if stage_done else {"model_state": "waiting for a sweep"}
        self.adapter = type("A", (), {"legs": []})()
        self._open_routed = None
        for k in ("acct_b", "acct_r", "acct_r2", "acct_r3", "acct_c", "acct_rb", "acct_rb2", "acct_rb3", "fleet"):
            setattr(self, k, None)
        self.acct_x = {}
        self.accts = None
        for k, v in kw.items():
            setattr(self, k, v)


class Atlas:
    def __init__(self, keys):
        self.spec = {"keys": keys}
        self.adapter = type("A", (), {"legs": []})()
        self.open_t = None

    def position(self):
        return None


def run(r, state, now=WED10, tests=OK_T, bot_ok="the midday bot update is off"):
    r.sh = Spy(cwd=r.pc)
    st = {**state, "enabled": True}
    return au.run_update(r.sh, "midday", now=now, state=st, tests=tests, branch="main", env={}, bot_ok=bot_ok)


def part_a(tmp):
    print("a. site-only at 10:00 ET Wednesday; bot code held")
    r = Repo(os.path.join(tmp, "a"))
    new = r.push({"tools/web_public/index.html": "<p>v2</p>\n", "docs/X.md": "x\n"}, "site")
    res = run(r, {})
    ok(res["status"] == "updated" and res["restart"] is False and res.get("site_only") and r.head() == new,
       "site-only: applied in the trading hours, the bot keeps running (no restart)", res)
    ok(r.sh.calls and all(low and t == au.MIDDAY_TEST_TIMEOUT_S for _a, t, low in r.sh.calls)
       and not any("pip" in " ".join(a) or "pc_selftest" in " ".join(a) for a, _t, _l in r.sh.calls),
       "its quick tests ran at low priority with the cap; no pip, no PC self-test", r.sh.calls)
    old = r.head()
    bot = r.push({"engine/bot.py": "X = 2\n", "tools/web_public/index.html": "<p>v3</p>\n"}, "bot + site")
    res = run(r, {})
    ok(res["status"] == "skipped" and r.head() == old and "bot code changed" in res["reason"] and "engine/bot.py" in res["reason"]
       and not res.get("alert") and not r.sh.calls, "bot code at 10:00: held, HEAD untouched, no tests, no alert", res)
    ok(open(os.path.join(r.pc, "engine", "bot.py")).read() == "X = 1\n", "the bot file on disk is the old one")
    rk = Repo(os.path.join(tmp, "ak"))
    rk.push({"engine/bot.py": "X = 5\n"}, "bot on main")
    git_ = __import__("subprocess").run
    git_(["git", "fetch", "-q", "origin"], cwd=rk.pc, check=True)
    git_(["git", "checkout", "origin/main", "--", "engine/bot.py"], cwd=rk.pc, check=True)   # a hand checkout from main
    git_(["git", "-C", rk.dev, "revert", "--no-edit", "HEAD"], check=True, capture_output=True)
    rk.push({"docs/Z.md": "z\n"}, "site after the revert")
    hk = rk.head()
    res = run(rk, {})
    ok(res["status"] == "skipped" and rk.head() == hk and open(os.path.join(rk.pc, "engine", "bot.py")).read() == "X = 5\n",
       "a bot file checked out from main by hand would be reset to HEAD: held midday, the file untouched", res)
    r2 = Repo(os.path.join(tmp, "a2"))
    o2 = r2.head()
    r2.push({"docs/Y.md": "y\n"}, "site")
    res = run(r2, {}, tests=BAD_T)
    ok(res["status"] == "rolled_back" and r2.head() == o2 and res.get("bad_sha"), "a failing self-test rolls the site update back", res)
    return r, bot


def part_b(tmp):
    print("b. midday_bot_reason")
    root = os.path.join(tmp, "broot")
    os.makedirs(os.path.join(root, "data"))
    on = {"fast_update": True}
    R = lambda bot, st=on, now=WED10: au.midday_bot_reason(bot, now, st, root=root, optin={})
    ok("off" in (R(Bot(), {}) or ""), "flag off (default) -> held", R(Bot(), {}))
    ok(R(Bot()) is None, "flag on, LIT done, flat, Sim -> allowed", R(Bot()))
    ok("LIT is not done" in (R(Bot(stage_done=False)) or ""), "LIT not done -> held", R(Bot(stage_done=False)))
    b = Bot()
    b.adapter.legs = [{"status": "protected"}]
    ok("not flat" in (R(b) or ""), "an open NinjaTrader leg -> held", R(b))
    ok("15:30" in (R(Bot(acct_b=Atlas(["macd_sweep", "sh_trend"]))) or ""), "ATLAS (trend member) can still enter until 15:30 -> held")
    ok(R(Bot(acct_b=Atlas(["macd_sweep", "sr_nyreclaim"])), now=dt.datetime(2026, 12, 2, 12, 5, tzinfo=au.ET).timestamp()) is None,
       "ATLAS past its last window (12:00) -> allowed")
    ok("no known last entry" in (R(Bot(acct_b=Atlas(["new_member"]))) or ""), "an unknown ATLAS member -> held (fail-closed)")
    ok("BLITZ" in (R(Bot(acct_c=object())) or ""), "BLITZ armed -> held")
    two = Bot()
    two.cfg = {**two.cfg, "params": {"max_per_day": 2}}
    ok("2 trades a day" in (R(two) or ""), "LIT set to 2 a day with 1 taken -> held (not done)", R(two))
    two.state = {"day_trades": 2}
    ok(R(two) is None, "... both taken -> allowed")
    real = Bot()
    real.cfg = {"adapter": "ninjatrader", "nt_account": "MFFUEVAL123", "armed": True}
    why = R(real)
    ok(why and "auto-resume" in why, "a real eval without auto-resume -> held, says what it needs", why)
    with open(os.path.join(root, "data", "ninjatrader_state_acctb.json"), "w") as fh:
        json.dump({"legs": [{"status": "unprotected"}]}, fh)
    ok("not flat" in (R(Bot()) or ""), "another account's open leg on disk -> held", R(Bot()))
    os.remove(os.path.join(root, "data", "ninjatrader_state_acctb.json"))


def part_c(tmp, r, bot_sha):
    print("c. flag on + all done: the bot update runs midday; DailyUpdater")
    res = run(r, {"fast_update": True}, now=WED1545, bot_ok=None)
    ok(res["status"] == "updated" and res["restart"] is True and r.head() == bot_sha, "bot code applied midday (restart)", res)
    sp = os.path.join(tmp, "c.json")
    au.record(res, path=sp)
    s = au.load_state(sp)
    ok(s.get("crash_guard", {}).get("new") == bot_sha and s.get("last_midday") == au.quarter_key(WED1545),
       "the crash guard is armed; the 15-minute key recorded", s)
    du = au.DailyUpdater(Bot(), clock=lambda: WED10, state_path=sp)
    au.save_state({**au.load_state(sp), "enabled": True, "last_midday": None}, sp)
    ok(du.due_mode(WED10) == "midday", "10:00 ET Wednesday: a midday check is due")
    au.save_state({**au.load_state(sp), "last_midday": au.quarter_key(WED10)}, sp)
    ok(du.due_mode(WED10 + 600) is None and du.due_mode(WED10 + 900) == "midday", "then not again for 15 minutes")
    ok(du.due_mode(WED17) == "daily", "17:10 ET: the daily check as before (midday only in the trading hours)")
    ok(au.window_reason(WED17 + 3600 * 3, "midday") is not None, "midday mode outside 01:50-16:00 ET: refused")
    # undone before the restart: the bot is not flat any more when the tests end
    r3 = Repo(os.path.join(tmp, "c3"))
    o3 = r3.head()
    r3.push({"engine/bot.py": "X = 9\n"}, "bot")
    sp3 = os.path.join(tmp, "c3.json")
    au.save_state({"enabled": True, "fast_update": True}, sp3)
    b = Bot()
    exits = []
    du3 = au.DailyUpdater(b, clock=lambda: WED1545, state_path=sp3, exit_fn=exits.append)
    keep = au.midday_bot_reason
    calls = {"n": 0}

    def flaky(*a, **k):
        calls["n"] += 1
        return None if calls["n"] == 1 else "not flat: a hand trade opened"
    au.midday_bot_reason = flaky
    try:
        out = du3.check_once(WED1545, sh=au.Shell(cwd=r3.pc), tests=OK_T)
    finally:
        au.midday_bot_reason = keep
    ok(out and out["status"] == "skipped" and not exits and r3.head() == o3 and "undone before the restart" in out["reason"],
       "not flat any more right before the restart: the update is undone, no restart", out)
    ok(not au.load_state(sp3).get("bad_sha"), "... and not marked bad (taken at the next allowed moment)")


def part_d(tmp):
    print("d. the phone's update in the trading hours")
    from engine import remote_ctl as RC
    src = open(os.path.join(ROOT, "engine", "remote_ctl.py"), encoding="utf-8").read()
    g = src[src.index("    def _gated("):]
    ok(g.index('if cmd == "update" and au.in_blackout(now)') < g.index("why = self._flat()"),
       "the midday branch runs before the flat check (a site update needs no flat bot)")
    seen = []

    class B:
        running = True
        state = {"position": {"dir": 1}}
    ctl = RC.RemoteControl.__new__(RC.RemoteControl)
    ctl.bot = B()
    ctl.hooks = {"update_midday": lambda: seen.append("mid") or {"status": "updated", "reason": "site / docs only", "restart": False},
                 "update": lambda **k: seen.append("old") or {"status": "up_to_date", "reason": "x"}}
    ctl._env = lambda: {"LE_SUPERVISED": "1"}
    ctl._flat = lambda: "LIT is in a trade"
    st, msg = ctl._gated("update", WED10)
    ok(st == "done" and "site update applied" in msg and seen == ["mid"], "10:00 ET with a trade open: the site update is applied", (st, msg))
    ctl.hooks["update_midday"] = lambda: {"status": "skipped", "reason": "bot code changed (engine/x.py): waits for 16:00 ET (off)"}
    st, msg = ctl._gated("update", WED10)
    ok(st == "refused" and "bot code changed" in msg, "bot code with the flag off: refused, nothing touched", (st, msg))
    st, msg = ctl._gated("update", WED17)
    ok(st == "refused" and "not flat" in msg, "17:10 ET: the old path (flat first)", (st, msg))


def part_e(tmp):
    print("e. red team fixes")
    import subprocess as sp_
    # 1. undo = the full rollback
    r = Repo(os.path.join(tmp, "e1"))
    r.push({"data/GEX_1d.csv": "t,v\n1,2\n"}, "gex")
    au.run_update(au.Shell(cwd=r.pc), "manual", now=WED17 + 86400 * 3, state={"enabled": True}, tests=OK_T, branch="main", env={})
    old = r.head()
    r.push({"engine/bot.py": "X = 7\n", "data/GEX_1d.csv": "t,v\n1,3\n"}, "bot + gex")
    rewrite = [["-c", "open('data/GEX_1d.csv','w').write('t,v\\n9,9\\n')"]]          # the running bot rewrites it meanwhile
    res = au.run_update(au.Shell(cwd=r.pc), "midday", now=WED1545, state={"enabled": True}, tests=rewrite, branch="main", env={},
                        bot_ok=None, recheck=lambda: "not flat: a hand trade opened")
    ok(res["status"] == "skipped" and r.head() == old and not res.get("bad_sha") and not res.get("restart")
       and "undone before the restart" in res["reason"], "undo before the restart with a bot-rewritten file: back on the old commit", res)
    # 2. pip inputs
    r2 = Repo(os.path.join(tmp, "e2"))
    h2 = r2.head()
    r2.push({"requirements.txt": "fastapi\n", "engine/bot.py": "X = 8\n"}, "deps")
    res = run(r2, {"fast_update": True}, now=WED1545, bot_ok=None)
    ok(res["status"] == "skipped" and r2.head() == h2 and "requirements.txt" in res["reason"] and not r2.sh.calls,
       "flag on, everything done, requirements.txt changed: waits for the evening, nothing run", res)
    # 3. one at a time
    r3 = Repo(os.path.join(tmp, "e3"))
    h3 = r3.head()
    r3.push({"docs/L.md": "l\n"}, "site")
    lp = au._lock_path(r3.pc)
    ok(au.take_lock(lp), "the lock is taken")
    res = run(r3, {})
    ok(res["status"] == "skipped" and "another update" in res["reason"] and r3.head() == h3, "a second update meanwhile: skipped", res)
    au.drop_lock(lp)
    res = run(r3, {})
    ok(res["status"] == "updated" and not os.path.exists(lp), "after it: runs, and the lock is gone again", res)
    au.take_lock(lp)
    os.utime(lp, (WED10 - 4 * 3600, WED10 - 4 * 3600))
    ok(au.take_lock(lp, now=WED10), "a 4-hour-old lock (a crashed run) is taken over")
    au.drop_lock(lp)
    # 4. bot-written tracked file keeps its local lines; research/orderflow/*.py = bot code
    r4 = Repo(os.path.join(tmp, "e4"))
    r4.push({"research/CONFLUENCE_LOG.md": "# log\n"}, "log")
    au.run_update(au.Shell(cwd=r4.pc), "manual", now=WED17 + 86400 * 3, state={"enabled": True}, tests=OK_T, branch="main", env={})
    with open(os.path.join(r4.pc, "research", "CONFLUENCE_LOG.md"), "a") as fh:
        fh.write("bot line 10:01\n")
    r4.push({"research/CONFLUENCE_LOG.md": "# log\nfrom the push\n", "docs/M.md": "m\n"}, "site + log")
    res = run(r4, {})
    txt = open(os.path.join(r4.pc, "research", "CONFLUENCE_LOG.md")).read()
    ok(res["status"] == "updated" and "bot line 10:01" in txt and not res.get("restart"),
       "a site apply in trading hours keeps the bot's own lines in research/CONFLUENCE_LOG.md", (res, txt))
    ok(not au.site_only("research/orderflow/of_study.py") and au.site_only("research/orderflow/NOTES.md")
       and au.needs_restart(["research/orderflow/lane.py"])[0], "research/orderflow/*.py is bot code (restart, never midday site-only)")
    # 5. a stuck failure alerts once per commit
    sp5 = os.path.join(tmp, "e5.json")
    au.save_state({"enabled": True}, sp5)
    du = au.DailyUpdater(Bot(), clock=lambda: WED10, state_path=sp5, exit_fn=lambda c: None)
    keep = au.run_update
    au.run_update = lambda *a, **k: {"t": int(WED10), "mode": "midday", "status": "failed", "reason": "x", "new": "a" * 40,
                                     "alert": True, "checked": True}
    sent = []
    keep_alert = au.alert_for
    au.alert_for = lambda res, sync=False: sent.append(res.get("alert"))
    try:
        du.check_once(WED10, optin={})
        au.save_state({**au.load_state(sp5), "last_midday": None}, sp5)
        du.check_once(WED10 + 900, optin={})
    finally:
        au.run_update, au.alert_for = keep, keep_alert
    ok(sent == [True, False], "the same failing commit: alerted once, not every 15 minutes", sent)


def main():
    tmp = tempfile.mkdtemp(prefix="le_fastlane_")
    au.LOG_DIR = os.path.join(tmp, "logs")
    keep_flat = au.accounts_flat_reason
    try:
        r, bot_sha = part_a(tmp)
        part_b(tmp)
        au.accounts_flat_reason = lambda root=None: None          # the PC's own data/ is not part of these temp repos
        part_c(tmp, r, bot_sha)
        part_d(tmp)
        part_e(tmp)
    finally:
        au.accounts_flat_reason = keep_flat
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
