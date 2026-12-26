"""ONE MESSAGE, EVERYTHING CHECKED (owner 2026-12-20: "when I get back, I need one message that will run everything again").

tools/run_everything.py on synthetic PC posts (no real account ids):
  a. tonight's case   Sun 12-20 18:45 ET: no live bars + both Rapids not in NinjaTrader + 'Connect on startup' OFF -> the ONE next click
                      is Connections (it brings back the data and both Rapids), then Reload NinjaScript if still frozen, then the
                      'Connect on startup' tick; the Rapids' keep-alive day re-counted as Mon 12-21 although the post says Tue 12-22
  b. every account listed, bars still frozen -> Reload NinjaScript first (the chart's feed script, not a connection)
  c. only 'Connect on startup' off -> that tick is the one click; d. everything fine -> ALL GREEN, no click
  e. silent PC: a planned off day -> 'PC off (your choice)', any other day -> BOTS_BACK; NinjaTrader closed -> BOTS_BACK
  f. an on-but-unarmed account is named (the owner's phrase arms it; never Claude); a hidden bot's key is never printed
  g. never raises (junk in, a plain line out); the CLI on a saved post prints the click and exits 1 (0 when green)

    python -X utf8 -m tests.test_run_everything
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402
from tools import run_everything as R  # noqa: E402

check = AK.check
ET = ZoneInfo("America/New_York")


def ts(y, mo, d, h, mi=0) -> int:
    return int(dt.datetime(y, mo, d, h, mi, tzinfo=ET).timestamp())


NOW = ts(2026, 12, 20, 18, 47)
T = ts(2026, 12, 20, 18, 45)


def k7row(i, nm, lf, hard, left, act):
    return {"id": i, "nm": nm, "lf": lf, "base": "fill", "dl": hard, "hard": hard, "left": left, "ses": 2, "act": act, "on": True,
            "lvl": "bad" if left <= 1 else "warn"}


BASE = {
    "t": T, "price": 28128.5,
    "pc": {"running": True, "t": T},
    "pc_verdict": {"code": "FEED", "label": "FEED STALE", "reason": "FEED STALE: no fresh NinjaTrader bars (last 1-minute bar 2 days "
                   "old), no new entries. Re-add LE_BarFeed on the MNQ 5-minute chart."},
    "reporter": {"server": True, "nt": True, "market_open": True, "problems": ["feed_stale"], "nc": 1},
    "ar": {"lit": [1, 1], "atlas": [1, 1], "rapid": [1, 1], "rapid2": [1, 1], "b25k_2": [1, 1], "hiddenbot": [1, 0]},
    "nt": {"a": [["1", "mffu50k_eval", "F"], ["2", "b25k_2", "F"], ["3", "atlas", "F"]]},
    "ck": {"nt": [1, 1, 0]},
    "k7": {"a": [k7row("rapid", "Rapid EOD 25K", "2026-12-15", "2026-12-22", 1, "2026-12-22"),
                 k7row("rapid2", "Rapid EOD 25K #2", "2026-12-15", "2026-12-22", 1, "2026-12-22"),
                 k7row("mffu50k_eval", "Zlarior 50K", "2026-12-17", "2026-12-24", 3, "2026-12-23")]},
}


def run(post, now=NOW, off=(), hide=("hiddenbot",)):
    return R.check(post, now, off_days=list(off), hide=hide)


def test_cases():
    r = run(BASE)
    acc = {a["key"]: a for a in r["accounts"]}
    check("a. the one next click = NinjaTrader Connections (brings back the data and both Rapids)",
          r["next"] == R.CLICK["connect"] and not r["green"], r["next"])
    check("a. then Reload NinjaScript if still frozen; never a 'Connect on startup' tick (his NinjaTrader has no Configure)",
          len(r["then"]) == 1 and "Reload NinjaScript" in r["then"][0] and R.CLICK["autostart"] not in r["then"], r["then"])
    check("a. both Rapids read 'NOT in NinjaTrader', the other three yes; data FROZEN at the price",
          acc["rapid"]["listed"] is False and acc["rapid2"]["listed"] is False and acc["lit"]["listed"] and acc["atlas"]["listed"]
          and acc["b25k_2"]["listed"] and r["data"].startswith("FROZEN at 28128.5"), (acc, r["data"]))
    check("a. the Rapids' keep-alive day re-counted with today's clock: Mon 12-21 (the PC's old post said Tue 12-22); MFFU's last day Tue 12-22",
          "keep-alive Mon 12-21" in acc["rapid"]["clock"] and "last day Tue 12-22 (1 day)" in acc["rapid"]["clock"], acc["rapid"]["clock"])
    check("a. the Rapids' red clock says a keep-alive cannot reach them (not listed): 1 MNQ by hand by Tue 12-22",
          sum("Rapid EOD 25K" in i and "1 MNQ by hand" in i for i in r["issues"]) == 2, r["issues"])
    txt = R.render(r)
    check("a. the printout: PC line, data, 5 accounts, the click; the hidden bot never printed",
          txt.count("in NinjaTrader") == 5 and "NEXT CLICK: In NinjaTrader: Connections" in txt and "hiddenbot" not in txt.lower(), txt)

    b = copy.deepcopy(BASE)
    b["nt"]["a"] += [["4", "rapid", "F"], ["5", "rapid2", "F"]]
    rb = run(b)
    check("b. every account listed, bars still frozen -> Reload NinjaScript is the one click (not Connections)",
          rb["next"] == R.CLICK["reload"] and R.CLICK["connect"] not in rb["then"], (rb["next"], rb["then"]))

    c = copy.deepcopy(b)
    c["pc_verdict"], c["reporter"]["problems"] = {"code": "OK"}, []
    rc = run(c)
    check("c. only 'Connect on startup' read off -> ALL GREEN, no click (owner 12-21: the box is not in his NinjaTrader)",
          rc["green"] and rc["next"] == "" and not rc["then"] and "Connect on startup" not in R.render(rc), rc)
    d = copy.deepcopy(c)
    d["ck"]["nt"] = [1, 1, 1]
    rd = run(d)
    check("d. everything fine -> ALL GREEN, no click", rd["green"] and rd["next"] == "" and "ALL GREEN" in R.render(rd), rd)

    s = copy.deepcopy(BASE)
    s["t"] = s["pc"]["t"] = NOW - 3600
    off = run(s, off=["2026-12-20"])
    on = run(s)
    check("e. a silent PC on a planned off day reads 'PC off today (your choice)'; any other day = BOTS_BACK",
          off["pc"].startswith("PC off today (your choice)") and on["pc"].startswith("PC SILENT") and on["next"] == R.CLICK["pc"], (off, on))
    check("e. a planned off day's click is START_BOT.bat (his Stop cleared the armed state; BOTS_BACK never arms a real account)",
          "START_BOT.bat" in off["next"] and off["next"].startswith("Turn the PC on") and "I ACCEPT" not in off["next"], off["next"])
    b = copy.deepcopy(d)
    b["pc"]["running"] = False
    b["reporter"].update(server=True, nt=False, problems=["bot_stopped", "nt_down"])
    rb = run(b)
    dn = copy.deepcopy(d)
    dn["reporter"].update(server=False, problems=["bot_down"])
    check("e. the server answers but the bot is stopped -> START_BOT.bat, one click; the server down (a crash) -> BOTS_BACK.bat",
          rb["next"] == R.CLICK["start"] and R.CLICK["bot"] not in rb["then"] and run(dn)["next"] == R.CLICK["bot"], (rb, run(dn)["next"]))
    n = copy.deepcopy(d)
    n["reporter"]["nt"] = False
    rn = run(n)
    check("e. NinjaTrader closed -> BOTS_BACK.bat (it opens NinjaTrader and waits for bars)", rn["next"] == R.CLICK["bot"]
          and "Bot OFF: NinjaTrader closed" in rn["pc"], rn)
    none = run(None)
    check("e. nothing heard at all -> PC SILENT + BOTS_BACK", none["pc"].startswith("PC SILENT") and none["next"] == R.CLICK["pc"], none)

    u = copy.deepcopy(d)
    u["ar"]["atlas"] = [1, 0]
    ru = run(u)
    check("f. an on-but-unarmed account is named (the owner's phrase arms it; Claude never does)",
          any("ATLAS 25K is on but not armed" in i for i in ru["issues"]) and not ru["green"], ru["issues"])
    check("f. a hidden bot's key never becomes an account row", all(a["key"] != "hiddenbot" for a in r["accounts"]), r["accounts"])

    # finder 12-25: the stopped bot's post had only lit + atlas in "ar"; the Rapid EOD 25K (same last day) was missing from the checklist
    m = copy.deepcopy(d)
    m["ar"] = {"lit": [0, 0], "atlas": [0, 0]}
    m["k7"] = {"a": [{"id": i, "nm": i, "lf": "2026-12-21", "base": "fill", "hard": "2026-12-28", "left": 3, "act": "2026-12-28", "on": True,
                      "lvl": "warn"} for i in ("atlas", "rapid", "b25k_2", "mffu50k_eval", "rapid2", "hiddenbot")]}
    rm = run(m)
    check("f. every account with a 7-day clock has a row even when the post's bots leave it out (each once, no hidden bot)",
          [a["key"] for a in rm["accounts"]] == ["lit", "b25k_2", "atlas", "rapid", "rapid2"] and all(a["clock"] for a in rm["accounts"]), rm["accounts"])
    m["pc"] = {**(m.get("pc") or {}), "running": True}
    m["reporter"] = {**(m.get("reporter") or {}), "problems": [], "server": True, "nt": True, "nc": 5}
    ro = run(m)
    check("f. the bot is ON without an account that has a clock: named, never ALL GREEN",
          any("Rapid EOD 25K: the bot is on without this account" in i for i in ro["issues"]) and not ro["green"], ro["issues"])
    m["reporter"]["problems"], m["pc"]["running"] = ["bot_stopped"], False
    rs = run(m)
    check("f. a stopped bot does not repeat it per account (one click turns them all on)",
          not any("without this account" in i for i in rs["issues"]) and rs["next"] == R.CLICK["start"], rs["issues"])

    # 2026-12-20: the PC sat on 12-15 code (655 commits) and that code counts NinjaTrader's Simulation connection for 'Connect
    # on startup' (the owner's NinjaTrader has no Configure for it): old code = no autostart ask, one UPDATE.bat click instead
    a = copy.deepcopy(d)
    a["ck"] = {"nt": [1, 1, 0], "up": {"v": "abc1234"}}
    old = R.check(a, NOW, off_days=(), hide=("hiddenbot",), code={"sha": "abc1234", "days": 5.0, "behind": 655, "sim_fix": False})
    new = R.check(a, NOW, off_days=(), hide=("hiddenbot",), code={"sha": "abc1234", "days": 0.2, "behind": 3, "sim_fix": True})
    unk = R.check(a, NOW, off_days=(), hide=("hiddenbot",), code={})
    check("g. old PC code: no 'Connect on startup' ask, ONE UPDATE.bat click with the days and updates waiting",
          old["autostart"] is None and R.CLICK["autostart"] not in [old["next"]] + old["then"] and R.CLICK["update"] in [old["next"]] + old["then"]
          and any("5 days ago (655 updates waiting" in i for i in old["issues"]), old)
    check("g. current PC code: no 'Connect on startup' ask either, no update click", new["autostart"] is None
          and R.CLICK["autostart"] not in [new["next"]] + new["then"] and R.CLICK["update"] not in [new["next"]] + new["then"], new)
    check("g. unknown PC code (git cannot tell): no ask, no update click", unk["autostart"] is None
          and R.CLICK["autostart"] not in [unk["next"]] + unk["then"] and R.CLICK["update"] not in [unk["next"]] + unk["then"], unk)
    check("g. BOTS_BACK is named by its real place (tools\\bat, or TRADE_HOME M -> 7), not 'on the desktop'",
          "on the desktop" not in R.CLICK["pc"] + R.CLICK["bot"] and "tools\\bat\\BOTS_BACK.bat" in R.CLICK["bot"])
    x = copy.deepcopy(a)
    x["pw"] = [[NOW - 3600, "x"], [NOW - 40000, "x"], [NOW - 90000, "b"], [NOW - 400000, "x"], "junk", [None, "x"]]
    px, p1 = R.check(x, NOW, off_days=(), hide=("hiddenbot",), code={}), R.check({**x, "pw": [[NOW - 3600, "x"], [NOW - 50, "s7"]]}, NOW, off_days=(), hide=("hiddenbot",), code={})
    check("h. two unclean PC restarts in 3 days are said, never an issue or a click; one, a sleep or an old one is not",
          "2 times in 3 days" in px["power"] and px["power"] in R.render(px) and px["issues"] == p1["issues"] and px["next"] == p1["next"] and p1["power"] == "", (px, p1))
    check("h. a silent PC still shows it", "2 times" in R.check({**x, "t": NOW - 30000}, NOW, off_days=(), hide=("hiddenbot",), code={})["power"])
    ci = R.code_info("zzz-not-a-sha")
    check("g. code_info: a junk sha = {} (unknown), never raises", ci == {}, ci)


def test_junk_and_cli():
    ok = True
    for j in (None, "x", 3, [], {"t": "x"}, {"t": NOW, "ar": "x", "nt": {"a": 5}, "k7": {"a": [None, 2]}, "ck": {"nt": "x"}}):
        try:
            R.render(R.check(j, NOW))
        except Exception as e:  # noqa: BLE001
            ok = False
            print("raised on", j, e)
    check("g. never raises on junk", ok)
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "post.json")
        json.dump(BASE, open(p, "w", encoding="utf-8"))
        cp = subprocess.run([sys.executable, "-X", "utf8", os.path.join(AK.ROOT, "tools", "run_everything.py"), "--post", p, "--now", str(NOW)],
                            capture_output=True, text=True, timeout=60)
        check("g. the CLI on a saved post prints the click and exits 1 (not green)", cp.returncode == 1 and "NEXT CLICK" in cp.stdout,
              (cp.returncode, cp.stdout[-300:], cp.stderr[-300:]))


if __name__ == "__main__":
    test_cases()
    test_junk_and_cli()
    AK.finish()
