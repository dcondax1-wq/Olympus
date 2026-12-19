"""HOLD-OR-CLOSE cockpit + MISSED $ + PAYOUT RINGS (night-holdclose 2026-12-07). Offline.
Owner 2026-12-04: 4 hand closes banked +$111 while the bot's own exits were worth ~+$1,790.
  a. static: the table (research/holdclose/build_table.py) is sane (LIT target hits ~12% of trades / ~87% of the win $, 2026 rows, no ids);
     hccards.js textContent only + GET only; NQ home carries the 3 mounts + the after-load scripts; colours; main.js gates Flatten /
     Stop now; the PC Control page's Flatten goes through hold() first
  b. python: engine/uptime.month_down, tools/pc_report.hold_block (+ "hd" in EXT_LAST after "pr", its hours never news), engine/holdclose
     panel numbers (a +1R long, a BE short on ATLAS, BLITZ hidden) and the same numbers from hcmodel.js (node)
  c. node: hcmodel rings / missed / handLine, junk never throws, no ids
  d. Playwright 390x844 (+1440): the NQ home shows the 3 cards; HOLD answers; "I still want to close" -> a 1.5 s hold -> the close steps;
     taps >= 44 px, no sideways scroll, nothing off the site. Screenshots with HOLDCLOSE_SHOTS=<dir>.
    python -X utf8 -m tests.test_holdclose_cards [--static]
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

check = AK.check
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")
TABLE = json.load(open(os.path.join(NQ, "holdclose_table.json"), encoding="utf-8"))

AT = {"t": 0, "a": [
    {"id": "mffu50k_eval", "l4": "1234", "tr": [[1765100000, 1765103000, 1, 1, 24900.0, 24880.0, 25000.0, "TARGET", 200.0, 5.0],
                                                [1765190000, None, 1, 2, 25000.0, 24980.0, 25100.0, None, None, None]]},
    {"id": "atlas", "l4": "5678", "tr": [[1765190500, None, -1, 1, 25050.0, 25050.0, 24950.0, None, None, None]]},
    {"id": "acct_c", "l4": "9999", "tr": [[1765190600, None, 1, 3, 25000.0, 24990.0, 25050.0, None, None, None]]}]}
HD = {"hc": [1680, 0, 4], "dn": {"m": "2026-12", "win_h": 70.5, "off_h": 3.2, "bot_h": 1.0, "feed_h": 0.5, "ref": 2}}


def lite_fixture():
    from tests.test_prop_cards import fixture
    core, exts = fixture()
    exts[0]["x"]["at"] = AT
    exts[0]["x"]["hd"] = HD
    core["price"] = 25020.0
    lite = dict(core)
    lite.update(exts[0]["x"])
    return core, exts, lite


def part_a():
    b = TABLE["bots"]
    check("a. table: LIT target hits ~12% of trades and ~87% of the winning $; 2026 rows from 2026 trades; ATLAS too; rate $/h > 0",
          0.10 < b["lit"]["tgt_share"] < 0.14 and 0.8 < b["lit"]["tgt_win_usd_share"] < 0.95 and TABLE["use"] == "y2026"
          and len(b["lit"]["y2026"]) >= 10 and len(b["atlas"]["y2026"]) >= 10 and b["lit"]["rate"]["y2026"]["usd_hour"] > 0, {k: b["lit"][k] for k in ("tgt_share", "tgt_win_usd_share")})
    up = [r for r in b["lit"]["y2026"] if r["x"] > 0]
    check("a. table: P(target) grows with the open R (2026, LIT) and every row has n", all(r["n"] > 0 for r in up) and up[-1]["p_tgt"] > up[0]["p_tgt"], up)
    txt = json.dumps(TABLE)
    check("a. table: no ids / account names", not re.search(r"MFFU|mffu50k|acct_|blitz", txt, re.I))
    js = AK.read(os.path.join(NQ, "hccards.js")) + AK.read(os.path.join(NQ, "hcmodel.js"))
    bad = r"\.innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\s*\(|new Function|https?://(?!www\.w3\.org/2000/svg)|method:|XMLHttpRequest|WebSocket|sendBeacon|document\.cookie|localStorage|sessionStorage"
    check("a. hccards.js / hcmodel.js: textContent only, GET only, no storage, no outside address", not re.search(bad, js) and "textContent" in js, re.findall(bad, js)[:4])
    home = AK.read(os.path.join(NQ, "index.html"))
    check("a. NQ home: #hcCard / #payRing / #missCard hidden mounts + hcmodel.js then hccards.js after load + hccards.css",
          all(f'id="{i}"' in home for i in ("hcCard", "payRing", "missCard")) and home.index("hcmodel.js?v=") < home.index("hccards.js?v=") and "hccards.css?v=" in home)
    css = AK.read(os.path.join(NQ, "hccards.css"))
    check("a. hccards.css: NQ Summit (#0f1012, gold #4baff1, mint #77db89; no violet)", all(c in css for c in ("#0f1012", "#4baff1", "#77db89", "#050307")) and not any(v in css.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e")))
    mj = AK.read(os.path.join(WEB, "main.js"))
    check("a. main.js Remote: Flatten + Stop now gated (RC_GATED), the JSON hidden until 'Close anyway', table + hcmodel loaded",
          "const RC_GATED = ['flatten', 'stopnow']" in mj and "Close anyway first" in mj and "nq/holdclose_table.json" in mj and "RCTL.sure = false" in mj)
    from engine import account_box
    check("a. PC Control page: Flatten goes through hold() (GET holdclose) and a second confirm; other ops unchanged",
          "if(b.dataset.op==='flatten'){hold(b);return}" in account_box.PAGE and "fetch('holdclose'" in account_box.PAGE and "Second check: Flatten now" in account_box.PAGE)
    src = AK.read(os.path.join(ROOT, "engine", "account_box.py"))
    check("a. account_box: GET /add-account/holdclose behind link_why, read only", 'PREFIX + "/holdclose"' in src and "holdclose.build()" in src)


def part_b():
    from engine import uptime as U, holdclose as H
    from tools import pc_report as R
    now = int(dt.datetime(2026, 12, 7, 12, 0, tzinfo=U.ET).timestamp())
    st = {"days": {"2026-11-30": {"surface": [1, 54000]}, "2026-12-01": {"surface": [50000, 54000], "feed": [49000, 50000]}}}
    d = U.month_down(st, now)
    check("b. uptime.month_down: this month only, window 70.5 h (Tue-Fri + Mon to noon), off / bot / feed hours",
          d == {"m": "2026-12", "win_h": 70.5, "off_h": 55.5, "bot_h": 1.1, "feed_h": 0.3}, d)
    check("b. uptime.month_down: no sample this month -> None; junk -> None", U.month_down({"days": {"2026-11-02": {}}}, now) is None and U.month_down("x", now) is None)
    td = tempfile.mkdtemp(prefix="hc-")
    try:
        os.makedirs(os.path.join(td, "data")); os.makedirs(os.path.join(td, "logs"))
        json.dump({"totals": {"month": {"n": 4, "cost": 1680.4, "open_cost": 0}}}, open(os.path.join(td, "data", "handclose.json"), "w"))
        json.dump(st, open(os.path.join(td, "logs", "uptime_pc.json"), "w"))
        hb = R.hold_block(td, now, {"lit": [now - 3600, "x"], "acctb": [now - 40 * 86400, "y"]})
        check("b. pc_report.hold_block: hc [1680, 0, 4] + dn + ref counts this month's order problems only", hb and hb["hc"] == [1680, 0, 4] and hb["dn"]["ref"] == 1 and hb["dn"]["win_h"] == 70.5, hb)
        check("b. pc_report.hold_block: an empty root -> None", R.hold_block(os.path.join(td, "none"), now) is None)
    finally:
        shutil.rmtree(td, ignore_errors=True)
    check("b. pc_report: 'hd' rides EXT_LAST first ('pr' moved up after k7, night-argus; bx / upd keep their places); its downtime hours are never news, a hand close is",
          R.EXT_LAST[0] == "hd" and "pr" in R.EXT_ORDER and R.EXT_LAST[-1] == "upd" and R._news_of("hd", HD) == {"hc": [1680, 0, 4]}
          and R._news_of("hd", {**HD, "dn": {**HD["dn"], "off_h": 9}}) == R._news_of("hd", HD))
    p = H.panel(AT, 25020.0, TABLE, {"n": 4, "cost": 1680, "open_cost": 0})
    o = {t["name"]: t for t in p["open"]}
    r1 = H.row_for(TABLE, "lit", 1.0)
    z = o.get("Zlarior 50K") or {}
    check("b. holdclose.panel: the +1R long (2 MNQ, 20 pt risk): now +$80, target +$400, stop -$80, the 2026 row at 1R, give = give_r x $80",
          z.get("usd_now") == 80 and z.get("usd_tgt") == 400 and z.get("usd_stop") == -80 and z.get("r_now") == 1.0
          and z["row"]["p_tgt"] == r1["p_tgt"] and z["give"] == round(r1["give_r"] * 80), z)
    a = o.get("ATLAS 25K") or {}
    check("b. holdclose.panel: ATLAS short with the stop at BE: stop $0, R from the target / rr_med, ATLAS's own table",
          a.get("be") and a.get("usd_stop") == 0 and a.get("usd_now") == 60 and a.get("bot") == "atlas" and a.get("r_now") and a["r_now"] > 1.5, a)
    check("b. holdclose.panel: BLITZ (acct_c) never shown, closed trades left out, the month line says -$1,680",
          len(p["open"]) == 2 and "BLITZ" not in json.dumps(p) and "-$1,680" in p["line"] and any("HOLD" in l for l in p["lines"]), p["lines"])
    check("b. holdclose.panel: no open trade -> one plain line; junk -> no throw", H.panel({}, None, TABLE)["lines"][0].startswith("No open bot trade")
          and H.panel({"a": "x"}, "y", None)["open"] == [])
    b = H.build(root=ROOT, live={"price": 25020.0, "accounts": []})
    check("b. holdclose.build: from a live.json shape, never raises", b.get("ok") is True and isinstance(b.get("lines"), list), b)
    return p


HARNESS = r"""
const fs = require('fs');
const M = require(process.argv[2]), IN = JSON.parse(fs.readFileSync(process.argv[3], 'utf8')), out = {};
out.open = M.openTrades(IN.lite, IN.table);
out.rings = M.rings(IN.lite);
out.missed = M.missed(IN.lite, IN.table);
out.hand = M.handLine(M.handMonth(IN.lite, null));
out.handSite = M.handLine(M.handMonth({}, { totals: { month: { cost: -40, open_cost: 0, n: 1 } } }));
out.junk = [M.openTrades(null, null), M.rings({ pr: 'x' }), M.missed({}, IN.table), M.rowFor(null, 'lit', 1), M.openTrades({ at: { a: [{ id: 'x', tr: 'y' }] } }, IN.table)];
out.ring = M.rings({ pr: { a: [{ nm: 'ATLAS 25K funded', s: 'funded', ln: 'ATLAS 25K funded: payout #1 ($250, MFFU minimum) at $1,350 profit: $483 to go | floor $900 away' }] } });
process.stdout.write(JSON.stringify(out));
"""


def part_c(panel):
    exe = shutil.which("node")
    if not exe:
        print("  (node not installed: part c skipped)")
        return
    _, _, lite = lite_fixture()
    tmp = tempfile.mkdtemp(prefix="hcn-")
    try:
        hp, ip = os.path.join(tmp, "h.cjs"), os.path.join(tmp, "in.json")
        open(hp, "w", encoding="utf-8").write(HARNESS)
        json.dump({"lite": lite, "table": TABLE}, open(ip, "w", encoding="utf-8"))
        r = subprocess.run([exe, hp, os.path.join(NQ, "hcmodel.js"), ip], capture_output=True, text=True, timeout=60)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode:
        check("c. node harness runs", False, r.stderr[-1500:])
        return
    o = json.loads(r.stdout)
    js = {t["name"]: [t["usdNow"], t["usdTgt"], t["usdStop"], t["rNow"], t["give"]] for t in o["open"]}
    py = {t["name"]: [t["usd_now"], t["usd_tgt"], t["usd_stop"], t["r_now"], t["give"]] for t in panel["open"]}
    check("c. hcmodel.js openTrades = engine/holdclose.panel (same $ now / target / stop / R / give-up), BLITZ hidden", js == py and len(js) == 2, (js, py))
    check("c. rings: the funded ATLAS line -> '$483 to the first $250 payout', 64% done", o["ring"] and o["ring"][0]["text"] == "ATLAS 25K funded: $483 to the first $250 payout"
          and abs(o["ring"][0]["done"] - (1350 - 483) / 1350) < 1e-6, o["ring"])
    check("c. rings from the real payout_ready rows: funded first, then evals to pass, no ids", o["rings"] and not re.search(r"mffu50k|acct_|MFFU[A-Z]*\d", json.dumps(o["rings"])), o["rings"])
    m = o["missed"] or {}
    check("c. missed: 4.7 h down (3.2 off + 1.0 bot + 0.5 feed) x the per-account $/h of the reporting accounts", m.get("hours") == 4.7 and m.get("usd") == round(4.7 * m.get("per_h", 0)) and m.get("per_h", 0) > 0 and m.get("ref") == 2, m)
    check("c. hand line: '-$1,680 over 4 closes' from the post; the site file when the post has none", "-$1,680 over 4 closes" in o["hand"] and "beat the bot" in o["handSite"], (o["hand"], o["handSite"]))
    check("c. junk never throws", o["junk"] == [[], [], None, None, []], o["junk"])


def part_d():
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("  (playwright not installed: browser part skipped)")
        return
    from tests.test_accounts_screen import NOW, ndjson
    core, exts, _ = lite_fixture()
    at = dt.datetime.fromtimestamp(NOW, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    shots = os.environ.get("HOLDCLOSE_SHOTS")
    srv, origin = AK.serve({"/home.json": None})
    try:
        with AK.browser() as br:
            for w, h in ((390, 844), (1440, 900)):
                ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h, mock={"json?poll=1": ndjson(core, exts)})
                p.goto(f"{origin}/nq/?welcome=0&intro=0&at={at}")
                p.wait_for_function("!document.getElementById('hcCard').hidden && document.querySelectorAll('#hcCard .hc-tr').length"
                                    " && !document.getElementById('payRing').hidden && !document.getElementById('missCard').hidden", timeout=90000)
                p.wait_for_timeout(600)
                o = p.evaluate("""() => { const c = document.getElementById('hcCard');
                    return { n: c.querySelectorAll('.hc-tr').length, txt: c.textContent, rings: document.querySelectorAll('#payRing .pr-ring').length,
                             miss: document.getElementById('missCard').textContent, w: c.getBoundingClientRect().width }; }""")
                check(f"c. {w} px NQ home: Hold or close? shows the 2 open trades ($ now / target / stop / odds), the month line; BLITZ hidden",
                      o["n"] == 2 and "Zlarior 50K" in o["txt"] and "ATLAS 25K" in o["txt"] and "+$400" in o["txt"] and "-$1,680" in o["txt"]
                      and "BLITZ" not in o["txt"] and o["w"] <= w, o)
                check(f"d. {w} px NQ home: payout rings drawn, Missed $ card with the method", o["rings"] >= 1 and "Method:" in o["miss"] and "4.7 h" in o["miss"], o)
                if shots and w == 390:
                    os.makedirs(shots, exist_ok=True)
                    for i in ("hcCard", "payRing", "missCard"):
                        p.locator("#" + i).screenshot(path=os.path.join(shots, f"{i}_390.png"))
                tr = p.locator("#hcCard .hc-tr").first
                tr.locator(".hc-keep").click()
                ok1 = "Good. The bot keeps" in tr.text_content()
                tr.locator(".hc-want").click()
                hb = tr.locator(".hc-hold")
                bb = hb.bounding_box()
                p.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
                p.mouse.down(); p.wait_for_timeout(300); p.mouse.up()
                short = "This page cannot close it" in tr.text_content()
                hb.dispatch_event("pointerdown"); p.wait_for_timeout(1800)
                done = "This page cannot close it" in tr.text_content() and "Remote control" in tr.text_content()
                check(f"d. {w} px: HOLD answers; 'I still want to close' -> a short press does nothing, a 1.5 s hold shows the close steps",
                      ok1 and not short and done, (ok1, short, done))
                if shots and w == 390:
                    p.locator("#hcCard").screenshot(path=os.path.join(shots, "hcCard_close_steps_390.png"))
                bad = [t for t in AK.taps(p) if re.search(r"hc-|pr-", t)]
                check(f"d. {w} px: the cards' taps >= 44 px, no sideways scroll, nothing off the site, no error from the cards",
                      not bad and AK.no_sideways(p) and not off and not [e for e in errs if "hccards" in e or "hcmodel" in e or "HC_MODEL" in e], (bad, off[:3], errs[:3]))
                ctx.close()
    finally:
        srv.shutdown()


def main():
    part_a()
    panel = part_b()
    part_c(panel)
    if "--static" not in sys.argv:
        part_d()
    AK.finish()


if __name__ == "__main__":
    main()
