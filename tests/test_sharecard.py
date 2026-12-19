"""day-sharecard 2026-11-27 (owner: "when we have good days I want a sick image to post on insta that shows daily PNL").
tools/web_public/nq/share.html + share.js (page) + sharecard.js (pure model + canvas drawing) + share.css + sharebtn.js (the green-day button).
  a. static: read only (no innerHTML / storage / sends beyond the site's own feed), NQ Summit look, >= 12 px, button wired on home + accounts
  b. node: cardModel / textOf on account names carrying ids ("MFFU 50K Eval 1234567", "...7316", "#99887766"): no 5+ digit run, firm id or
     e-mail reaches the drawn text; hide $ -> no "$"; hide balances -> no balance; a BACKTEST day says so; sharebtn.todayUsd (today only)
  c. browser 390x844 + 1440x900: today from a green PC post (+$660, the live pipeline) -> canvas 1080x1350, story 1080x1920, a real PNG,
     3 styles draw, Download gives a .png; a past replay day (2026-11-20, ATLAS +$1,659 backtest) stamped BACKTEST; the green-day button on
     accounts.html (+$660 today) and none on a red day; taps >= 44, no sideways scroll, nothing off the site, no console error
  d. day-cardfx 2026-12-01 (owner: "make it cooler"): the PRIME style is the default (share.js + the page's first style button); node with a
     recording canvas: Post 1080x1350 + Story 1080x1920 on a green / red / $0 / no-chart / backtest day draw without error, and every string it
     draws is one of textOf's (or a fixed label): no id, no '$' with Hide $, no balance with Hide balances; the old 3 styles still draw.
     The NQ home has a static '📸 Share today's P&L' (#shareDoor -> share.html, >= 44 px, own row at 390 px) that sharebtn.js lights on a green day.
Run: python -X utf8 -m tests.test_sharecard [--shots]
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402
from tests import test_nq_live as NQL  # noqa: E402

check = AK.check
NQ = os.path.join(ROOT, "tools", "web_public", "nq")
SHOTS = os.path.join(ROOT, "research", "handoff", "2026-11-27", "day-sharecard", "shots")
ET = ZoneInfo("America/New_York")
BAD = re.compile(r"\b\d{5,}\b|\b[A-Z]{2,8}[-_]?\d{5,}|#\d{3,}|@|\.\.\.\d")   # ids, not plan names ("MFFU 50K Eval" is fine)


def green_post(t, today_usd=660.0):
    """the real 2026-11-22 post moved to t, with a closed +$660 LIT long on the 50K today"""
    p = NQL.retime(NQL.real(), t)
    e = t - 5400
    et = dt.datetime.fromtimestamp(t, ZoneInfo("America/New_York"))
    if et.hour >= 18:                     # day-sharefix: an evening clock -> the trade sits in that ET day's session (15:00 ET)
        e = int(et.replace(hour=15, minute=0, second=0, microsecond=0).timestamp())
    p["at"]["a"] += [{"id": "mffu50k_eval", "l4": "7316", "tr": [[e, e + 1800, 1, 3, 25650.0, 25630.0, 25760.0, "TARGET", today_usd, 3.3]]}]
    p["accounts"][0]["pnl"]["today"] = today_usd
    p["accounts"][0]["pnl"]["week"] = today_usd + 300
    return p


PRIME_DRV = r"""
import * as S from '__MOD__';
const rec = [];
function ctx() {
  const grad = { addColorStop() {} };
  const t = { letterSpacing: '0px', font: '10px x', fillStyle: '', strokeStyle: '' };
  return new Proxy(t, { get(o, k) {
    if (k in o) return o[k];
    if (k === 'fillText' || k === 'strokeText') return (s) => rec.push(String(s));
    if (k === 'measureText') return (s) => ({ width: String(s).length * (parseFloat(String(o.font).replace(/^\D*\d+\s+/, '')) || 10) * 0.6 });
    if (/^create(Linear|Radial)Gradient$/.test(k)) return () => grad;
    if (k === 'createPattern') return () => null;
    return () => {};
  }, set(o, k, v) { o[k] = v; return true; } });
}
const bars = Array.from({ length: 60 }, (_, i) => [1795129200 + i * 300, 26500 + i, 26510 + i, 26490 + i, 26502 + i]);
const base = { day: '2026-12-01', source: 'live', bars, week: 900, streak: { kind: 'W', n: 2 },
  accounts: [{ name: 'MFFU 50K Eval 1234567', usd: 662, balance: 50662 }, { name: 'Zlarior 25K #2 ...7316', usd: 335, balance: 99887766 }, { name: 'ATLAS a@b.com', usd: 333 }],
  trades: [{ name: 'x', side: 'SHORT', usd: 662, r: 3.3, t: bars[10][0], xt: bars[20][0], entry: 26512, exit: 26520 }] };
