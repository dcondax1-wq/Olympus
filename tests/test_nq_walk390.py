"""THE NQ PAGES AT 390 PX WITH 3 RAPIDS + A PASSED 50K (e6-walk 2026-12-03). The fleet grows to 6 accounts on Dec 3 (Rapid EOD 25K #2 and
#3) and the Zlarior 50K is $921 from passing. A PC post with all six (tests/nq_walk_fixture.walk_post: the 50K PASSED at $53,150) walks
every page in tools/web_public/nq/*.html.
  a. node: the passed 50K's Accounts card says it passed (no research "Funded ~ / 1st payout ~" eta, no "Pass chance"); the 3 Rapids are 3 cards
  b. static: no "4 accounts" hard-coded in the NQ pages' words (week.js, tools/week_review.py, roi.js), market.css taps >= 44 px wide
  c. Playwright 390 x 844, every NQ page: no sideways scroll, nothing wider than the screen, no console error, taps >= 44 px, nothing off the
     site; NQ Accounts shows 6 accounts / 6 live
    python -X utf8 -m tests.test_nq_walk390            (--static: parts a and b)
"""
from __future__ import annotations

import datetime as dt
import glob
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
from tests.nq_walk_fixture import NOW, ndjson, walk_post  # noqa: E402

check = AK.check
WEB = os.path.join(ROOT, "tools", "web_public")
NQ = os.path.join(WEB, "nq")

HARNESS = r"""
const fs = require('fs'), path = require('path');
(async () => {
  const dir = path.dirname(process.argv[2]);
  const F = require(path.join(dir, 'pc_feed.cjs')); globalThis.PC_FEED = F;
  const D = await import(path.join(dir, 'nqdesk.mjs')), K7 = await import(path.join(dir, 'clock7.mjs')), A = await import(path.join(dir, 'acctcore.mjs'));
  const IN = JSON.parse(fs.readFileSync(process.argv[3], 'utf8')), now = IN.now;
  const lite = F.parseLatest(IN.nd), h = F.homeOver({}, lite, now, null);
  const ctx = { ntTruth: D.ntTruth, lite, biz: IN.biz, payday: IN.payday, forecast: IN.forecast, nowS: now, today: K7.tradingDay(now), minuteET: 700, etDate: K7.tradingDay(now) };
  const M = A.build(D.accounts(h, IN.biz, now), K7.rows(lite, now), ctx);
  const out = { counts: M.counts, cards: M.cards.map((c) => ({ key: c.key, name: c.name, goal: c.goal, eta: c.eta, fc: A.extras(c, ctx).fc })) };
  process.stdout.write(JSON.stringify(out));
})().catch((e) => { console.error(e && e.stack || e); process.exit(1); });
"""


def part_a():
    exe = shutil.which("node")
    if not exe:
        print("  (node not installed: part a skipped)")
        return
    tmp = tempfile.mkdtemp(prefix="walk-")
    try:
        shutil.copy(os.path.join(WEB, "pc_feed.js"), os.path.join(tmp, "pc_feed.cjs"))
        for f in ("nqdesk", "clock7", "acctcore"):
            src = open(os.path.join(NQ, f + ".js"), encoding="utf-8").read()
            src = re.sub(r"from '\./goals_model\.js(\?v=[\w.]+)?'", "from './goals_model.mjs'", src)
            open(os.path.join(tmp, f + ".mjs"), "w", encoding="utf-8").write(src)
        shutil.copy(os.path.join(NQ, "goals_model.js"), os.path.join(tmp, "goals_model.mjs"))
        hp, ip = os.path.join(tmp, "h.cjs"), os.path.join(tmp, "in.json")
        open(hp, "w", encoding="utf-8").write(HARNESS)
        rd = lambda p: json.load(open(os.path.join(WEB, "business", p), encoding="utf-8"))  # noqa: E731
        json.dump({"nd": ndjson(*walk_post()), "now": NOW, "biz": rd("accounts.json"), "payday": rd("payday.json"), "forecast": rd("forecast.json")},
                  open(ip, "w", encoding="utf-8"))
        r = subprocess.run([exe, hp, hp, ip], capture_output=True, text=True, timeout=120)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode:
        check("a. node harness runs", False, r.stderr[-1500:])
        return
    o = json.loads(r.stdout)
    C = {c["key"]: c for c in o["cards"]}
    z = C.get("zlarior") or {}
    check("a. the PASSED 50K: 'Target reached', the eta says it passed (no research 'Funded ~ / 1st payout ~' date), no 'Pass chance'",
          (z.get("goal") or {}).get("text") == "Target reached" and z.get("eta", "").startswith("Passed") and "~" not in z.get("eta", "") and z.get("fc") is None, z)
    check("a. 6 accounts, the 3 Rapids are 3 cards (rapid1, rapid2, rapid3)",
          o["counts"]["all"] == 6 and {"rapid1", "rapid2", "rapid3"} <= set(C), (o["counts"], list(C)))
    r3 = C.get("rapid3") or {}
    check("a. a Rapid AT its target but still 'open' on the PC (its best day > 30% or < 4 days): NOT passed (keeps its research eta)",
          (r3.get("goal") or {}).get("text") == "Target reached" and not r3.get("eta", "").startswith("Passed"), r3)
    r1 = C.get("rapid1") or {}
    check("a. an eval not yet passed keeps its research eta + pass chance", "~" in r1.get("eta", "") and (r1.get("fc") is None or r1["fc"].get("label") == "Pass chance"), r1)


