"""engine/updates_feed.py + the status post's "upd" (w8-tgquiet 2026-12-03, owner: "I want the Telegram to only tell me when we
enter and when we exit, and then results ... a little spot on the dashboard ... where I can see updates. So if something's wrong").

  a. add / read: newest first, <= 15, {t, lvl, k, txt}; the same key + level inside 30 min = one line, refreshed
  b. clean: <= 120 chars, no emoji lead, no account id (whole or masked), no long number, short keys without digits
  c. public(): an 'ok' heartbeat line on top when nothing is wrong; the reporter's problems on top when something is
  d. privacy: no BLITZ, no hidden bot, no account id, after the post's own privacy pass too
  e. tools/pc_report: full() carries "upd", split() puts it in an ext post under the size cap, a long feed is cut (15 -> 8 -> ...)
  f. the ext hash: only a new / changed line is news (the ok line's time, a minute count in a sentence: never)
  g. the alert bus writes the line (feed stale -> warn, no stop -> bad, back to normal -> ok)
    python -X utf8 -m tests.test_updates_feed        (~2 s)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import updates_feed as UF  # noqa: E402

RES: list = []
T0 = 1796330000


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{str(detail)[:600]}]" if detail and not ok else ""))


def part_a(tmp):
    p = os.path.join(tmp, "a.json")
    for i in range(20):
        UF.add("info", f"guard:thing{chr(97 + i)}", f"Note number {i}", t=T0 + i * 60, path=p)
    got = UF.read(path=p)
    check("a. newest first, at most 15", len(got) == 15 and got[0]["txt"] == "Note number 19" and got[0]["t"] > got[-1]["t"], got[:2])
    check("a. every line {t, lvl, k, txt}", all(set(x) == {"t", "lvl", "k", "txt"} for x in got))
    UF.add("warn", "cond:feed_stale", "FEED STALE: bars 6 min old", t=T0 + 2000, path=p)
    UF.add("warn", "cond:feed_stale", "FEED STALE: bars 9 min old", t=T0 + 2600, path=p)
    UF.add("ok", "cond:feed_stale", "Back to normal: bars are fresh again", t=T0 + 2700, path=p)
    got = UF.read(path=p)
    fs = [x for x in got if x["k"] == "feed_stale"]
    check("a. the same key + level inside 30 min = ONE line, refreshed (newest words); its all-clear is a line of its own",
          [x["lvl"] for x in fs] == ["ok", "warn"] and "9 min" in fs[1]["txt"], fs)
    UF.add("warn", "cond:feed_stale", "FEED STALE again", t=T0 + 2700 + 3600, path=p)
    check("a. ... and an hour later it is a new line", len([x for x in UF.read(path=p) if x["k"] == "feed_stale"]) == 3)
    d = json.load(open(p, encoding="utf-8"))
    check("a. the PC keeps at most 40 lines", len(d["items"]) <= UF.KEEP)
    check("a. a broken file never raises", UF.read(path=os.path.join(tmp, "nope", "x.json")) == [] and
          UF.add("info", "k", "x", path=os.path.join(tmp, "a.json", "bad")) is False)


def part_b(tmp):
    s = UF.clean("⚠️ Feed stale on MFFUEVBLDR1234567 and … 9876 chat 123456789 at $1,250.50 (21,034.25) " + "x" * 200)
    check("b. no emoji lead, no account id, no masked last-4, no long number, $ and prices stay, <= 120",
          s.startswith("Feed stale") and "1234567" not in s and "9876" not in s and "123456789" not in s and "$1,250.50" in s
          and "21,034.25" in s and len(s) <= 120 and s.endswith("…"), s)
    check("b. short keys: words only, <= 24", UF.short_key("cond:feed_stale:1795050000") == "feed_stale"
          and UF.short_key("fast:no_stop:lit:17950") == "no_stop_lit" and UF.short_key("") == "note"
          and all(len(UF.short_key(k)) <= 24 for k in ("a" * 60, "guard:clock:x")), UF.short_key("fast:no_stop:lit:17950"))


def part_c(tmp):
    pub = UF.public([], now=T0)
    check("c. nothing wrong: ONE 'ok' line on top", len(pub) == 1 and pub[0]["lvl"] == "ok" and pub[0]["k"] == UF.OK_KEY
          and pub[0]["t"] == T0, pub)
    items = [{"t": T0 - 60, "lvl": "info", "k": "update", "txt": "Update applied"}]
    pub = UF.public(items, now=T0, problems={"feed_stale": "FEED STALE: no fresh NinjaTrader bars", "bot_down": "The bot is not answering."})
    check("c. something wrong right now: those lines on top (bot down = bad, feed stale = warn), no 'ok' line, then the feed",
          [x["k"] for x in pub] == ["bot_down", "feed_stale", "update"] and pub[0]["lvl"] == "bad" and pub[1]["lvl"] == "warn"
          and not any(x["lvl"] == "ok" for x in pub), pub)
    many = [{"t": T0 - i, "lvl": "info", "k": f"k{chr(97 + i % 26)}", "txt": f"line {i}"} for i in range(40)]
    check("c. at most 15 lines", len(UF.public(many, now=T0)) == 15)


def part_d(tmp):
    items = [{"t": T0 - 1, "lvl": "warn", "k": "blitz_lane", "txt": "Sim lane paused"},
             {"t": T0 - 2, "lvl": "info", "k": "lane", "txt": "BLITZ practice lane: 2 trades today"},
             {"t": T0 - 3, "lvl": "bad", "k": "no_stop", "txt": "No stop on MFFUEVBLDR5551234 (Zlarior 50K)"},
             {"t": T0 - 4, "lvl": "info", "k": "x", "txt": "Routing to ...4321 now"}]
    pub = UF.public(items, now=T0)
    raw = json.dumps(pub, ensure_ascii=False)
    check("d. no BLITZ (key or words), no account id or last-4 in the public lines", "blitz" not in raw.lower() and "5551234" not in raw
          and "1234" not in raw and "4321" not in raw and any("No stop" in x["txt"] for x in pub), raw)
    from tools import pc_report as R
    after = R.public({"v": 1, "kind": "le-live-ext", "x": {"upd": pub}})
    check("d. the post's own privacy pass keeps the lines (and they stay clean)", isinstance(after, dict)
          and len(after["x"]["upd"]) == len(pub) and "blitz" not in json.dumps(after).lower(), after)


def _snap(t, tmp, feed_path=None, **kw):
    live = {"v": 1, "kind": "le-live", "t": t, "every_s": 60, "price": 21000.0, "day_pnl": 0,
            "pc": {"running": True, "adapter": "ninjatrader", "present": True, "t": t, "model": "lit"}}
    s = {"t": t + 60, "hb": {"running": True}, "hb_t": t, "hb_age": 60, "hb_src": "pc_hb", "server": True, "nt": True,
         "market_open": True, "entry_hours": True, "mode": "LIVE", "live": live, "upd_path": feed_path or os.path.join(tmp, "none.json")}
    s.update(kw)
    return s


def part_e(tmp):
    from tools import pc_report as R
    out = R.full(_snap(T0, tmp))
    check("e. full(): 'upd' with the ok heartbeat line when the reporter sees nothing wrong",
          isinstance(out.get("upd"), list) and out["upd"][0]["lvl"] == "ok", out.get("upd"))
    out = R.full(_snap(T0, tmp, bar_age=600))
    check("e. full(): FEED STALE right now -> a warn line on top", out["upd"][0]["k"] == "feed_stale" and out["upd"][0]["lvl"] == "warn",
          out.get("upd"))
    fp = os.path.join(tmp, "e.json")
    for i in range(40):
        UF.add("warn" if i % 2 else "info", f"guard:topic{chr(97 + i % 26)}{chr(97 + i // 26)}",
               f"A long plain update line number {i} that says what happened and what to do next on the PC today ok", t=T0 + i, path=fp)
    core, exts = R.posts(_snap(T0 + 100, tmp, feed_path=fp))
    upd = [e["x"]["upd"] for e in exts if "upd" in e.get("x", {})]
    sizes = [R._size(e) for e in exts] + [R._size(core)]
    check("e. split(): 'upd' rides an ext post (never the core), every post under the size cap",
          upd and "upd" not in core and max(sizes) <= R.MAX_STATUS_BYTES, (sizes, [list(e.get("x", {})) for e in exts]))
    check("e. ... newest first, <= 15 lines, each <= 120 chars", upd and 1 <= len(upd[0]) <= 15
          and all(len(x["txt"]) <= 120 for x in upd[0]) and upd[0][0]["lvl"] == "ok", upd[0][:2] if upd else None)
    from tools import pc_feed
    m = pc_feed.merge(core, exts)
    check("e. the reader's merge (tools/pc_feed.merge) puts 'upd' back on top level", isinstance(m.get("upd"), list) and m["upd"], list(m))
    x = {"upd": list(upd[0])}
    for f in R._cuts("upd"):
        f(x["upd"])
    check("e. the trimmer cuts it to 8 / 4 / 2 / 1 lines, newest kept", len(x["upd"]) == 1 and x["upd"][0] == upd[0][0])
    # red team w8-tgquiet-rt: "upd" placed before bf / glog / bx pushed those cards (the Brain page reads them today) out of a 50-70%
    # full ext. It takes only the leftover room now: on any fill, adding a 15-line upd costs no block that rode without it
    fill = {k: n for k, n in (("rc", 160), ("ck", 590), ("fl", 150), ("brd", 630), ("life", 350), ("mf", 720), ("k7", 660), ("fq", 300),
                              ("board_trades", 560), ("at", 560), ("glance", 1000), ("kalshi_rewards", 180), ("kalshi_k1", 110),
                              ("kalshi_live", 480), ("ap", 170), ("ofp", 260))}
    long = [{"t": T0 + i, "lvl": "info", "k": "feed_stale", "txt": f"A long plain update line number {i} that says what happened and "
             "what to do next on the PC today ok"} for i in range(15)]
    lost, kept = {}, 0
    for scale in (0.3, 0.5, 0.6, 0.7, 0.8, 1.0):
        base = {"t": T0, "v": 1, "kind": "le-live", **{k: {"f": "x" * int(n * scale)} for k, n in fill.items()},
                "bf": {"f": "y" * 1200}, "glog": ["g" * 80] * 5, "bx": {"f": "z" * 600}}
        got = lambda o: {k for e in R.split(json.loads(json.dumps(o)))[1] for k in e.get("x", {})}
        g0, g1 = got(base), got({**base, "upd": long})
        if g0 - g1:
            lost[scale] = sorted(g0 - g1)
        kept += "upd" in g1
    check("e. adding 'upd' cuts no block that rode without it (bf / glog / bx keep their room)", not lost and R.EXT_LAST[-1] == "upd", lost)
    check("e. ... and it still rides most fills (cut to fewer lines)", kept >= 4, kept)


def part_f(tmp):
    from tools import pc_report as R
    a = [{"t": T0, "lvl": "ok", "k": "all_ok", "txt": "All clear"}, {"t": T0 - 9, "lvl": "warn", "k": "feed_stale", "txt": "bars 6 min old"}]
    b = [{"t": T0 + 900, "lvl": "ok", "k": "all_ok", "txt": "All clear"}, {"t": T0 - 9, "lvl": "warn", "k": "feed_stale", "txt": "bars 9 min old"}]
    c = a + [{"t": T0 + 1, "lvl": "bad", "k": "no_stop", "txt": "No stop"}]
    h = lambda u: R.ext_hash([{"x": {"upd": u}}])
    check("f. the ok line's time / a minute count: not news (the ext hash stays)", h(a) == h(b))
    check("f. a new line: news (the ext goes out now)", h(a) != h(c))


def part_g(tmp):
    from engine import alert_bus as AB
    keep = AB.STATE_PATH
    AB.STATE_PATH = os.path.join(tmp, "g", "alert_bus_sent.json")
    fp = os.path.join(tmp, "g", "updates_feed.json")
    try:
        AB.to_updates(AB.from_report({"key": "cond:feed_stale", "title": "FEED STALE: no fresh NinjaTrader bars", "body": "No new entries."}), now=T0)
        AB.to_updates(AB.from_problem({"code": "no_stop", "key": "fast:no_stop:1"}, {"title": "No stop on your trade",
                                                                                      "body": "Zlarior 50K LONG has no stop."}), now=T0 + 1)
        AB.to_updates(AB.from_report({"key": "back:feed_stale", "title": "Back to normal", "body": "NinjaTrader bars are fresh again."}), now=T0 + 2)
        AB.to_updates({"kind": "report", "key": "digest:2026-12-03", "title": "Olympus daily digest (3)", "body": "x"}, now=T0 + 3)
        got = UF.read(path=fp)
        lv = {x["k"]: x["lvl"] for x in got}
        check("g. the bus's lines: feed stale = warn, no stop = bad, back to normal = ok; the digest is no line of its own",
              lv.get("no_stop") == "bad" and [x["lvl"] for x in got if x["k"] == "feed_stale"] == ["ok", "warn"]
              and not any("digest" in x["txt"].lower() for x in got), got)
        check("g. the lines are plain words with the reason", any("Back to normal" in x["txt"] and "fresh" in x["txt"] for x in got), got)
    finally:
        AB.STATE_PATH = keep


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="updfeed_")
    try:
        for f in (part_a, part_b, part_c, part_d, part_e, part_f, part_g):
            try:
                f(tmp)
            except Exception as e:  # noqa: BLE001
                import traceback
                traceback.print_exc()
                check(f"{f.__name__} raised {e.__class__.__name__}: {e}", False)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    n, ok = len(RES), sum(RES)
    print(f"\nupdates feed: {ok}/{n} " + ("ALL PASS" if ok == n else "FAILED"))
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
