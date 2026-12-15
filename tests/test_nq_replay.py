"""NQ TRADE REPLAY (day-replay 2026-12-02): the "Your real trades" card on nq/replay.html (replaytrades.js + replaycore.js + replay.css).
A real trade from the PC's feed played back on its candles: entry, the bot's stop + target, the price path to each account's exit, every
account's $ (50K, 25K #2, Rapid, ATLAS funded), and the "what if" for an account that ended differently (12-02: ATLAS MACD long hit 8R on
the 50K +$1,016, 25K #2 +$339, Rapid +$340; ATLAS funded's stop moved to breakeven by hand -> $0 = -$680 vs the bot).
  a. static   the page loads pc_feed.js + replaytrades.js; text only (no innerHTML / eval / storage / POST); replaycore is pure; no outside
              URL; OLYMPUS NIGHT; the NQ home's trade list links to it
  b. node     the 12-02 day through livecore.trades -> group: one signal, 4 accounts in the owner's order, names never ids; the bot's plan
              = 8R from the target exits; the what-if = ATLAS funded only, -$680; all the bot's way = +$2,380; a stop-out day = no what-if;
              a lone hand exit -> the bars' plan; both levels in one bar = the stop; BLITZ never; no bars = no frame; merge dedupes
  c. 390      the trade is listed and opens, it plays (frames drawn, the playhead moves), the end shows every account's real $, the total
              and the -$680 line; reduced motion: no autoplay (the end shown); 1440: the accounts beside the chart; no sideways scroll, taps
              >= 44 px, no console error, nothing off the origin, no account digits on screen
    python -X utf8 -m tests.test_nq_replay [--static]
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
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

check = AK.check
NQ = os.path.join(AK.WEB, "nq")
ET = ZoneInfo("America/New_York")


def et(y, m, d, hh=0, mm=0) -> int:
    return int(dt.datetime(y, m, d, hh, mm, tzinfo=ET).timestamp())


ENTRY_T = et(2026, 12, 2, 2, 30)          # ATLAS MACD long 02:30 ET
TGT_T = et(2026, 12, 2, 4, 10)            # the 8R target
BE_T = et(2026, 12, 2, 3, 5)              # ATLAS funded out at breakeven by hand
E, SL, TP = 25600.0, 25578.75, 25770.0    # 21.25 pts = $42.50 a micro; 8R = 170 pts = $340 a micro


def at_rows():
    """the PC's ext "at" block: [t, xt, dir, qty, entry, stop, target, why, usd, r] per account (ids are the PC's labels, never shown)"""
    return [{"id": "mffu50k_eval", "l4": "9999", "tr": [[ENTRY_T, TGT_T, 1, 3, E, SL, TP, "TARGET", 1016.0, 7.97]]},
            {"id": "b25k_2", "l4": "9998", "tr": [[ENTRY_T, TGT_T, 1, 1, E, SL, TP, "TARGET", 339.0, 7.98]]},
            {"id": "rapid", "l4": "9997", "tr": [[ENTRY_T + 20, TGT_T, 1, 1, E, SL, TP, "TARGET", 340.0, 8.0]]},
            {"id": "atlas", "l4": "9996", "tr": [[ENTRY_T, BE_T, 1, 2, E, E, TP, "BE", 0.0, 0.0]]}]


def day_bars():
    """5-minute bars 01:00-05:00 ET: flat, the entry at 02:30, a dip to 25,601 at 03:00 (breakeven touched, the stop never), the target at 04:10"""
    way = [(et(2026, 12, 2, 1, 0), 25590.0), (ENTRY_T, 25598.0), (et(2026, 12, 2, 2, 45), 25625.0), (et(2026, 12, 2, 3, 0), 25601.0),
           (et(2026, 12, 2, 3, 30), 25690.0), (TGT_T, 25772.0), (et(2026, 12, 2, 5, 0), 25740.0)]
    out = []
    for t in range(way[0][0], way[-1][0], 300):
        k = max(i for i in range(len(way) - 1) if way[i][0] <= t)
        (t0, p0), (t1, p1) = way[k], way[k + 1]
        o = p0 + (p1 - p0) * (t - t0) / (t1 - t0)
        c = p0 + (p1 - p0) * (t + 300 - t0) / (t1 - t0)
        out.append([t, round(o * 4) / 4, round((max(o, c) + 2) * 4) / 4, round((min(o, c) - 2) * 4) / 4, round(c * 4) / 4])
    for b in out:                         # the 03:00 dip touches 25,601 at most (breakeven, never the stop); the 04:10 bar reaches the target
        if b[0] == et(2026, 12, 2, 2, 55):
            b[3] = 25600.0
        if b[0] == TGT_T - 300:
            b[2] = 25772.0
    return out


# ------------------------------------------------------------------------------------------------ a. static
def part_a():
    html = open(os.path.join(NQ, "replay.html"), encoding="utf-8").read()
    js = open(os.path.join(NQ, "replaytrades.js"), encoding="utf-8").read()
    core = open(os.path.join(NQ, "replaycore.js"), encoding="utf-8").read()
    css = open(os.path.join(NQ, "replay.css"), encoding="utf-8").read()
    code = re.sub(r"/\*.*?\*/|(?<![:'\"])//[^\n]*", "", js + core)
    check("a. replay.html loads pc_feed.js + replaytrades.js; the card, the list, the chart, the accounts, the what-if",
          "../pc_feed.js?v=" in html and 'src="replaytrades.js?v=' in html and all(f'id="{i}"' in html for i in ("tradeCard", "tList", "tChart", "tPlay", "tEnd", "tScrub", "tAccts", "tWhat")))
    check("a. text only, GET only: no innerHTML / insertAdjacentHTML / eval / storage / POST / sendBeacon",
          not re.search(r"innerHTML|insertAdjacentHTML|\beval\(|localStorage|sessionStorage|POST|sendBeacon", code))
    check("a. replaycore.js is pure (no document / window / fetch)", not re.search(r"\bdocument\.|\bwindow\.|\bfetch\(", re.sub(r"//[^\n]*", "", core)))
    check("a. no outside URL (the feed comes from status_feed.json)", not re.search(r"https?://(?!www\.w3\.org)", js + core))
    check("a. NQ Summit: #0f1012 / gold / mint, no violet / cyan / brown / olive",
          all(c in css for c in ("#0f1012", "#f1c14b", "#77db89")) and not any(v in css.lower() for v in ("#9d59ee", "#3e255e", "#4d2e76", "#16131e")) and not re.search(r"cyan|brown|olive|#00ffff|#8b4513|#808000", css, re.I))
    nq = open(os.path.join(NQ, "index.html"), encoding="utf-8").read()
    i = nq.find('id="tradesCard"')
    check("a. the NQ home's trade list links to the trade replay", i > 0 and 'href="replay.html#tradeCard"' in nq[i:i + 1200])


# ------------------------------------------------------------------------------------------------ b. node
HARNESS = r"""
const path = require('path');
(async () => {
  const C = await import(path.join(process.argv[2], 'replaycore.mjs'));
  const L = await import(path.join(process.argv[2], 'livecore.mjs'));
  const IN = JSON.parse(require('fs').readFileSync(process.argv[3], 'utf8'));
  const out = {};
  const sigs = C.group(L.trades(IN.lite, null).map((r) => ({ ...r, member: r.acct === 'mffu50k_eval' ? 'MACD' : r.member })));
  const g = sigs[0], R = C.results(g, IN.bars, null);
  out.n = sigs.length; out.names = g.accts.map((a) => a.name); out.stop = g.stop; out.title = C.title(g);
  out.plan = R.plan; out.total = R.total; out.what = R.what; out.botTotal = R.botTotal; out.rows = R.rows;
  // mid-trade (03:30): the 50K open with its unrealized $; ATLAS funded already out
  out.mid = C.results(g, IN.bars, IN.mid).rows;
  // a stop-out on every account: no what-if
  const stop = JSON.parse(JSON.stringify(IN.lite));
  for (const a of stop.at.a) a.tr = a.tr.map((r) => [r[0], r[1], 1, r[3], r[4], r[4] - 21.25, r[6], 'STOP', -42.5 * r[3] - 2, -1.0]);
  const S2 = C.group(L.trades(stop, null)); out.stopWhat = C.results(S2[0], IN.bars, null).what.length; out.stopPlan = C.results(S2[0], IN.bars, null).plan.r;
  // one account alone, closed by hand at breakeven: the plan comes from the bars (the target, 8R)
  const lone = { at: { a: [IN.lite.at.a[3]] } }, G3 = C.group(L.trades(lone, null))[0];
  const R3 = C.results({ ...G3, stop: 25578.75 }, IN.bars, null); out.lone = { plan: R3.plan, what: R3.what };
  // both levels in one bar = the stop
  out.both = C.walk({ t: 1000, entry: 100, stop: 90, target: 120, dir: 1 }, [[900, 100, 101, 99, 100], [1200, 100, 125, 85, 110]]);
  // BLITZ never
  out.blitz = C.group([{ acct: 'blitz', t: 5, dir: 1, entry: 1 }, { acct: 'acct_c', t: 5, dir: 1, entry: 1 }]).length;
  out.ids = ['mffu50k_eval', 'b25k_2', 'rapid', 'atlas', 'acct_b', 'lit', 'MFFU12345678', 'rapid2'].map((x) => C.nameOf(x).name);
  out.noframe = C.frame(g, [[IN.mid + 86400 * 2, 1, 2, 0, 1]]).bars.length;
  out.frame = C.frame(g, IN.bars);
  out.merge = C.mergeBars([[1, 1, 1, 1, 1], [2, 2, 2, 2, 2]], [[2, 3, 3, 3, 3]]);
  process.stdout.write(JSON.stringify(out));
})().catch((e) => { console.error(e); process.exit(1); });
"""


def lite_post(t=None):
    from tests import test_nq_live as NL
    p = NL.retime(NL.real(), t or (TGT_T + 3600))
    p["at"]["a"] = at_rows()
    p["board"]["trades"] = [{"src": "live", "acct": "mffu50k_eval", "entry_t": ENTRY_T, "exit_t": TGT_T, "side": "LONG", "qty": 3, "entry": E, "stop": SL,
                             "target": TP, "exit": "TARGET", "usd": 1016.0, "r": 7.97, "member": "MACD", "bot": "ATLAS"}]
    p["board"].get("lit", {}).pop("position", None)
    p["board"].get("atlas", {}).pop("position", None)
    return p


def part_b():
    exe = shutil.which("node")
    if not exe:
        check("b. node tests skipped: no node", True)
        return
    tmp = tempfile.mkdtemp(prefix="nqreplay-")
    try:
        shutil.copy(os.path.join(NQ, "replaycore.js"), os.path.join(tmp, "replaycore.mjs"))
        shutil.copy(os.path.join(NQ, "livecore.js"), os.path.join(tmp, "livecore.mjs"))
        h = os.path.join(tmp, "h.cjs")
        open(h, "w", encoding="utf-8").write(HARNESS)
        inp = os.path.join(tmp, "in.json")
        json.dump({"lite": {"at": {"a": at_rows()}}, "bars": day_bars(), "mid": et(2026, 12, 2, 3, 30)}, open(inp, "w", encoding="utf-8"))
        r = subprocess.run([exe, h, tmp, inp], capture_output=True, text=True, timeout=120)
        if r.returncode:
            check("b. node harness runs", False, r.stderr[-800:])
            return
        o = json.loads(r.stdout)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    check("b. 12-02: one signal, 4 accounts in the owner's order, the bot's stop (not the one moved by hand)",
          o["n"] == 1 and o["names"] == ["50K eval", "25K #2 eval", "Rapid 25K", "ATLAS funded"] and o["stop"] == SL, (o["n"], o["names"], o["stop"]))
    check("b. the title names the bot, the member and the time", "ATLAS MACD long" in o["title"] and "02:30 ET" in o["title"], o["title"])
    check("b. the bot's plan = the target exits: about 8R, from the accounts", o["plan"]["src"] == "accounts" and abs(o["plan"]["r"] - 7.98) < 0.05 and o["plan"]["why"] == "TARGET", o["plan"])
    check("b. every account's real $: +$1,016 / +$339 / +$340 / $0 = +$1,695", [x["usd"] for x in o["rows"]] == [1016, 339, 340, 0] and o["total"] == 1695, [x["usd"] for x in o["rows"]])
    w = o["what"]
    check("b. the what-if: ATLAS funded only, about -$680 vs the bot ('Left on the table')",
          len(w) == 1 and w[0]["name"] == "ATLAS funded" and abs(w[0]["diff"] + 680) <= 5 and "Left on the table" in w[0]["text"], w)
    check("b. all accounts the bot's way: about +$2,380 (vs +$1,695 real)", o["botTotal"] is not None and abs(o["botTotal"] - 2380) <= 10, o["botTotal"])
    mid = {x["name"]: x for x in o["mid"]}
    check("b. at 03:30 the 50K is in the trade (marked to the bar), ATLAS funded is out at $0",
          mid["50K eval"]["live"] and mid["50K eval"]["usd"] > 0 and mid["ATLAS funded"]["done"] and mid["ATLAS funded"]["usd"] == 0, (mid["50K eval"], mid["ATLAS funded"]))
    check("b. a stop-out on every account: the plan is -1R, no what-if", o["stopWhat"] == 0 and abs(o["stopPlan"] + 1) < 0.01, (o["stopWhat"], o["stopPlan"]))
    check("b. one account alone, out at breakeven by hand: the plan comes from the bars (the target), -$680 vs the bot",
          o["lone"]["plan"]["src"] == "bars" and o["lone"]["plan"]["why"] == "TARGET" and len(o["lone"]["what"]) == 1 and abs(o["lone"]["what"][0]["diff"] + 680) < 1, o["lone"])
    check("b. both the stop and the target in one bar = the stop (the careful read)", o["both"]["why"] == "STOP" and o["both"]["r"] == -1, o["both"])
    check("b. BLITZ / acct_c never a signal", o["blitz"] == 0)
    check("b. names only, never an id", o["ids"] == ["50K eval", "25K #2 eval", "Rapid 25K", "ATLAS funded", "ATLAS funded", "50K eval", "Other account", "Rapid 25K #2"], o["ids"])
    f = o["frame"]
    check("b. the frame: a few bars before the entry to a few after the last exit; bars far from the trade = no frame",
          o["noframe"] == 0 and f["entryI"] == 12 and f["exitI"] > f["entryI"] and len(f["bars"]) == f["exitI"] + 7, (o["noframe"], f.get("entryI"), f.get("exitI"), len(f["bars"])))
    check("b. merged bars: oldest first, the newer source wins a duplicate time", o["merge"] == [[1, 1, 1, 1, 1], [2, 3, 3, 3, 3]], o["merge"])


# ------------------------------------------------------------------------------------------------ c. the page
SNAP = """() => { const T = window.NQTRADES.S; return { n: T.sigs.length, id: T.sig && T.sig.id, p: T.p, bars: T.F.bars.length, frames: T.frames, playing: T.playing,
  list: [...document.querySelectorAll('#tList .tpick')].map((b) => b.textContent), accts: document.getElementById('tAccts').innerText,
  what: document.getElementById('tWhat').innerText, now: document.getElementById('tNow').textContent, title: document.getElementById('tTitle').textContent } }"""


def part_c():
    try:
        import playwright  # noqa: F401
    except ImportError:
        check("c. page tests skipped: no Playwright", True)
        return
    from tools import pc_report as P
    from tests import test_nq_live as NL
    bars = day_bars()
    closed = [{"k": k, "s": 1, "q": q, "t": ENTRY_T, "e": E, "xt": x, "x": px, "usd": u, "r": r, "why": w}
              for k, q, x, px, u, r, w in (("z50k", 3, TGT_T, TP, 1016.0, 7.97, "TARGET"), ("z25k2", 1, TGT_T, TP, 339.0, 7.98, "TARGET"),
                                           ("rapid", 1, TGT_T, TP, 340.0, 8.0, "TARGET"), ("atlas25f", 2, BE_T, E, 0.0, 0.0, "BE"))]
    accts = {"z50k": ["Zlarior 50K", "LIT", "LIVE"], "z25k2": ["Zlarior 25K #2", "LIT", "LIVE"], "rapid": ["Rapid 25K", "LIT", "LIVE"], "atlas25f": ["ATLAS funded 25K", "ATLAS", "LIVE"]}
    bp = P.pack_bars(bars, [], closed, accts, now=bars[-1][0] + 400, day="2026-12-02")
    lite = lite_post(bars[-1][0] + 400)
    body = NL.ndjson(lite, bp)
    srv, origin = AK.serve()
    try:
        with AK.browser() as br:
            for w, hgt in ((390, 844), (1440, 900)):
                ctx, p, errs, seen, off = AK.page(br, origin, w=w, h=hgt, mock={"json?poll=1": body})
                p.goto(f"{origin}/nq/replay.html")
                p.wait_for_function("window.NQTRADES && window.NQTRADES.ready()", timeout=60000)
                p.wait_for_timeout(700)
                a = p.evaluate(SNAP)
                if w == 390:
                    check("c. 390: the 12-02 trade is listed and opens; it plays (frames drawn, the playhead moving)",
                          a["n"] >= 1 and a["id"] == str(ENTRY_T) and any("ATLAS MACD long" in x for x in a["list"]) and a["bars"] > 20 and a["frames"] > 3 and a["p"] > 0
                          and "ATLAS MACD long" in a["title"], a)
                p.locator("#tEnd").click()
                p.wait_for_timeout(300)
                z = p.evaluate(SNAP)
                check(f"c. {w}: the end: every account's real $ (+$1,016, +$339, +$340, $0), the total +$1,695",
                      all(s in z["accts"] for s in ("50K eval", "+$1,016", "25K #2 eval", "+$339", "Rapid 25K", "+$340", "ATLAS funded", "+$1,695")), z["accts"])
                check(f"c. {w}: the what-if: ATLAS funded about -$680 vs the bot; all the bot's way about +$2,380",
                      "ATLAS funded" in z["what"] and re.search(r"-\$6[78]\d", z["what"]) and re.search(r"\+\$2,3[78]\d", z["what"]), z["what"])
                txt = p.evaluate("document.getElementById('tradeCard').innerText")
                check(f"c. {w}: no account digits / PC ids on screen", not re.search(r"\b999\d\b|mffu50k|b25k_2|acct_", txt), re.findall(r"\b999\d\b|mffu50k|b25k_2|acct_", txt))
                if w == 1440:
                    pos = p.evaluate("() => ['tChart', 'tAccts'].map((i) => { const r = document.getElementById(i).getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top)]; })")
                    check("c. 1440: the accounts beside the chart", pos[0][0] < pos[1][0], pos)
                check(f"c. {w}: no sideways scroll, taps >= 44 px, no console error, nothing off the origin",
                      AK.no_sideways(p) and not AK.taps(p) and not errs and not off, (AK.taps(p)[:4], errs[:3], off[:3]))
                ctx.close()
            ctx, p, errs, seen, off = AK.page(br, origin, reduced=True, mock={"json?poll=1": body})
            p.goto(f"{origin}/nq/replay.html?trade={ENTRY_T}")
            p.wait_for_function("window.NQTRADES && window.NQTRADES.ready()", timeout=60000)
            p.wait_for_timeout(500)
            r = p.evaluate(SNAP)
            check("c. reduced motion: no autoplay, the end shown (every account's $)", not r["playing"] and r["p"] == r["bars"] - 1 and "+$1,016" in r["accts"], r)
            ctx.close()
            ctx, p, errs, seen, off = AK.page(br, origin, mock={"json?poll=1": "\n"})
            p.goto(f"{origin}/nq/replay.html")
            p.wait_for_function("window.NQTRADES && window.NQTRADES.ready()", timeout=60000)
            e = p.evaluate(SNAP)
            check("c. no feed: says so plainly, the backtest days still there", e["n"] == 0 and "PC" in p.evaluate("document.getElementById('tList').textContent") and not errs, (e, errs[:2]))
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
