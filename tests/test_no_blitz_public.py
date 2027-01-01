"""NO HIDDEN BOT ON THE PUBLIC SITE (fix-blitzpublic 2026-12-03; QA audit: BLITZ was on the public site as a chip, a pillar, a
meta description and in research / week-ahead / accounts / how-to JSON). tools/web_public is published as it is, so with the
owner's switch at its default (dashboard_view.json "hidden_bots": ["blitz"], engine/hidden_bots):

  a. DATA    no JSON / webmanifest under tools/web_public names BLITZ or its lanes (acctc, acctrb*) outside the "hidden_bots"
             stamp the pages read (tools/hide_public.leaks). agency/ = business leads (a shop called "Pizza Blitz"): skipped.
  b. PAGES   no .html names it outside <script> / <style>: no chip, no pillar, no meta description, no link, no comment.
  c. CODE    .js / .css / inline scripts: only the code that renders a bot when the data has it, or hides it (window.OLY_HIDDEN).
             Frozen per file (CODE_BASELINE, counted 2026-12-03 after this fix): a NEW file naming it, or a file naming it MORE, fails;
             lower the number when you take code out.
  d. SOURCES the generators, run on fixtures WITH BLITZ rows, write it out: engine/hidden_bots.scrub_public + clean_text,
             tools/site_privacy.scrub (the public build's last step), weekahead.build, nq_howto_build.render,
             jarvis_search_build.public_docs, build_strats.hidden_rooms, apps_list_build;
             an empty switch ([]) leaves BLITZ in (it can come back with one switch).
  e. MODEL   pillars/pillarscore.build (the Home / NQ / Pillars chips): the owner's BLITZ pillar (2026-11-23) stays behind ONE flag,
             SHOW_BLITZ_PILLAR (true), only as "built · OFF"; false = off the pillars too.
  f. PAGES   every page module that lists the bots, loaded as a PAGE would (a document, no switch said): no BLITZ row / card /
             lane / lobe / tab. In node with no document (the old unit tests) they still list it, as the switch [] does.

    python -X utf8 -m tests.test_no_blitz_public
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
SITE = os.path.join(ROOT, "tools", "web_public")
SKIP = ("agency/",)
RX = re.compile(r"(?<![a-z])(?:blitz|acctc(?![a-z])|acctrb\d*(?![a-z]))", re.I)
# 2027-01-01: world knowledge (the brief of that day: any question in the world) knows the Blitz of 1940, blitz chess and a blitz in football. There the word counts only on a line that speaks of his bots or accounts
WORLD, HIS = ("jarvis/web/pack/",), re.compile(r"(?<![a-z])(?:bots?|mffu|zlarior|atlas (?:bot|account|lane)|accounts?|evals?|payouts?|m?nq|trad(?:e|es|ing)|paper lane|acctc|acctrb\d*)(?![a-z])", re.I)

# c. per file: how many times the CODE names the hidden bot (renders it when the data has it / hides it). Never raise a number.
CODE_BASELINE = {
    "world/worlddata.js": 1,   # lead 2026-12-08: the thoughts filter that drops the hidden bot (hides, never shows)
    "gate/omega-home.js": 1,   # Project Omega 2026-12-08: the Home hide filter (hides, never shows)
    "omega/cortex.js": 2,      # Project Omega 2026-12-08: the brain pages' hide filters (hide, never show)
    "omega/gateway.js": 1,     # Project Omega 2026-12-08: the Gateway search drops the hidden bot's rows
    "omega/omega.js": 1,       # Project Omega 2026-12-08: the Development Center hide filter
    "olympus/motion3d.js": 1,   # day-olyfx 2026-12-07: the OLY_HIDDEN-style filter that keeps the hidden bot OUT of the system log (hides, never shows)
    # 2026-12-07 lead: the dash8 NQ modules name it only to HIDE it (filters /blitz/i, replace -> "a paper lane", comments)
    "nq/x-accounts-day.js": 5, "nq/x-core.js": 4, "nq/x-features.js": 4, "nq/x-updates.js": 7, "nq/x-worlds-landm.js": 3, "nq/x-worlds-m.js": 6, "nq/hcmodel.js": 3,
    "aegis/aegis.js": 1, "aegis/aegiscore.js": 14, "blitz.js": 60, "blitzcore.js": 70, "board/board.js": 2,
    "board/boardmodel.js": 4, "boardcore.js": 21, "brain.js": 3, "brain/brain-scene.js": 6, "brain/brain.js": 6,
    "brain/braincore.js": 14, "brain/learned.js": 5, "business/accounts.js": 2, "business/mffucenter.js": 1,
    "business/mffumodel.js": 3, "business/payoutcard.js": 1, "cities/athens-plan.js": 1, "cities/hub-pillars.js": 2,
    "cities/hub.css": 1, "cities/mind/mind.js": 1, "cities/mind/mindcore.js": 16, "cities/world/ow-core.js": 2, "clean.js": 56,
    "colosseum/colosseum.js": 1, "colosseum/colosseumcore.js": 12, "deckcore.js": 33, "delphi/delphi.js": 8,
    "delphi/delphicore.js": 4, "demeter/demetercore.js": 14, "epilogue/epiloguecore.js": 15, "ergasterion/ergasterion.js": 1,
    "ergasterion/ergasterioncore.js": 11, "fleet.js": 3, "fx.js": 9, "fx/src/holo.js": 7, "fx/src/space.js": 7,
    "gate/launch.js": 1, "harmonia/harmonia.js": 1, "harmonia/harmoniacore.js": 14, "helios/helioscore.js": 11,
    "hera/heracore.js": 13, "hestia/hestiacore.js": 13, "holocore.js": 13, "hub/zeus.js": 1, "index.html": 2,
    # 12-26: filters that drop the name from a list (never print it)
    "deepfield/pages/replay.js": 1, "jarvis/act.js": 2, "jarvis/agent.js": 3, "jarvis/chain.js": 2, "jarvis/anywhere-source.js": 1, "jarvis/watch.js": 1, "renaissance/jarvis-screens.js": 1,
    "jarvis/apps.js": 1, "jarvis/assistant.js": 1, "jarvis/biz.js": 10, "jarvis/bots.js": 2, "jarvis/brain.js": 78,
    "jarvis/copilot-card.js": 1, "jarvis/copilot.js": 12, "jarvis/data.js": 45, "jarvis/index.html": 31, "jarvis/jdata.js": 1,
    "jarvis/jpeople.js": 2, "jarvis/kalshi-brain.js": 1, "jarvis/modes.js": 1, "jarvis/obsidian.js": 1, "jarvis/router.js": 1,
    "jarvis/safety1.js": 1, "jarvis/skills3.js": 4, "jarvis/speech-text.js": 2, "jarvis/tools.js": 4, "jarvis/tours.js": 1,
    "jarvis/zenith-mode.js": 23, "jarvis/zeus.js": 12, "journal/edgecore.js": 2, "live.js": 2, "liveview.css": 1,
    "liveview.js": 12, "liveviewchart.js": 5, "main.js": 20, "mindcore.js": 10,
    "mission.js": 3, "missioncore.js": 21, "moirai/moirai.js": 3, "moirai/moiraicore.js": 8, "moneynowcore.js": 8,
    "nq/acctcore.js": 5, "nq/alerts_core.js": 2, "nq/ask.js": 4, "nq/brainmind.js": 3, "nq/brains.js": 1, "nq/brainview.js": 1,
    "nq/brainviewcore.js": 21, "nq/clock7.js": 1, "nq/dol_core.js": 3, "nq/livecore.js": 9, "nq/nqchart.js": 2,
    "nq/nqchartfeed.js": 1, "nq/nqcore.js": 21, "nq/nqdesk.js": 5, "nq/nqnav.js": 3, "nq/payoutscore.js": 3, "nq/payready.js": 1,
    "nq/plancore.js": 5, "aegis/opscore.js": 1, "renaissance/ren-live.js": 1, "renaissance/botlight.js": 1, "renaissance/dataroom/core.js": 1,   # 2026-12-10 (+ night-botlight 12-13: the bot light's armed count drops the hidden bot): hide filters only (hidden ids skipped / pnlcore's PAPER rows dropped), never a label (+ night-1217-dataroom: the Data room core.js H.hidden, its one hide filter)
    "nq/pnlcal.js": 1, "nq/pnlcore.js": 2, "nq/prcore.js": 10, "nq/ready_core.js": 18,
    "nq/replaycore.js": 4, "nq/sharebtn.js": 2, "nq/storycore.js": 3, "nq/strat.css": 1, "nq/strat.js": 14,
    "nq/strategies_core.js": 15, "nq/todaycore.js": 2, "nq/trading_home_core.js": 5, "nq/week.js": 8, "nq/weekahead.js": 2,
    "nq/x-accounts.js": 8, "nq/x-brain.js": 4, "nq/x-cockpit.js": 5, "nq/x-frame.js": 1, "nq/x-journal.js": 8,
    "nq/x-market.js": 5, "nq/x-perf.js": 3, "nq/x-ports.js": 3, "nq/x-system.js": 5, "nqdeep.js": 2, "olympus/acct_live.js": 4,
    "olympus/people-core.js": 6, "olympus/people-data.js": 1, "olympus/people-talk.js": 3, "olympus/pulse.js": 1,
    "olympus/truth.js": 27, "olympus/zeus_core.js": 3, "pc/pccore.js": 11, "pc_feed.js": 5, "pillars/data.js": 8,
    "pillars/datacore.js": 8, "pillars/hero.js": 1, "pillars/pillarof.js": 11, "pillars/pillars.js": 2,
    "pillars/pillarscore.js": 26, "pillars/strip.js": 5, "planner/plannercore.js": 9, "plutus/plutus.js": 5,
    "plutus/plutusroadmap.js": 2, "plutus/roadmapfallback.js": 17, "polis/poliscore.js": 12, "polish.css": 5, "polish.js": 32,
    "pro.js": 1, "realcore.js": 22, "statuscore.js": 21, "sw.js": 6, "trading/merged.js": 2, "trading/tradingcore.js": 5,
    "warroom/warcore.js": 23, "warroom/warroom.js": 1, "widget/nq-now.js": 3, "zenith.js": 2, "zenith_agora.css": 5,
    "zenith_money.js": 3, "zenith_nq.js": 1, "zenith_pages.js": 1,
    "gate/gate.js": 1,   # day-olyfx 2026-12-07: the one armed rule skips the hidden bot's "ar" entry (hides, never shows)
}

# a. files a builder owns whose own test counts every row (research write-ups, archive runs, lessons ...): they stay what the
# builder writes; the public build's last step (tools/site_privacy.scrub -> engine/hidden_bots.scrub_public) takes BLITZ out of the
# published copy, proved file by file below. Page examples (*fixture.json) likewise: the pages hide BLITZ themselves (part f).
PUBLISH_SCRUBBED = {
    "archive/index.json", "archive/runs-1.json", "archive/runs-2.json", "archive/runs-3.json", "athena/library.json",
    "brain/learn.json", "business/lab.json", "cities/brain-data.json", "cities/hub-data.json", "clio/hub.json",
    "colosseum/extra.json", "demeter/jarvis.json", "ergasterion/lessons.json", "ergasterion/queue.json", "hephaestus/data.json",
    "hestia/jarvis.json", "hub/help.json", "hub/whatsnew.json",
    "nq/strategies.json", "olympus/people.json", "olympus/polis-demo.json", "plutus/plans.json",
    "plutus/roadmap.json", "research/hub.json", "pillars/pillars-data.json",
}

FAILS: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  [{detail}]"))
    if not ok:
        FAILS.append(name)


def walk(site: str = SITE):
    for dp, dn, fn in os.walk(site):
        dn.sort()
        for n in sorted(fn):
            p = os.path.join(dp, n)
            rel = os.path.relpath(p, site).replace(os.sep, "/")
            if not rel.startswith(SKIP):
                yield p, rel


def scan_site() -> None:
    from tools import hide_public as HP
    from tools import site_privacy as SP
    bad = HP.leaks(SITE, ("blitz",))
    owned = [r for r in bad if r in PUBLISH_SCRUBBED or re.search(r"(^|/)[\w-]*fixture\.json$", r)]
    rest = [r for r in bad if r not in owned]
    check("a. no public JSON / webmanifest names BLITZ or its lanes outside the builder-owned archives and the page examples "
          "(fix: python tools/hide_public.py, then fix the builder)", not rest, ", ".join(rest[:8]))
    dirty = []
    for rel in owned:
        doc = json.load(open(os.path.join(SITE, *rel.split("/")), encoding="utf-8"))
        if leaks_in(SP.hide_bots_doc(rel, doc, ("blitz",))):
            dirty.append(rel)
    check(f"a. the {len(owned)} builder-owned archives / page examples that still name BLITZ in the repo come out of the public "
          "build's privacy pass (site_privacy.scrub) without it", not dirty, ", ".join(dirty[:6]))
    vis, code = [], {}
    for p, rel in walk():
        ext = os.path.splitext(rel)[1].lower()
        if ext not in (".html", ".js", ".mjs", ".css", ".svg", ".txt", ".md", ".xml"):
            continue
        text = open(p, encoding="utf-8", errors="replace").read()
        if ext == ".html":
            outside = re.sub(r"(?is)<script\b.*?</script>|<style\b.*?</style>", "", text)
            if RX.search(outside):
                m = RX.search(outside)
                vis.append(f"{rel}: ...{outside[max(0, m.start() - 50):m.end() + 20]!r}")
        n = len(RX.findall(text)) if not rel.startswith(WORLD) else sum(len(RX.findall(x)) for x in text.splitlines() if HIS.search(x))
        if n:
            code[rel] = n
    check("b. no page names BLITZ outside its scripts (chip, pillar, meta description, link, comment)", not vis, "; ".join(vis[:5]))
    grew = [f"{r}: {n} > {CODE_BASELINE.get(r, 0)}" for r, n in sorted(code.items()) if n > CODE_BASELINE.get(r, 0)]
    check("c. code naming BLITZ only where it already did (render-if-data / OLY_HIDDEN); no new file, no more mentions", not grew,
          "; ".join(grew[:8]))


def fixture_doc() -> dict:
    return {
        "hidden_bots": ["blitz"],
        "bots": [{"id": "lit", "name": "LIT (Zlarior)"}, {"id": "blitz", "name": "BLITZ"}, {"id": "atlas", "name": "ATLAS"}],
        "lanes": [{"lane": "acctc", "pnl": 10}, {"lane": "acctrb2", "pnl": 5}, {"lane": "rapid", "pnl": 1}],
        "acctrb3": {"pnl": 1}, "rapid_blitz": {"x": 1}, "blitz_v2": 1,
        "accounts": [{"key": "zlarior", "bots": "Zlarior only (eval). Once funded: Zlarior + ATLAS + BLITZ (if you say yes)"}],
        "intro": "The bots (LIT / ATLAS / BLITZ) never needed GitHub to trade. Only their reporting did.",
        "meta": "Zlarior (LIT 50K), ATLAS 25K and BLITZ 25K: status with the exact age",
        "pillars": "LIT, ATLAS, BLITZ, POSEIDON",
        "research": [{"id": "sn_blitz_today", "t": "base"}, {"title": "BLITZ does worse when the range is small"},
                     {"title": "LIT on Mondays", "text": "Fine. BLITZ also ran."}],
    }


def leaks_in(o) -> list:
    out = []

    def go(x, where):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == "hidden_bots":
                    continue
                if RX.search(str(k)):
                    out.append(where + "." + str(k))
                go(v, where + "." + str(k))
        elif isinstance(x, list):
            for i, v in enumerate(x):
                go(v, f"{where}[{i}]")
        elif isinstance(x, str) and RX.search(x):
            out.append(f"{where}={x[:60]!r}")
    go(o, "$")
    return out


def sources() -> None:
    from engine import hidden_bots as HB
    doc = fixture_doc()
    pub = HB.scrub_public(doc, ("blitz",))
    check("d. scrub_public: a doc full of BLITZ rows, keys, lanes and text comes out clean", not leaks_in(pub), "; ".join(leaks_in(pub)[:5]))
    check("d. scrub_public keeps the rest: LIT / ATLAS rows, the rapid lane, the hidden_bots stamp",
          [b["id"] for b in pub["bots"]] == ["lit", "atlas"] and [x["lane"] for x in pub["lanes"]] == ["rapid"]
          and pub["hidden_bots"] == ["blitz"] and pub["research"][-1]["title"] == "LIT on Mondays", json.dumps(pub)[:300])
    check("d. clean_text keeps the sentence and drops only BLITZ",
          pub["accounts"][0]["bots"] == "Zlarior only (eval). Once funded: Zlarior + ATLAS"
          and pub["intro"].startswith("The bots (LIT / ATLAS) never") and pub["meta"].startswith("Zlarior (LIT 50K), ATLAS 25K:")
          and pub["pillars"] == "LIT, ATLAS, POSEIDON", json.dumps({k: pub.get(k) for k in ("intro", "meta", "pillars")}))
    check("d. an empty switch ([]) leaves BLITZ in: it comes back with one switch", HB.scrub_public(doc, ()) == doc)
    check("d. lane ids only: acctCost / acctcore.js are not BLITZ", not HB.mentions("acctCost acctcore.js", ("blitz",))
          and HB.mentions("acctrb2_", ("blitz",)) and HB.mentions("sn_blitz_today", ("blitz",)))

    # the public build's last step: a JSON that names BLITZ is rewritten; agency/ (a shop called "... Blitz") is not
    from tools import site_privacy as SP
    tmp = tempfile.mkdtemp(prefix="noblitz_")
    try:
        os.makedirs(os.path.join(tmp, "nq"))
        os.makedirs(os.path.join(tmp, "agency", "leads", "towns"))
        with open(os.path.join(tmp, "nq", "weekahead.json"), "w", encoding="utf-8") as fh:
            json.dump(doc, fh)
        with open(os.path.join(tmp, "agency", "leads", "towns", "t.json"), "w", encoding="utf-8") as fh:
            json.dump({"leads": [{"name": "Pizza Blitz"}]}, fh)
        old = os.environ.get("LE_SCRUB_CACHE")
        os.environ["LE_SCRUB_CACHE"] = os.path.join(tmp, "no-cache.json")
        try:
            SP.scrub(tmp)
        finally:
            if old is None:
                os.environ.pop("LE_SCRUB_CACHE", None)
            else:
                os.environ["LE_SCRUB_CACHE"] = old
        got = json.load(open(os.path.join(tmp, "nq", "weekahead.json"), encoding="utf-8"))
        lp = os.path.join(tmp, "agency", "leads", "towns", "t.json")
        lead = json.load(open(lp, encoding="utf-8")) if os.path.exists(lp) else {"leads": [{"name": "Pizza Blitz"}]}
        check("d. site_privacy.scrub (every public build) writes BLITZ out of a published JSON", not leaks_in(got) and got.get("hidden_bots") == ["blitz"],
              "; ".join(leaks_in(got)[:4]))
        check("d. site_privacy.scrub leaves agency/ leads alone", lead["leads"][0]["name"] == "Pizza Blitz")
        from tools import hide_public as HP
        p = os.path.join(tmp, "nq", "x.json")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
        HP.clean_file(p, "nq/x.json", ("blitz",))
        raw = open(p, encoding="utf-8").read()
        check("d. hide_public rewrites a committed file clean and in its own layout (indent 1)", not leaks_in(json.loads(raw)) and raw.startswith('{\n "hidden_bots"'))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    HB.FORCE = ("blitz",)
    try:
        import weekahead as WA
        ids = [b["id"] for b in WA.build("2026-11-30")["bots"]]
        check("d. weekahead.build: no BLITZ bot on the public week-ahead", "blitz" not in ids and "lit" in ids, str(ids))
        import nq_howto_build as NH
        txt = NH.render({"intro": "The bots (LIT / ATLAS / BLITZ) never needed GitHub.", "steps": []})
        check("d. nq_howto_build.render: the how-to leaves BLITZ out", not RX.search(txt), txt[:120])
        import jarvis_search_build as JS
        rows = JS.public_docs([["app", "Four Pillars", "LIT, ATLAS, BLITZ, ORDER FLOW", "pillars", "", ""],
                               ["run", "risk", "sn_blitz_today. other tests", "#find=sn_blitz_today", "", ""],
                               ["app", "BLITZ room", "the scalper", "blitz", "", ""]])
        check("d. jarvis_search_build.public_docs: BLITZ docs go, the rest leave it out", len(rows) == 1 and not RX.search(json.dumps(rows)),
              json.dumps(rows)[:200])
        import build_strats as BS
        check("d. build_strats: the BLITZ room is not built while hidden", BS.hidden_rooms() == ["blitz"]
              and not os.path.exists(os.path.join(SITE, "nq", "strats", "blitz.json")))
        import apps_list_build as AL
        txt = AL._public_text("LIT, ATLAS, BLITZ, ORDER FLOW: status, accounts, edge, next")
        check("d. apps_list_build: the app list's purpose lines leave BLITZ out", txt == "LIT, ATLAS, ORDER FLOW: status, accounts, edge, next", txt)
        import site_privacy as SPV
        tbl = {"runs": [["lit_a", "LIT gap filter", "filters", 0, 1], ["bzx_b", "BLITZ momentum gate", "filters", 0, 1],
                        ["atl_c", "ATLAS window", "timing", 2, 0]], "threads": [[1, 2], [3, 4, 5]]}
        out = SPV.hide_bots_doc("archive/runs-1.json", tbl, ("blitz",))
        check("d. hide_bots_doc: a positional row naming BLITZ goes WHOLE (its other fields never shift left; 2026-12-14 archive / graph)",
              out["runs"] == [tbl["runs"][0], tbl["runs"][2]] and out["threads"] == tbl["threads"], out)
    finally:
        HB.FORCE = None


def pillars_model() -> None:
    if shutil.which("node") is None:
        print("SKIP e. no node")
        return
    js = r"""
