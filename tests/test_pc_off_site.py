"""Planned PC-off days on the site (lead 2026-12-18; owner: tired of 'the PC hasn't reported', PC off Fri-Sun on purpose).

tools/web_public/pc_off.json = the site copy of research/livegap/pc_off.json (days added only on the owner's word). On such a day a
silent PC reads calm grey 'PC off (your choice)' everywhere instead of the red 'PC silent' / 'Not heard' alarm; a DOWN / OFF report
from the PC itself still wins (then the PC is on), and every other day is unchanged.

a. static: the two day lists are equal; Home's dot, the activity list, the trading words and the bot light honour the flag; the bot
   light fetches ../pc_off.json?t= (network only in the worker, never a stale copy).
b. node: ren-live model + ops + twowords on a synthetic home.json (PC last heard 15 h ago), and the bot light's pure model.

Run: python tests/test_pc_off_site.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

check = AK.check
WEB = os.path.join(ROOT, "tools", "web_public")
REN = os.path.join(WEB, "renaissance")
NOW = int(datetime(2026, 12, 19, 15, 0, tzinfo=timezone.utc).timestamp())   # Sat Dec 19, 10:00 AM ET
DAY = "2026-12-19"


def read(p: str) -> str:
    with open(p, encoding="utf-8") as fh:
        return fh.read()


def static() -> None:
    src = json.loads(read(os.path.join(ROOT, "research", "livegap", "pc_off.json")))
    site = json.loads(read(os.path.join(WEB, "pc_off.json")))
    check("a. tools/web_public/pc_off.json days == research/livegap/pc_off.json days (add a day to both, only on the owner's word)",
          sorted(map(str, site.get("days", []))) == sorted(map(str, src.get("days", []))), (site.get("days"), src.get("days")))
    check("a. the site copy holds only v / about / days (nothing private)", set(site) <= {"v", "about", "days"}, sorted(site))
    home, act, tw, bl, live = (read(os.path.join(REN, f)) for f in ("home-a.js", "actcore.js", "twowords.js", "botlight.js", "ren-live.js"))   # Home = the Mountain (12-25)
    check("a. Home: no red dot on a planned day (dotLevel 'none')", "return M.pc.planned ? 'none' :" in home)
    check("a. activity: no 'problem' item for a planned day", "m.pc.state === 'down' && !m.pc.planned" in act)
    check("a. trading words: a planned-day line", "pc.state === 'down' && pc.planned" in tw)
    check("a. ren-live loads pc_off.json with the rest; the bot light fetches ../pc_off.json?t= (network only)",
          "getJSON('pc_off.json')" in live and "'../pc_off.json?t='" in bl)


HARNESS = r"""
const [,, live, words, light, now, day] = process.argv;
const R = await import(live), TW = await import(words);
const { createRequire } = await import('node:module');
const B = createRequire(import.meta.url)(light);
const NOW = +now;
const home = { live: { pc: { t: NOW - 15 * 3600 } } }, lite = { t: NOW - 15 * 3600, reporter: { t: NOW - 15 * 3600 }, pc: { running: true } };
const pick = (m) => ({ state: m.pc.state, label: m.pc.label, sub: m.pc.sub, planned: m.pc.planned, ops: m.ops.level, bot: m.ops.bot && m.ops.bot.text,
  word: TW.wordOf('lit', m, NOW).line });
const out = {};
out.plain = pick(R.model({ home, lite }, NOW));
out.planned = pick(R.model({ home, lite, off: { days: [day] } }, NOW));
out.otherDay = pick(R.model({ home, lite, off: { days: ['2026-12-25'] } }, NOW));
out.noFeed = pick(R.model({ home, off: { days: [day] } }, NOW));
const cloud = { live: { pc_verdict: { code: 'SILENT', label: 'PC SILENT', t: NOW - 180 } } }, board = { accounts: [{ key: 'atlas', src: 'PC last report', src_t: NOW - 15 * 3600 }] };
const mc = R.model({ home: cloud, board, off: { days: [day] } }, NOW), mc2 = R.model({ home: cloud }, NOW);
const fb = (bd) => { const m = R.model({ home: cloud, board: bd }, NOW); return { lit: m.lit && { toGo: m.lit.toGo, room: m.lit.room, src: m.lit.src, asOf: m.lit.asOf },
  atlas: m.atlas && { profit: m.atlas.profit, toGo: m.atlas.toGo, room: m.atlas.room, asOf: m.atlas.asOf }, money: TW.moneyOf('lit', m).map((x) => x.v + ' ' + x.k).join(' · '),
  amoney: TW.moneyOf('atlas', m).map((x) => x.v + ' ' + x.k).join(' · ') }; };
