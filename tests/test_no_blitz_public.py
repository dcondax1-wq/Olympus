"""NO HIDDEN BOT ON THE PUBLIC SITE (fix-blitzpublic 2026-12-03; QA audit: BLITZ was on the public site as a chip, a pillar, a
meta description and in research / week-ahead / accounts / how-to JSON). tools/web_public is published as it is, so with the
owner's switch at its default (dashboard_view.json "hidden_bots": ["blitz"], engine/hidden_bots):

  a. DATA    no JSON / webmanifest under tools/web_public names BLITZ or its lanes (acctc, acctrb*) outside the "hidden_bots"
             stamp the pages read (tools/hide_public.leaks). agency/ = business leads (a shop called "Pizza Blitz"): skipped.
  b. PAGES   no .html names it outside <script> / <style>: no chip, no pillar, no meta description, no link, no comment.
  c. CODE    .js / .css / inline scripts: only the code that renders a bot when the data has it, or hides it (window.OLY_HIDDEN).
             Frozen per file (CODE_BASELINE, counted 2026-12-03): a NEW file naming it, or a file naming it MORE, fails;
             lower the number when you take code out.
  d. SOURCES the generators, run on fixtures WITH BLITZ rows, write it out: engine/hidden_bots.scrub_public + clean_text,
             tools/site_privacy.scrub (the public build's last step), weekahead.build, nq_howto_build.render,
             jarvis_search_build.public_docs, build_strats.hidden_rooms, build_brain_hub / build_research_hub / build_pillars;
             an empty switch ([]) leaves BLITZ in (it can come back with one switch).
  e. MODEL   pillars/pillarscore.build (the Home / NQ / Pillars chips): no BLITZ pillar while hidden; back with hidden_bots [].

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

# c. per file: how many times the CODE names the hidden bot (renders it when the data has it / hides it). Never raise a number.
CODE_BASELINE = {
    "aegis/aegis.js": 1, "aegis/aegiscore.js": 6, "board/board.js": 2, "board/boardmodel.js": 4, "boardcore.js": 12, "blitz.js": 47,
    "blitzcore.js": 71, "brain.js": 2, "brain/brain-scene.js": 3, "brain/brain.js": 6, "brain/braincore.js": 9, "brain/learned.js": 5,
    "business/accounts.js": 2, "business/mffucenter.js": 1, "business/mffumodel.js": 3, "business/payoutcard.js": 1,
    "cities/athens-plan.js": 1, "cities/hub-pillars.js": 2, "cities/hub.css": 4, "cities/mind/mind.js": 1, "cities/mind/mindcore.js": 9,
    "cities/world/ow-core.js": 2, "clean.js": 30, "colosseum/colosseum.js": 1, "colosseum/colosseumcore.js": 4, "deckcore.js": 24,
    "delphi/delphi.js": 2, "delphi/delphicore.js": 4, "demeter/demetercore.js": 5, "epilogue/epiloguecore.js": 6,
    "ergasterion/ergasterion.js": 1, "ergasterion/ergasterioncore.js": 4, "fleet.js": 2, "fx.js": 3, "fx/src/holo.js": 5,
    "fx/src/space.js": 5, "gate/launch.js": 1, "harmonia/harmonia.js": 1, "harmonia/harmoniacore.js": 6, "helios/helioscore.js": 5,
    "hera/heracore.js": 5, "hestia/hestia.js": 2, "hestia/hestiacore.js": 5, "holocore.js": 9, "hub/zeus.js": 1, "index.html": 2,
    "jarvis/apps.js": 1, "jarvis/assistant.js": 1, "jarvis/biz.js": 8, "jarvis/bots.js": 1, "jarvis/brain.js": 61, "jarvis/copilot-card.js": 1,
    "jarvis/copilot.js": 8, "jarvis/data.js": 22, "jarvis/index.html": 31, "jarvis/jdata.js": 1, "jarvis/jpeople.js": 1,
    "jarvis/kalshi-brain.js": 1, "jarvis/modes.js": 1, "jarvis/obsidian.js": 1, "jarvis/router.js": 1, "jarvis/safety.js": 2,
    "jarvis/skills3.js": 2, "jarvis/speech-text.js": 1, "jarvis/tools.js": 3, "jarvis/tours.js": 1, "jarvis/zenith-mode.js": 10,
    "jarvis/zeus.js": 8, "journal/edgecore.js": 1, "kairos/kairoscore.js": 4, "live.js": 2, "liveview.css": 1, "liveview.js": 9,
    "liveviewchart.js": 5, "main.js": 8, "mind/starter/starter_pack.js": 1, "mindcore.js": 8, "mission.js": 3, "missioncore.js": 14,
    "moirai/moirai.js": 3, "moirai/moiraicore.js": 3, "moneynowcore.js": 4, "nq/accounts.js": 2, "nq/acctcore.js": 3,
    "nq/alerts_core.js": 1, "nq/ask.js": 4, "nq/brainmind.js": 3, "nq/brains.js": 1, "nq/brainview.js": 1, "nq/brainviewcore.js": 9,
    "nq/clock7.js": 1, "nq/dol_core.js": 2, "nq/live.js": 1, "nq/livecore.js": 9, "nq/nq.css": 1, "nq/nqchart.js": 1,
    "nq/nqchartfeed.js": 1, "nq/nqcore.js": 14, "nq/nqdesk.css": 2, "nq/nqdesk.js": 6, "nq/nqhero.css": 1, "nq/nqnav.js": 2,
    "nq/payoutscore.js": 3, "nq/payready.js": 1, "nq/plancore.js": 5, "nq/pnlcal.js": 1, "nq/pnlcore.js": 2, "nq/ready_core.js": 12,
    "nq/replaycore.js": 2, "nq/share.js": 1, "nq/sharebtn.js": 2, "nq/storycore.js": 3, "nq/strat.css": 1, "nq/strat.js": 10,
    "nq/strategies_core.js": 7, "nq/trading_home_core.js": 5, "nq/week.js": 5, "nqdeep.js": 2, "oikos/oikos.js": 2,
    "oikos/oikoscore.js": 5, "olympus/acct_live.js": 4, "olympus/apps-list.js": 1, "olympus/gate-catalog.js": 3,
    "olympus/people-core.js": 3, "olympus/people-data.js": 1, "olympus/people-talk.js": 2, "olympus/pulse.js": 1, "olympus/truth.js": 15,
    "olympus/zeus_core.js": 3, "pc/pc.js": 1, "pc/pccore.js": 3, "pc_feed.js": 6, "pillars/data.js": 5, "pillars/datacore.js": 5,
    "pillars/hero.js": 1, "pillars/pillarof.js": 5, "pillars/pillars.js": 3, "pillars/pillarscore.js": 14, "pillars/pillarsfeed.js": 3,
    "pillars/strip.js": 2, "pillars/todaycore.js": 2, "planner/plannercore.js": 5, "plutus/plutus.js": 4, "plutus/plutusroadmap.js": 2,
    "plutus/roadmapfallback.js": 1, "polis/poliscore.js": 2, "polish.css": 5, "polish.js": 25, "pro.js": 1, "realcore.js": 13,
    "statuscore.js": 18, "sw.js": 3, "trading/index.html": 1, "trading/merged.js": 2, "trading/tradingcore.js": 3,
    "warroom/warcore.js": 15, "warroom/warroom.js": 1, "widget/nq-now.js": 2, "zenith.js": 2, "zenith_agora.css": 3,
    "zenith_money.js": 2, "zenith_nq.js": 1, "zenith_pages.js": 1,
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
    bad = HP.leaks(SITE, ("blitz",))
    check("a. no public JSON / webmanifest names BLITZ or its lanes (fix: python tools/hide_public.py, then fix the builder)", not bad,
          ", ".join(bad[:8]))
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
        n = len(RX.findall(text))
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
        os.makedirs(os.path.join(tmp, "agency"))
        with open(os.path.join(tmp, "nq", "weekahead.json"), "w", encoding="utf-8") as fh:
            json.dump(doc, fh)
        with open(os.path.join(tmp, "agency", "leads.json"), "w", encoding="utf-8") as fh:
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
        lead = json.load(open(os.path.join(tmp, "agency", "leads.json"), encoding="utf-8"))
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
        for t in ("build_brain_hub", "build_research_hub", "build_pillars"):
            mod = __import__(t)
            out = mod._public(fixture_doc())
            check(f"d. {t}: its public file leaves BLITZ out", not leaks_in(out), "; ".join(leaks_in(out)[:3]))
    finally:
        HB.FORCE = None


def pillars_model() -> None:
    if shutil.which("node") is None:
        print("SKIP e. no node")
        return
    js = r"""