def part_b():
    words = {p: AK.read(os.path.join(ROOT, p)) for p in ("tools/web_public/nq/week.js", "tools/week_review.py", "tools/web_public/nq/roi.js")}
    hard = {p: re.findall(r"[^\n]{0,30}\b4 accounts\b", s) for p, s in words.items()}
    check("b. no '4 accounts' hard-coded in the words (the fleet is 6 from Dec 3)", not any(hard.values()), hard)
    from tools import roi_build as RB
    R = json.load(open(os.path.join(NQ, "roi.json"), encoding="utf-8"))
    lo, hi = sum(x["usd"] for x in RB.SPENT), sum(x.get("usd_hi", x["usd"]) for x in RB.SPENT)
    check("b. ROI spend = today's 6 accounts at the owner's prices: $91.80 + $63 + 3 x $97.20 + $43 (or $63) = $489.40-$509.40 (was 1 Rapid: "
          "net overstated by $194.40); roi.json carries it",
          len(RB.SPENT) == 6 and round(lo, 2) == 489.40 and round(hi, 2) == 509.40 and len(R.get("spent") or []) == 6
          and R.get("spent_lo") == 489.40 and R.get("spent_hi") == 509.40, (lo, hi, R.get("spent_lo"), R.get("spent_hi")))
    check("b. MFFU's sim-funded slots count FUNDED accounts only (an eval uses none): 6 held, 1 funded (ATLAS 25K) -> 1 of 5 used, "
          "a best next buy still named; never 'every slot is in use'",
          RB.held() == (6, {"mffu_builder_25k": 1}) and RB.USED_TOTAL == 1 and R.get("held") == 6 and R.get("funded") == 1
          and R.get("slots") == {"used": 1, "cap": 5} and isinstance(R.get("best"), dict) and "last free" not in R["best"]["line"]
          and "slot you can fund is in use" not in AK.read(os.path.join(NQ, "roi.js")), (RB.held(), R.get("slots"), R.get("best")))
    css = AK.read(os.path.join(NQ, "market.css"))
    check("b. market.css: the footer links are >= 44 px wide too (the 'Draws' link was 39 px)", re.search(r"\.links a\{[^}]*min-width:44px", css))


OVER = """() => { const W = innerWidth, out = []; for (const e of document.querySelectorAll('body *')) { const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
  if (!r.width || cs.display === 'none' || cs.visibility === 'hidden' || cs.position === 'fixed') continue; let p = e.parentElement, clip = false;
  while (p && p !== document.body) { if (/(auto|scroll|hidden|clip)/.test(getComputedStyle(p).overflowX)) { clip = true; break; } p = p.parentElement; }
  if (!clip && (r.right > W + 1 || r.left < -1)) out.push((e.id ? '#' + e.id : '') + '.' + String(e.className).slice(0, 30) + ' ' + Math.round(r.left) + '-' + Math.round(r.right)); }
  return out.slice(0, 6); }"""


def part_c():
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("  (playwright not installed: browser part skipped)")
        return
    at = dt.datetime.fromtimestamp(NOW, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    pages = sorted(os.path.basename(p) for p in glob.glob(os.path.join(NQ, "*.html")))
    srv, origin = AK.serve({"/home.json": None})
    bad = {}
    try:
        with AK.browser() as br:
            for pg in pages:
                ctx, p, errs, seen, off = AK.page(br, origin, w=390, h=844, mock={"json?poll=1": ndjson(*walk_post())})
                try:
                    p.goto(f"{origin}/nq/{pg}?welcome=0&intro=0&at={at}", timeout=60000)
                    p.wait_for_timeout(4500)
                    row = {"side": AK.no_sideways(p), "over": p.evaluate(OVER), "errs": errs[:3], "off": off[:3], "taps": AK.taps(p)[:3]}
                    if pg == "roi.html":
                        b = p.evaluate("document.getElementById('best').textContent")
                        check("c. ROI at 390 px: 'You hold 6 accounts (1 funded). If you buy again, ...' (neutral; never 'every slot is in use')",
                              "You hold 6 accounts (1 funded). If you buy again" in b and "in use" not in b, b)
                    if pg == "accounts.html":
                        row["sum"] = p.evaluate("document.getElementById('sum').textContent")
                        check("c. NQ Accounts at 390 px: '6 accounts · N armed' (olyfx: the one armed count, = the PC pill)", row["sum"].startswith("6 accounts · ") and " armed" in row["sum"], row["sum"])
                except Exception as e:  # noqa: BLE001
                    row = {"exc": str(e)[:200]}
                if row.get("exc") or not row["side"] or row["over"] or row["errs"] or row["off"] or row["taps"]:
                    bad[pg] = row
                ctx.close()
    finally:
        srv.shutdown()
    check(f"c. every NQ page ({len(pages)}) at 390 px with 6 accounts: no sideways scroll, nothing wider than the screen, no console error, "
          "taps >= 44 px, nothing off the site", not bad, bad)


def main():
    part_a()
    part_b()
    if "--static" not in sys.argv:
        part_c()
    AK.finish()


if __name__ == "__main__":
    main()
