"""P&L CALENDAR PAGE (h6-pnlcal 2026-12-02): nq/pnl.html, nq/pnlcore.js, nq/pnl.js, the NQ page's More door.

    python -X utf8 -m tests.test_pnl_page

  a. static: textContent only, GET only (no method:, no storage, no outside address), OLYMPUS NIGHT colors, no account id; the NQ page
     has ONE door to pnl.html in its More card
  b. core (node): week_review.json days + the feed's newest fills ("at") for days the file has not closed + NinjaTrader's realized $
     today ("nt", fresh only) wins over the bot's record for that account-day; paper/BLITZ never read; week totals; month stats
  c. browser 390 x 844 and 1440 x 900: grid drawn, NT-marked today, tap a day = per-account $ + trades, week rows, account tabs;
     taps >= 44 px, no sideways scroll, no console error, nothing off the site; empty feed + missing history = an honest empty line
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

check = AK.check
NQ = os.path.join(ROOT, "tools", "web_public", "nq")
ET = ZoneInfo("America/New_York")


def et(y, m, d, hh=0, mm=0) -> int:
    return int(dt.datetime(y, m, d, hh, mm, tzinfo=ET).timestamp())


NOW = et(2026, 12, 2, 9, 0)


def wr_doc() -> dict:
    def tr(day, usd, side="LONG", mode="live"):
        return {"day": day, "usd": usd, "side": side, "qty": 1, "in_hm": "10:10", "exit": "TARGET" if usd > 0 else "STOP", "r": 1.0 if usd > 0 else -1.0,
                "mode": mode, "bot": "LIT", "in_t": et(2026, int(day[5:7]), int(day[8:]), 10, 10)}
    return {"v": 1, "today": "2026-11-27", "weeks": [
        {"key": "2026-11-23", "accounts": [{"id": "z50k", "name": "Zlarior 50K", "trades": [tr("2026-11-27", 304.1)]},
                                           {"id": "atlas25", "name": "ATLAS 25K", "trades": []}]},
        {"key": "2026-11-16", "accounts": [{"id": "z50k", "name": "Zlarior 50K", "trades": [tr("2026-11-17", -129.4, "SHORT")]},
                                           {"id": "atlas25", "name": "ATLAS 25K", "trades": [tr("2026-11-18", 250.0), tr("2026-11-19", 151.38), tr("2026-11-19", 0, mode="paper")]}]}]}


def lite() -> dict:
    t0, t1 = et(2026, 12, 2, 2, 30), et(2026, 12, 2, 5, 10)
    y0, y1 = et(2026, 12, 1, 10, 0), et(2026, 12, 1, 11, 0)
    return {"t": NOW - 120,
            "mf": {"t": NOW, "a": [{"id": "mffu50k_eval", "nm": "Zlarior 50K"}, {"id": "atlas", "nm": "ATLAS 25K funded"}, {"id": "rapid", "nm": "Rapid EOD 25K"}]},
            "at": {"t": NOW, "a": [
                {"id": "mffu50k_eval", "tr": [[t0, t1, 1, 2, 1, 1, 1, "TARGET", 1000.0, 8.0], [y0, y1, -1, 2, 1, 1, 1, "STOP", -200.0, -1.0]]},
                {"id": "atlas", "tr": [[t0, t1, 1, 1, 1, 1, 1, "BE", 0.0, 0.0]]},
                {"id": "rapid", "tr": [[t0, t1, 1, 1, 1, 1, 1, "TARGET", 340.0, 8.0], [t0, t0 + 120, 1, 1, 1, None, None, "FLAT", 0, None]]},
                {"id": "blitz_paper", "tr": [[t0, t1, 1, 1, 1, 1, 1, "TARGET", 999.0, 8.0]]}]},
            "nt": {"t": NOW - 60, "a": [["0001", "mffu50k_eval", "F", 0, 51016, 1016, 0], ["0002", "atlas", "F", 0, 883, 0, 0], ["0003", None, "F", 0, 1, 50, 0]]}}


HARNESS = r"""
import * as C from "%s";
const out = {};
const B = C.build(JSON.parse(process.argv[2]), JSON.parse(process.argv[3]), +process.argv[4]);
out.accts = B.accts.map((a) => a.id + '|' + a.name); out.ntDay = B.ntDay;
const D = C.days(B, 'all');
out.days = Object.fromEntries([...D.entries()].sort().map(([d, v]) => [d, [v.usd, v.n, v.src, v.by.map((b) => b.id + ':' + b.usd + ':' + b.src + ':' + b.trades.length)]]));
out.weeks = C.weeks('2026-11', D).map((w) => [w.from, w.usd, w.n]);
out.month = C.month('2026-11', D);
out.dec = C.month('2026-12', D);
const stale = C.build(JSON.parse(process.argv[2]), JSON.parse(process.argv[3]), +process.argv[4] + 7200);
out.stale = stale.ntDay; out.staleDay = C.days(stale, 'mffu50k_eval').get('2026-12-02');
out.empty = C.build(null, null, 0).accts.length;
console.log(JSON.stringify(out));
"""


def node(wr, li, now):
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "t.mjs")
        open(p, "w").write(HARNESS % os.path.join(NQ, "pnlcore.js").replace("\\", "/"))
        r = subprocess.run(["node", p, json.dumps(wr), json.dumps(li), str(now)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            print(r.stderr)
        return json.loads(r.stdout or "{}")


def part_a():
    h, js, cj, css = (AK.read(os.path.join(NQ, f)) for f in ("pnl.html", "pnl.js", "pnlcore.js", "pnl.css"))
    bad = r"\.innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\s*\(|new Function|https?://|method:|XMLHttpRequest|WebSocket|sendBeacon|document\.cookie|localStorage|sessionStorage"
    check("a. pnl.js / pnlcore.js: textContent only, GET only, no storage, no outside address; the core has no fetch and no DOM",
          not re.search(bad, js + cj) and "textContent" in js and "fetch(" not in cj and "document." not in cj, re.findall(bad, js + cj)[:4])
    check("a. pnl.html: phone viewport, one h1, a polite status chip, the PC feed before the page module, no outside address",
          "viewport-fit=cover" in h and h.count("<h1") == 1 and 'aria-live="polite"' in h and h.index("pc_feed.js") < h.index('src="pnl.js') and not re.search(r"https?://", h))
    check("a. NQ Summit colors (no violet), no brown / olive", all(c in css for c in ("#0f1012", "#1a1b1e", "#2a2d31", "#f1c14b", "#77db89")) and not any(v in css.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e"))
          and not re.search(r"olive|brown|marble", css, re.I))
    check("a. no font under 12 px", not [m for m in re.findall(r"font-size:\s*(\d+)px", css) if int(m) < 12])
    idx = AK.read(os.path.join(NQ, "index.html"))
    more = idx[idx.index('id="moreCard"'):idx.index("</section>", idx.index('id="moreCard"'))]
    check("a. the NQ page: ONE door to pnl.html, in the More card", idx.count('href="pnl.html"') == 1 and 'href="pnl.html"' in more)
    check("a. no account id / private name in the page files", not re.search(r"MFFU(EV|SF)\d|demetrades|@gmail", h + js + cj))


def part_b():
    o = node(wr_doc(), lite(), NOW)
    d = o.get("days", {})
    check("b. accounts: Zlarior 50K, ATLAS, Rapid (names from the feed), BLITZ paper never read",
          sorted(x.split("|")[0] for x in o.get("accts", [])) == ["atlas", "mffu50k_eval", "rapid"] and not any("blitz" in x for x in o.get("accts", [])), o.get("accts"))
    check("b. week_review days: Nov 17 -$129.40, Nov 18 +$250, Nov 19 +$151.38 (the paper row skipped), Nov 27 +$304.10",
          d.get("2026-11-17", [0])[0] == -129.4 and d.get("2026-11-18", [0])[0] == 250 and d.get("2026-11-19", [0, 0])[:2] == [151.38, 1]
          and d.get("2026-11-27", [0])[0] == 304.1, {k: v[:2] for k, v in d.items()})
    check("b. the feed's fills after the file's build day: Dec 1 = Zlarior -$200 (bot estimate)", d.get("2026-12-01", [0, 0, ""])[:3] == [-200, 1, "est"], d.get("2026-12-01"))
    today = d.get("2026-12-02", [0, 0, "", []])
    check("b. Dec 2: Zlarior = NinjaTrader's +$1,016 (not the bot's $1,000), Rapid +$340 from the bot (≈), ATLAS $0 BE trade shown; day = $1,356, 'est' (not all NT)",
          today[0] == 1356 and today[2] == "est" and "mffu50k_eval:1016:nt:1" in today[3] and "rapid:340:bot:1" in today[3] and "atlas:0:nt:1" in today[3]
          and o.get("ntDay") == "2026-12-02", today)
    check("b. Nov weeks: Nov 16-22 week = +$271.98 (3 trades), Nov 23-29 week = +$304.10",
          ["2026-11-16", 271.98, 3] in o.get("weeks", []) and ["2026-11-23", 304.1, 1] in o.get("weeks", []), o.get("weeks"))
    m = o.get("month", {})
    check("b. November: total +$576.08, 3 win days of 4, best Nov 27 $304.10, worst Nov 17, marked estimate",
          m.get("total") == 576.08 and m.get("win") == 3 and m.get("days") == 4 and m["best"]["day"] == "2026-11-27" and m["worst"]["day"] == "2026-11-17" and m.get("est"), m)
    check("b. streak runs across months: Dec 2 green after Dec 1 red = 1 green", o.get("dec", {}).get("streak") == 1 and o["dec"]["kind"] == "W", o.get("dec"))
    check("b. a NinjaTrader row older than 30 min is ignored (the bot's $1,000 comes back)", o.get("stale") is None and o.get("staleDay", {}).get("usd") == 1000, o.get("staleDay"))
    check("b. no history + no post = no accounts (no throw)", o.get("empty") == 0)


def part_c():
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("  (playwright not installed: browser part skipped)")
        return
    from tests import test_accounts_screen as TA
    at = dt.datetime.fromtimestamp(NOW, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    core, exts = TA.post(t=NOW - 120)
    li = lite()
    core["t"] = NOW - 120
    core["reporter"]["t"] = NOW - 60
    core["nt"] = li["nt"]
    exts[0]["x"]["at"] = li["at"]
    exts[0]["x"]["mf"] = li["mf"]
    exts[0]["t"] = NOW - 120
    exts[0]["rt"] = NOW - 90
    for name, w, h, wr, mock in [("390", 390, 844, wr_doc(), True), ("1440", 1440, 900, wr_doc(), True), ("empty", 390, 844, None, False)]:
        srv, origin = AK.serve({"/nq/week_review.json": json.dumps(wr) if wr else None})
        try:
            with AK.browser() as br:
                ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h, mock={"json?poll=1": TA.ndjson(core, exts) if mock else ""})
                p.add_init_script(f"Date.now = () => {NOW * 1000};")
                p.goto(f"{origin}/nq/pnl.html?at={at}")
                if name == "empty":
                    p.wait_for_function("document.getElementById('app').dataset.state === 'empty'", timeout=60000, polling=250)
                    txt = p.evaluate("document.getElementById('cal').textContent")
                    check("c. empty: no history + no post = an honest empty line, no throw", "No closed trades yet" in txt and not errs, (txt[:120], errs[:2]))
                else:
                    p.wait_for_function("document.getElementById('app').dataset.state === 'ready' && document.querySelector('.pc-day.nt')", timeout=60000, polling=250)
                    o = p.evaluate("""() => ({ mon: document.querySelector('.pc-mon').textContent, big: document.querySelector('.pl-big').textContent,
                        chip: document.getElementById('src').textContent, tabs: document.querySelectorAll('.pc-tab').length, wk: document.querySelectorAll('.pl-wk').length })""")
                    check(f"c. {name}: December drawn, month +$1,156, NinjaTrader chip, 4 tabs (all + 3 accounts), week rows",
                          o["mon"] == "December 2026" and o["big"] == "+$1,156" and "NinjaTrader" in o["chip"] and o["tabs"] == 4 and o["wk"] >= 5, o)
                    p.click(".pc-day.nt")
                    p.wait_for_selector("#dayDetail")
                    dtx = p.evaluate("document.getElementById('dayDetail').textContent")
                    check(f"c. {name}: tap Dec 2 = per-account $ (Zlarior +$1,016 NT, Rapid +$340 est.) and the trades",
                          "Zlarior 50K" in dtx and "+$1,016" in dtx and "NT" in dtx and "Rapid EOD 25K" in dtx and "+$340" in dtx and "≈ est." in dtx and "TARGET" in dtx, dtx[:300])
                    p.click(".pc-arrow[aria-label='Previous month']")
                    p.wait_for_timeout(200)
                    o2 = p.evaluate("() => [document.querySelector('.pc-mon').textContent, document.querySelector('.pl-big').textContent]")
                    check(f"c. {name}: previous month = November +$576", o2 == ["November 2026", "+$576"], o2)
                    p.click(".pc-tab:nth-child(2)")
                    p.wait_for_timeout(200)
                    check(f"c. {name}: account tab switches", p.evaluate("document.querySelector('.pc-tab.on').textContent") != "All accounts")
                    check(f"c. {name}: taps >= 44 px, no sideways scroll, nothing off the site, no console error",
                          not AK.taps(p) and AK.no_sideways(p) and not off and not errs, (AK.taps(p)[:4], off[:3], errs[:3]))
                ctx.close()
        finally:
            srv.shutdown()


def main():
    part_a()
    part_b()
    if "--static" not in sys.argv:
        part_c()
    return AK.finish()


if __name__ == "__main__":
    sys.exit(main())