const acc = (t, src) => [{ key: 'zlarior', balance: 51456.04, room: 1376.94, to_pass: 1543.96, stage: 'eval', src, src_t: t }, { key: 'atlas', balance: 25532.06, room: 649.1, to_pass: null, stage: 'funded', src, src_t: t }];
out.fb = { last: fb({ accounts: acc(NOW - 15 * 3600, 'PC last report') }), old: fb({ accounts: acc(NOW - 11 * 86400, 'PC last report') }), typed: fb({ accounts: acc(NOW - 3600, 'accounts.json') }), live: fb({ accounts: acc(NOW - 15 * 3600, 'PC live') }) };
const mc3 = R.model({ home: { live: { pc: { t: NOW - 3 * 86400 }, pc_verdict: cloud.live.pc_verdict } }, board: { accounts: acc(NOW - 15 * 3600, 'PC live') } }, NOW);
out.agedLive = { sub: mc3.pc.sub, heard: Math.round((NOW - mc3.pc.heardT) / 3600) };
out.cloudSilent = { sub: mc.pc.sub, heard: Math.round((NOW - mc.pc.heardT) / 3600), age: TW.ageOf(mc, NOW), plainSub: mc2.pc.sub, plainAge: TW.ageOf(mc2, NOW), plainLabel: mc2.pc.label };
out.down = pick(R.model({ home: { live: { pc: { t: NOW - 60 }, pc_verdict: { code: 'DOWN', label: 'Bot down', t: NOW - 60 } } }, off: { days: [day] } }, NOW));
const core = { reporter: {}, pc: { running: false }, ar: { lit: [1, 1] } };
const lp = (c, heard, off) => { const m = B.model(c, heard, NOW, off); return { lvl: m.lvl, text: m.text, planned: !!m.planned }; };
out.light = { none: lp(null, 0, [day]), noneOther: lp(null, 0, ['2026-12-25']), plain: lp(core, NOW - 15 * 3600), planned: lp(core, NOW - 15 * 3600, [day]), fresh: lp({ reporter: {}, pc: {}, ar: { lit: [1, 1] } }, NOW - 120, [day]),
  ntShut: lp({ reporter: { nt: false, market_open: false }, pc: {}, ar: { lit: [1, 1] } }, NOW - 60, [day]),
  ntOpen: lp({ reporter: { nt: false, market_open: true }, pc: {}, ar: { lit: [1, 1] } }, NOW - 60, [day]),
  ntShutOther: lp({ reporter: { nt: false, market_open: false }, pc: {}, ar: { lit: [1, 1] } }, NOW - 60, ['2026-12-25']),
  sheet: B.detail({ core, heardT: NOW - 15 * 3600, off: [day] }, NOW).rows.slice(0, 2) };