import * as P from './tools/web_public/pillars/pillarscore.js';
globalThis.OLY_HIDDEN = new Set(['blitz']);
const data = { pillars: P.PILLAR_BASE };
const ids = (d, c) => P.build(d, c || { nowS: 0 }).map((m) => m.id).join(',');
console.log(JSON.stringify({ dflt: ids(data), stamped: ids({ ...data, hidden_bots: [] }), home: ids(data, { nowS: 0, home: { hidden_bots: ['blitz'] } }),
  flag: P.SHOW_BLITZ_PILLAR, line: (P.chips(P.build(data, { nowS: 0 })).find((c) => c.id === 'blitz') || {}).line }));
"""
    r = subprocess.run(["node", "--input-type=module", "-e", js], cwd=ROOT, capture_output=True, text=True, timeout=60)
    try:
        o = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        check("e. pillarscore runs in node", False, (r.stdout + r.stderr)[-300:])
        return
    check("e. pillarscore: the owner's BLITZ pillar (2026-11-23) is ONE switch, now false (owner 2026-12-07: BLITZ retired)", o["flag"] is False and not o.get("line"), o)
    check("e. pillarscore.build with the flag off (BLITZ retired 2026-12-07): no BLITZ pillar on a page while hidden",
          "blitz" not in o["dflt"].split(",") and "blitz" not in o["home"].split(","), json.dumps(o))


PAGE_JS = r"""
globalThis.document = {};                       // a page, and nobody said what is hidden: BLITZ is hidden (engine/hidden_bots.DEFAULT)
const W = './tools/web_public/';
const out = {};
const fx = (app) => { try { return JSON.parse(require('fs').readFileSync(W + app + '/fixture.json', 'utf8')); } catch (_) { return {}; } };
const keys = (o) => JSON.stringify(o);
(async () => {
  for (const app of ['aegis', 'demeter', 'epilogue', 'harmonia', 'hestia']) {
    const C = await import(W + app + '/' + app + 'core.js');
    const f = fx(app), home = f.home || { accounts: [{ key: 'zlarior', name: 'Zlarior' }, { key: 'blitz', name: 'BLITZ 25K' }] };
    const m = C.buildAccounts(home, f.accounts || []);
    out[app] = keys((m.accounts || m).map((a) => a && (a.key || a.name)));
  }
  const H = await import(W + 'helios/helioscore.js'); out.helios = keys(H.buildAccounts({ accounts: [{ key: 'blitz' }] }).accounts.map((a) => a.key));
  out.colosseum = keys((await import(W + 'colosseum/colosseumcore.js')).BOTS.map((b) => b.key));
  out.moirai = keys((await import(W + 'moirai/moiraicore.js')).PLAN_ORDER);
  out.brain = keys((await import(W + 'brain/braincore.js')).IDS);
  out.mind = keys((await import(W + 'cities/mind/mindcore.js')).LOBES.map((l) => l.id).concat((await import(W + 'cities/mind/mindcore.js')).PILLAR_IDS));
  out.ergasterion = keys((await import(W + 'ergasterion/ergasterioncore.js')).STATIONS.map((s) => s.id));
  out.brainview = keys((await import(W + 'nq/brainviewcore.js')).STRATS.map((s) => s.s));
  out.pillarof = keys((await import(W + 'pillars/pillarof.js')).PILLARS);
  out.kairos = keys(await import(W + 'kairos/kairoscore.js'));
  out.strategies = keys(require(W + 'nq/strategies_core.js').ORDER || []);
  const R = require(W + 'nq/ready_core.js');
  out.ready = R && R.board ? keys(R.board({ t: Date.now() / 1000 }).bots.map((b) => b.name)) : '[]';
  console.log(JSON.stringify(out));
})().catch((e) => { console.log(JSON.stringify({ error: String(e && e.stack || e) })); });
"""


def page_modules() -> None:
    if shutil.which("node") is None:
        print("SKIP f. no node")
        return
    r = subprocess.run(["node", "-e", PAGE_JS], cwd=ROOT, capture_output=True, text=True, timeout=120)
    try:
        o = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        check("f. the page modules load in node", False, (r.stdout + r.stderr)[-400:])
        return
    check("f. the page modules load in node", "error" not in o, str(o.get("error"))[:400])
    hits = {k: v for k, v in o.items() if k != "error" and RX.search(str(v))}
    check("f. loaded as a page with no switch said: no BLITZ in the accounts of Aegis, Demeter, Epilogue, Harmonia, Hestia, Helios, "
          "Colosseum's league, Moirai's plans, the Brain's regions, the Mind's lobes, Ergasterion's stations, the NQ brains, "
          "the strategies hub, the Ready board, the pillar filter or Kairos's windows", not hits, json.dumps(hits)[:400])


def main() -> int:
    scan_site()
    sources()
    pillars_model()
    page_modules()
    print(f"\ntest_no_blitz_public: {'OK' if not FAILS else str(len(FAILS)) + ' FAILED'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