const days = { green: { ...base, total: 1330 }, red: { ...base, total: -412, accounts: [{ name: 'Zlarior 50K 1234567', usd: -300, balance: 49700 }, { name: 'ATLAS', usd: -112 }],
    trades: [{ name: 'x', side: 'LONG', usd: -300, r: -1, t: bars[5][0], xt: bars[9][0], entry: 26505, exit: 26498 }], streak: { kind: 'L', n: 1 } },
  flat: { day: '2026-12-01', total: 0, accounts: [], trades: [], bars: bars.slice(0, 20) }, nobars: { ...base, total: 1330, bars: [] },
  backtest: { ...base, total: 1330, source: 'backtest' }, nt: { ...base, total: 1330, nt: true, trades: [], week: null, streak: null } };
const out = { runs: [], old: [] };
for (const [k, src] of Object.entries(days)) for (const size of ['post', 'story']) for (const o of [{}, { hideUsd: true }, { hideBalances: true }]) {
  rec.length = 0; const M = S.cardModel(src), cv = { getContext: () => ctx() };
  let err = null, r = null; try { r = S.draw(cv, M, { size, ...o }); } catch (e) { err = String(e && e.stack || e); }
  const allowed = new Set([...S.textOf(M, o), ...S.PRIME_LABELS]);
  out.runs.push({ k, size, o, err, w: cv.width, h: cv.height, ret: r, drawn: [...rec], stray: rec.filter((x) => !allowed.has(x)), big: M.green ? 'g' : M.flat ? 'f' : 'r' });
}
for (const style of ['neon', 'clean', 'vault']) for (const size of ['post', 'story']) {
  const cv = { getContext: () => ctx() }; let err = null; try { S.draw(cv, S.cardModel(days.red), { size, style }); } catch (e) { err = String(e); } out.old.push({ style, size, err, w: cv.width, h: cv.height });
}
console.log(JSON.stringify(out));
"""


def prime_node():
    """d. the PRIME style on a recording canvas: sizes, red / flat / no-chart days, and nothing drawn beyond textOf + fixed labels"""
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "p.mjs"); open(p, "w").write(PRIME_DRV.replace("__MOD__", "file://" + os.path.join(NQ, "sharecard.js")))
        r = subprocess.run(["node", p], capture_output=True, text=True, timeout=60)
    try:
        o = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        check("d. prime node ran", False, r.stderr[-600:]); return
    runs = o["runs"]
    check("d. PRIME draws every day (green / red / $0 / no chart / backtest / NinjaTrader) at Post 1080x1350 + Story 1080x1920, no error",
          all(x["err"] is None for x in runs) and all((x["w"], x["h"]) == ((1080, 1350) if x["size"] == "post" else (1080, 1920)) for x in runs) and len(runs) == 36,
          [x for x in runs if x["err"]][:2])
    check("d. PRIME draws only textOf's strings + its fixed labels (the privacy surface holds)", not any(x["stray"] for x in runs), [(x["k"], x["size"], x["stray"]) for x in runs if x["stray"]][:3])
    alld = " | ".join(s for x in runs for s in x["drawn"])
    check("d. PRIME: no account number / firm id / e-mail drawn", not BAD.search(alld) and "99887766" not in alld and "1234567" not in alld, BAD.search(alld))
    check("d. PRIME Hide $: no '$' drawn; Hide balances: no balance drawn", all("$" not in s for x in runs if x["o"].get("hideUsd") for s in x["drawn"])
          and all(not s.startswith("balance") for x in runs for s in x["drawn"]))   # owner 12-01: PRIME draws no account rows (no balances at all)
    by = {(x["k"], x["size"]): x for x in runs if not x["o"]}
    check("d. PRIME badge + number: GREEN DAY +$1,330, RED DAY −$412, FLAT DAY $0; BACKTEST stamped; the footer kept",
          {"GREEN DAY", "+$1,330"} <= set(by[("green", "post")]["drawn"]) and {"RED DAY", "−$412"} <= set(by[("red", "story")]["drawn"])
          and {"FLAT DAY", "$0"} <= set(by[("flat", "post")]["drawn"]) and "BACKTEST · not a live result" in by[("backtest", "story")]["drawn"]
          and all("MNQ futures · prop evaluation accounts · not advice" in x["drawn"] for x in runs), (by[("red", "story")]["drawn"][:8]))
    check("d. the old Neon / Clean / Vault still draw at both sizes", all(x["err"] is None and x["w"] == 1080 for x in o["old"]) and len(o["old"]) == 6, o["old"])


def main():
    js = AK.read(os.path.join(NQ, "sharecard.js")) + AK.read(os.path.join(NQ, "share.js")) + AK.read(os.path.join(NQ, "sharebtn.js"))
    css = AK.read(os.path.join(NQ, "share.css"))
    check("a. read only: no innerHTML / storage / POST; no outside URL", not re.search(r"innerHTML|localStorage|sessionStorage|sendBeacon|method:\s*'POST'|https?://", js))
    sizes = [float(x) for x in re.findall(r"font-size:\s*([\d.]+)px", css)]
    check("a. NQ Summit look (2026-12-15: #0f1012, gold, mint; no violet) + >= 12 px + 44 px controls",
          all(c in css for c in ("#0f1012", "#4baff1", "#77db89")) and "#9d59ee" not in css and min(sizes) >= 12 and "min-height: 44px" in css, sizes)
    html = AK.read(os.path.join(NQ, "share.html")); idx = AK.read(os.path.join(NQ, "index.html")); hcss = AK.read(os.path.join(NQ, "nqhero.css"))
    check("d. PRIME is the default: share.js opts + the first pressed style button; 4 styles", "style: 'prime'" in AK.read(os.path.join(NQ, "share.js"))
          and re.search(r'<button type="button" data-v="prime" aria-pressed="true">Prime</button><button type="button" data-v="neon" aria-pressed="false">', html)
          and "export const STYLES = ['prime', 'neon', 'clean', 'vault'];" in AK.read(os.path.join(NQ, "sharecard.js")))
    check("d. NQ home: a static '📸 Share today's P&L' in the hero's tools row -> share.html (no script needed, so no layout shift)",
          re.search(r'<div class="hx-tools"[^>]*><a class="btn hx-tool hx-share" id="shareDoor" href="share.html"[^>]*>.*?Share today\'s P&amp;L</span></a>', idx)
          and "#app #hero .btn.hx-share{" in hcss and "flex:1 1 100%;min-height:48px" in hcss and "min-height:44px;min-width:44px" in hcss)
    check("d. sharebtn.js lights #shareDoor (data-day=green) instead of adding a 2nd button on the home", "getElementById('shareDoor')" in AK.read(os.path.join(NQ, "sharebtn.js")))
    check("a. the green-day button script is on the NQ home + accounts", all("sharebtn.js" in AK.read(os.path.join(NQ, f)) for f in ("index.html", "accounts.html")))
    # b. node
    drv = r"""