import * as P from './tools/web_public/pillars/pillarscore.js';
const data = { pillars: P.PILLAR_BASE };
const ids = (d, c) => P.build(d, c || { nowS: 0 }).map((m) => m.id).join(',');
console.log(JSON.stringify({ dflt: ids(data), stamped: ids({ ...data, hidden_bots: [] }), home: ids(data, { nowS: 0, home: { hidden_bots: ['blitz'] } }),
  chips: P.chips(P.build(data, { nowS: 0 })).map((c) => c.name).join(',') }));
"""
    r = subprocess.run(["node", "--input-type=module", "-e", js], cwd=ROOT, capture_output=True, text=True, timeout=60)
    try:
        o = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        check("e. pillarscore runs in node", False, (r.stdout + r.stderr)[-300:])
        return
    check("e. pillarscore.build: no BLITZ pillar by default (switch not said = hidden)", "blitz" not in o["dflt"].split(",") and "lit" in o["dflt"], o["dflt"])
    check("e. pillarscore.build: home.json's hidden_bots stamp hides it; hidden_bots [] brings it back",
          "blitz" not in o["home"].split(",") and "blitz" in o["stamped"].split(","), json.dumps(o))
    check("e. the Home / NQ chips: no BLITZ chip", "BLITZ" not in o["chips"], o["chips"])


def main() -> int:
    scan_site()
    sources()
    pillars_model()
    print(f"\ntest_no_blitz_public: {'OK' if not FAILS else str(len(FAILS)) + ' FAILED'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