console.log(JSON.stringify(out));
"""


def node_part() -> None:
    exe = shutil.which("node")
    if not exe:
        check("b. node is installed", False)
        return
    tmp = tempfile.mkdtemp(prefix="pcoff-")
    try:
        h = os.path.join(tmp, "h.mjs")
        with open(h, "w", encoding="utf-8") as fh:
            fh.write(HARNESS)
        r = subprocess.run([exe, h, "file://" + os.path.join(REN, "ren-live.js"), "file://" + os.path.join(REN, "twowords.js"),
                            os.path.join(REN, "botlight.js"), str(NOW), DAY], capture_output=True, text=True, timeout=60)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode:
        check("b. node harness runs", False, r.stderr[-800:])
        return
    o = json.loads(r.stdout.strip().splitlines()[-1])
    p, pl, od, dn, li = o["plain"], o["planned"], o["otherDay"], o["down"], o["light"]
    check("b. any other day is unchanged: 'PC silent', ops bad (the red alarm)",
          p["state"] == "down" and p["label"] == "PC silent" and not p["planned"] and p["ops"] == "bad", p)
    check("b. a planned day: 'PC off (your choice)', 'Off today on purpose · last heard 15 h ago', ops idle, bot text 'PC off (your choice)'",
          pl["state"] == "down" and pl["planned"] is True and pl["label"] == "PC off (your choice)" and pl["sub"].startswith("Off today on purpose · last heard")
          and pl["ops"] == "idle" and pl["bot"] == "PC off (your choice)", pl)
    check("b. the trading words on a planned day: 'The PC is off today on purpose (your choice), so this bot is not trading.'",
          pl["word"] == "The PC is off today on purpose (your choice), so this bot is not trading.", pl["word"])
    check("b. no PC post in the feed at all (ntfy dropped it): a planned day still reads 'PC off (your choice)'",
          o["noFeed"]["label"] == "PC off (your choice)" and o["noFeed"]["planned"] is True, o["noFeed"])
    cs = o["cloudSilent"]
    check("b. the cloud's SILENT check time is never 'last heard': the board copy's PC report time is (15 h, 'PC report 15 h ago'), not '3 min ago'",
          cs["heard"] == 15 and cs["sub"] == "Off today on purpose · last heard 15 h ago" and cs["age"] == "PC report 15 h ago", cs)
    check("b. with no PC time anywhere: 'PC silent' / 'PC SILENT' with no made-up 'last heard', and 'No PC report yet'",
          cs["plainLabel"] == "PC silent" and "last heard" not in cs["plainSub"] and cs["plainAge"] == "No PC report yet", cs)
    check("b. bot light with nothing heard on this phone: planned day = grey 'PC off today (your choice)', other days = 'Checking the bot…'",
          li["none"]["lvl"] == "idle" and li["none"]["text"] == "PC off today (your choice)" and li["noneOther"]["lvl"] == "wait", (li["none"], li["noneOther"]))
    fb = o["fb"]
    check("b. PC off, no live numbers: Trading reads the PC's last report (board copy): Zlarior '$1,544 to pass · $1,377 room', ATLAS '$532 profit · $818 to payout · $649 room', as of the report day",
          fb["last"]["money"] == "$1,544 to pass · $1,377 room" and fb["last"]["amoney"] == "$532 profit · $818 to payout · $649 room"
          and fb["last"]["lit"]["src"] == "PC last report" and fb["last"]["lit"]["asOf"] == "Dec 18" and fb["last"]["atlas"]["asOf"] == "Dec 18", fb["last"])
    check("b. the fallback never uses a copy over 10 days old or one not from the PC's report (typed accounts.json lines)",
          fb["old"]["lit"] is None and fb["old"]["atlas"] is None and fb["typed"]["lit"] is None and fb["typed"]["atlas"] is None, (fb["old"], fb["typed"]))
    check("b. 12-28: a copy published while the PC was live ('PC live') is the last report once it is hours old: same numbers, and 'last heard' is its time (Home said '3 d ago')",
          fb["live"] == fb["last"] and o["agedLive"]["heard"] == 15 and o["agedLive"]["sub"] == "PC silent · last heard 15 h ago", (fb["live"], o["agedLive"]))
    check("b. live numbers always win: the fallback only fills a missing Zlarior / ATLAS row",
          "out.accounts.some((a) => a.id === id)" in read(os.path.join(REN, "ren-live.js")))
    check("b. a day not in the list keeps the alarm", od["label"] == "PC silent" and not od["planned"], od)
    check("b. the PC's own DOWN report wins on a planned day (the PC is on)", dn["state"] == "down" and not dn["planned"] and dn["label"] != "PC off (your choice)", dn)
    check("b. bot light, any other day: red 'Bot OFF' / 'Not heard' (unchanged)", li["plain"]["lvl"] == "bad" and not li["plain"]["planned"], li["plain"])
    check("b. bot light, planned day: grey 'PC off today (your choice) · last heard 15 h ago' (lvl idle, beats the last post's 'bot stopped')",
          li["planned"]["lvl"] == "idle" and li["planned"]["planned"] and li["planned"]["text"].startswith("PC off today (your choice) · last heard"), li["planned"])
    check("b. 12-19: planned day, PC on, NinjaTrader closed, market shut: grey 'Bot off today (your choice) · NinjaTrader closed'",
          li["ntShut"]["lvl"] == "idle" and li["ntShut"]["planned"] and li["ntShut"]["text"] == "Bot off today (your choice) · NinjaTrader closed", li["ntShut"])
    check("b. 12-19: the same with the market open, or on any other day: the red 'Bot OFF'",
          li["ntOpen"]["lvl"] == "bad" and li["ntShutOther"]["lvl"] == "bad", (li["ntOpen"], li["ntShutOther"]))
    check("b. bot light, planned day but the PC reporting (2 min ago): the normal light, not 'PC off'",
          li["fresh"]["lvl"] != "idle" and not li["fresh"]["planned"], li["fresh"])
    check("b. bot light sheet: 'Today: PC off on purpose (your choice): no alarm' first, 'Last heard' not red",
          li["sheet"][0]["k"] == "Today" and "no alarm" in li["sheet"][0]["v"] and li["sheet"][1]["k"] == "Last heard" and li["sheet"][1]["lvl"] == "", li["sheet"])


if __name__ == "__main__":
    static()
    node_part()
    AK.finish()