import * as S from '%s';
import vm from 'node:vm';
import fs from 'node:fs';
const src = { day: '2026-11-24', total: 1260, source: 'live', week: 1560,
  accounts: [{ name: 'MFFU 50K Eval 1234567', usd: 660, balance: 2104 }, { name: 'Zlarior 25K #2 ...7316', usd: 600, balance: 99887766 }, { name: 'ATLAS a@b.com', usd: -40 }],
  trades: [{ name: 'Zlarior 50K', side: 'LONG', usd: 660, r: 3.3, t: 1, xt: 2 }, { name: 'x', side: 'SHORT', usd: 600, r: 2.1, t: 3, xt: 4 }, { name: 'y', usd: -40, r: -1, t: 5 }],
  streak: { kind: 'W', n: 2 }, bars: [] };
const M = S.cardModel(src);
const out = { M, all: S.textOf(M, {}), noUsd: S.textOf(M, { hideUsd: true }), noBal: S.textOf(M, { hideBalances: true }),
  bt: S.textOf(S.cardModel({ ...src, source: 'backtest' }), {}), names: ['Zlarior 50K', 'MFFU 50K Eval 1234567', 'Rapid EOD 25K ...0071', '#99887766'].map(S.cleanName) };
const ctx = { window: {}, Intl, Date, Math };
vm.createContext(ctx); vm.runInContext(fs.readFileSync('%s', 'utf8'), ctx);
const now = Date.now() / 1000;
out.btn = [ctx.window.SHAREBTN.todayUsd({ t: now - 300, accounts: [{ name: 'Zlarior 50K', pnl: { today: 660 } }, { name: 'BLITZ paper', pnl: { today: 999 } }] }, now),
  ctx.window.SHAREBTN.todayUsd({ t: now - 3 * 86400, accounts: [{ name: 'Zlarior 50K', pnl: { today: 660 } }] }, now),
  ctx.window.SHAREBTN.todayUsd({ t: now - 300, day_pnl: -80 }, now)];
console.log(JSON.stringify(out));
""" % ("file://" + os.path.join(NQ, "sharecard.js"), os.path.join(NQ, "sharebtn.js"))
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "d.mjs"); open(p, "w").write(drv)
        r = subprocess.run(["node", p], capture_output=True, text=True, timeout=60)
    try:
        o = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        check("b. node ran", False, r.stderr[-400:]); o = None
    if o:
        allt = " | ".join(o["all"])
        check("b. no account number / firm id / e-mail reaches the card text", not BAD.search(allt) and "99887766" not in allt, allt)
        check("b. names only: 'MFFU 50K Eval 1234567' -> 'MFFU 50K Eval', '#99887766' -> 'Account'", o["names"] == ["Zlarior 50K", "MFFU 50K Eval", "Rapid EOD 25K", "Account"], o["names"])
        check("b. the card: +$1,260, 3 trades ✅✅❌, +4.4R, '2 wins in a row', week +$1,560, accounts sorted by $ (a −$40 kept)", "+$1,260" in o["all"] and "3 trades" in o["all"]
              and "✅✅❌" in o["all"] and "+4.4R" in o["all"] and "2 wins in a row" in o["all"] and "week +$1,560" in o["all"], o["all"])
        check("b. hide $: no '$' anywhere (R only)", not any("$" in x for x in o["noUsd"]) and "+4.4R" in o["noUsd"], o["noUsd"])
        check("b. hide balances: no balance line", not any(x.startswith("balance") for x in o["noBal"]) and any(x.startswith("balance") for x in o["all"]))
        check("b. a past replay day is stamped BACKTEST", "BACKTEST · not a live result" in o["bt"])
        check("b. sharebtn.todayUsd: +$660 today (BLITZ never), a 3-day-old post -> none, a red day -> -80", o["btn"] == [660, None, -80], o["btn"])
    prime_node()
    # c. browser
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("  (playwright not installed: browser part skipped)")
        return AK.finish()
    shots = "--shots" in sys.argv
    now = int(time.time())
    at = dt.datetime.fromtimestamp(now, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    post = green_post(now - 120)
    srv, origin = AK.serve({"/home.json": None})
    read = """() => { const c = document.getElementById('card'); const g = c.getContext('2d'); const d = g.getImageData(0, 0, c.width, c.height).data; let lit = 0;
        for (let i = 0; i < d.length; i += 4 * 997) if (d[i] + d[i + 1] + d[i + 2] > 60) lit++;
        return { w: c.width, h: c.height, lit, label: c.getAttribute('aria-label'), png: c.toDataURL('image/png').slice(0, 22), state: document.getElementById('app').dataset.state,
          sum: document.getElementById('sum').textContent }; }"""
    try:
        with AK.browser() as br:
            for w, h in ((390, 844), (1440, 900)):
                ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=h, mock={"json?poll=1": NQL.ndjson(post)})
                p.goto(f"{origin}/nq/share.html?at={at}")
                p.wait_for_function("window.NQ_SHARE && window.NQ_SHARE.ready() && document.getElementById('app').dataset.state !== 'loading'", timeout=60000)
                p.wait_for_timeout(500)
                o = p.evaluate(read)
                check(f"c. {w}: today from the PC post: card 1080x1350, a real PNG, drawn (not blank), +$660, names only",
                      o["w"] == 1080 and o["h"] == 1350 and o["png"].startswith("data:image/png;base64") and o["lit"] > 50 and "+$660" in (o["label"] or "")
                      and not BAD.search(o["label"] or ""), o)
                p.click("#size button[data-v='story']")
                o2 = p.evaluate(read)
                check(f"c. {w}: Story = 1080x1920", o2["w"] == 1080 and o2["h"] == 1920, (o2["w"], o2["h"]))
                for st in ("clean", "vault", "neon", "prime"):
                    p.click(f"#style button[data-v='{st}']")
                    if shots and w == 390:
                        os.makedirs(SHOTS, exist_ok=True)
                        p.evaluate("() => document.getElementById('card').toDataURL('image/png')")
                        b64 = p.evaluate("() => document.getElementById('card').toDataURL('image/png').split(',')[1]")
                        import base64
                        open(os.path.join(SHOTS, f"card-story-{st}.png"), "wb").write(base64.b64decode(b64))
                o3 = p.evaluate(read)
                check(f"c. {w}: 4 styles draw (prime, the default, last)", o3["lit"] > 50 and o3["h"] == 1920)
                p.click("#size button[data-v='post']")
                p.check("#hideUsd")
                o4 = p.evaluate(read)
                check(f"c. {w}: Hide $ -> no '$' in the card", "$" not in (o4["label"] or ""), o4["label"])
                p.uncheck("#hideUsd")
                with p.expect_download(timeout=15000) as dl:
                    p.click("#dl")
                name = dl.value.suggested_filename
                check(f"c. {w}: Download gives the PNG ({name})", name.endswith(".png") and "olympus-nq-" in name, name)
                if shots and w == 390:
                    for st in ("neon",):
                        b64 = p.evaluate("() => document.getElementById('card').toDataURL('image/png').split(',')[1]")
                        import base64
                        open(os.path.join(SHOTS, "card-post-neon.png"), "wb").write(base64.b64decode(b64))
                    p.screenshot(path=os.path.join(SHOTS, "share-page-390.png"), full_page=True)
                # a past day (replay = backtest)
                p.select_option("#day", "2026-11-20")
                p.wait_for_function("document.getElementById('sum').textContent.startsWith('Backtest')", timeout=20000)
                o5 = p.evaluate(read)
                if w == 390:
                    ny = ZoneInfo("America/New_York")
                    ev, noon = (int(dt.datetime(2026, 11, 27, h, m, tzinfo=ny).timestamp()) for h, m in ((19, 30), (12, 0)))
                    cn = p.evaluate(f"[window.NQ_SHARE.cardNow({ev}), window.NQ_SHARE.cardNow({noon})]")
                    check("c. the card's day is the New York day: 19:30 ET reads the day as of 17:59 ET (the CME day has rolled), 12:00 ET reads now",
                          cn == [int(dt.datetime(2026, 11, 27, 17, 59, tzinfo=ny).timestamp()), noon], cn)
                if shots and w == 390:
                    import base64
                    b64 = p.evaluate("() => document.getElementById('card').toDataURL('image/png').split(',')[1]")
                    open(os.path.join(SHOTS, "card-replay-backtest.png"), "wb").write(base64.b64decode(b64))
                check(f"c. {w}: a past replay day (2026-11-20, ATLAS +$1,659) is stamped BACKTEST", "BACKTEST" in (o5["label"] or "") and "+$1,659" in (o5["label"] or ""), o5["label"])
                check(f"c. {w}: share page taps >= 44, no sideways scroll, nothing off the site, no console error",
                      not AK.taps(p) and AK.no_sideways(p) and not off and not errs, (AK.taps(p)[:4], off[:3], errs[:3]))
                ctx.close()
            # the green-day button on accounts.html (+$660 today) and none on a red day
            for name, pst, want in (("green", post, True), ("red", green_post(now - 120, -150.0), False)):
                ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, mock={"json?poll=1": NQL.ndjson(pst)})
                p.goto(f"{origin}/nq/accounts.html")
                if want:
                    p.wait_for_selector("#instaBtn", timeout=40000)
                else:
                    p.wait_for_timeout(6000)
                b = p.evaluate("() => { const b = document.getElementById('instaBtn'); return b ? { text: b.textContent, href: b.getAttribute('href'), h: b.getBoundingClientRect().height, vis: !b.hidden } : null; }")
                if want:
                    check("c. accounts.html on a green day: '📸 Make Insta card · +$660 today' -> share.html (>= 44 px)", b and b["vis"] and "+$660" in b["text"]
                          and b["href"] == "share.html" and b["h"] >= 44, b)
                else:
                    check("c. accounts.html on a red day: no automatic button", not b or not b["vis"], b)
                ctx.close()
            # d. the NQ home (index.html) at 390: '📸 Share today's P&L' in the hero, >= 44 px, its own row, no shift when the green day lights it
            for name, pst, want in (("green", post, "green"), ("red", green_post(now - 120, -150.0), None)):
                ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, mock={"json?poll=1": NQL.ndjson(pst)})
                p.goto(f"{origin}/nq/index.html")
                p.wait_for_selector("#shareDoor", timeout=40000)
                r0 = p.evaluate("() => { const r = document.getElementById('shareDoor').getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; }")
                if want:
                    p.wait_for_function("document.getElementById('shareDoor').dataset.day === 'green'", timeout=40000)
                else:
                    p.wait_for_timeout(6000)
                b = p.evaluate("""() => { const b = document.getElementById('shareDoor'), r = b.getBoundingClientRect(), h = document.getElementById('hero').getBoundingClientRect();
                    return { text: b.textContent, href: b.getAttribute('href'), x: r.x, y: r.y, w: r.width, h: r.height, day: b.dataset.day || null, inHero: r.top >= h.top && r.bottom <= h.bottom,
                      dup: !!document.getElementById('instaBtn'), sw: document.documentElement.scrollWidth, vw: innerWidth }; }""")
                check(f"d. NQ home 390 ({name} day): '📸 Share today's P&L' -> share.html in the hero, >= 44 px tall, its own row, no sideways scroll"
                      + (", lit gold" if want else ", not lit"), b["href"] == "share.html" and "Share today's P&L" in b["text"] and b["h"] >= 44 and b["inHero"]
                      and b["w"] >= 300 and b["day"] == want and not b["dup"] and b["sw"] <= b["vw"], b)
                if want:
                    check("d. NQ home: lighting it on a green day moves nothing (same box before / after)", abs(r0[2] - b["w"]) < 1 and abs(r0[3] - b["h"]) < 1, (r0, b))
                ctx.close()
    finally:
        srv.shutdown()
    return AK.finish()


if __name__ == "__main__":
    sys.exit(main())
