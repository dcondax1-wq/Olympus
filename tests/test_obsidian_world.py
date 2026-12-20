"""ZEUS Brain, the world layer (day-1220-brain, tools/obsidian_world.py): the Scout crawler's facts, the Data hubs' learned stats, the
finder loop's findings and the business files become linked notes, and the same build writes the PUBLIC brain_summary.json.

    python -X utf8 -m tests.test_obsidian_world        (a temp folder + one read-only build of the real repo; ~1 min)

a. Markets: one Scout note per source with dated facts linked to their Day; one note per Data hub (news per release, liquidity
   touch odds per wall kind, grades); ZEUS Markets; the Day note lists what was learned that day
b. Findings: the ledger's table rows, dated bullets (MM-DD), '## <day>' sections and continuation lines -> one note per day with its
   FIXED / IDEA / CARD / REFUTED parts; ZEUS Findings; strategies linked
c. Business: one note per money machine, more work, the agency (counts only: no business names); ZEUS Business
d. Home maps the new areas; every [[link]] resolves; a second build writes nothing; two builds give the same bytes; scrub() ran
e. the Scout facts are kept (tracked snapshot) after the crawler forgets them; build() never writes the snapshot
f. brain_summary.json: the schema; no $, account words, bot names, URLs (public_text / leaks / write_summary refuses a leak);
   the real repo's summary is public-clean and in step with a fresh build
g. new trades in the feed (a new day) get their Day + Trade notes at the next build
h. the module: no network, no clock, no broker
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tests import test_obsidian_brain as TB  # noqa: E402  its fixture repo
from tools import obsidian_brain as OB  # noqa: E402
from tools import obsidian_world as OW  # noqa: E402

RES: list = []
LINK_RX = re.compile(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]")


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:500]}"))


w = TB.w

CRAWLER = {"id": "crawler", "asof": "2026-11-19T16:00:00-05:00",
           "docs": [{"id": "fomc", "kind": "money", "short": "FOMC", "title": "FED", "sub": "Statement · Nov 18", "date": "2026-11-18", "src": "federalreserve.gov"},
                    {"id": "sec-nvda", "kind": "business", "short": "NVDA 10-Q", "title": "NVIDIA", "sub": "10-Q", "date": "2026-10-25", "src": "sec.gov"}],
           "memory": [{"id": "fomc-vote", "first": "2026-11-18", "d": "2026-11-18", "k": "money", "src": "FOMC", "t": "The vote was 12 to 0.", "v": "12-0"},
                      {"id": "nvda-rev", "first": "2026-11-18", "d": "2026-11-18", "k": "business", "src": "NVDA 10-Q", "t": "NVIDIA revenue grew 50% (mail x@example.com).", "v": "+50%"},
                      {"id": "ust-10y", "first": "2026-11-19", "d": "2026-11-19", "k": "money", "src": "UST YIELDS", "t": "10-year Treasury 4.9%, up 5 basis points.", "v": "+5 bp"},
                      {"id": "nq-x", "first": "2026-11-19", "d": "2026-11-19", "k": "trading", "src": "NQ WEEK", "t": "NQ fell 2% on the week, costing $500 a contract.", "v": "-2%"}],
           "catches": [{"doc": "fomc", "k": "fomc-x", "text": "Fed wording changed.", "t": "2026-11-18", "why": "Words turn first."}]}
NEWS = {"id": "news", "asof": "2026-11-19T23:00 ET", "headline": "Next big one: CPI ($154 a contract) Tue 08:30 ET.",
        "stats": [{"k": "CPI: median first move", "v": "77 pts", "n": 37}], "score": {"hits": 8, "tries": 10, "what": "walk-forward", "by_kind_60": {"cpi": {"n": 9, "in80_pct": 80.0}}},
        "kinds": {"cpi": {"n": 37, "mv15": {"med_pts": 77.2}, "mv60": {"med_pts": 69.0}, "cont": {"continues": 27.0, "holds": 54.1, "fades": 18.9}, "settle_med": 35.0}}}
LIQ = {"id": "liquidity", "asof": "2026-11-19T16:05:00-0500", "headline": "Dealers lean lower.", "stats": [], "score": {"hits": 6, "tries": 10, "what": "oos"},
       "kinds": [{"kind": "D_POC", "n": 1060, "touch": 0.767, "touch_dist_only": 0.751, "reject": 0.483}], "draw_score": {"all": {"hits": 6, "tries": 10, "base_hits": 5}}}
GRADE = {"id": "today_grade", "day": "2026-11-18", "right": 3, "calls": 4, "text": "the brain called 3 of 4 right",
         "hubs": [{"id": "dayplan", "title": "Day plan", "right": 3, "calls": 4, "items": [{"name": "PDH taken", "call": "yes (60%)", "got": "yes", "hit": True}]}]}
SCORES = {"id": "scores", "days": [{"day": "2026-11-18", "right": 3, "calls": 4, "hubs": {"dayplan": [3, 4]}}], "right": 3, "calls": 4, "text": "3 of 4"}
LEDGER = """# Findings ledger

| Date | Finding | $ / risk | Status |
|---|---|---|---|
| 2026-11-18 | LIT stop placement bug on MFFU-123456789 | $40 a month | FIXED abc123 |
| 2026-11-18 | An idea for ATLAS exits | unknown | CARD (owner yes/no) |

- 11-19 09:30 ET light finder round: FOUND the feed late; FIXED it. REFUTED: "quiet nights skip" for LIT.
  continued: IDEA a pre-flight check.
- 2026-11-19 15:30 ET finder round SKIPPED (landing).

## 2026-11-20 night
- Quant hunt: 66 ideas, 0 pass; REJECTED all.
"""
MM = """# More money machines

| Machine | Startup cost | Hours / week | Realistic $ / month at 3 months | at 12 months | Risk | First 3 steps |
|---|---|---|---|---|---|---|
| **1. Freelance gigs** (Fiverr first) | $0 | 6-10 | $0-400 | $500-2,000 | Low. | 1. Sign up. 2. Publish. 3. Answer. |
| **2. Digital products** (5 built) | $0 | 1 | $0-50 | $100-500 | Low. | 1. List them. |

## 1. Freelance gig machine

The gigs in detail.
"""
WORK = {"_about": "Ways to make money next to the bots.", "updated": "2026-11-17", "first": ["Do the first thing."],
        "ideas": [{"rank": 1, "name": "Websites for local shops", "verdict": "legit", "usd_month": "$0-$1,000", "hours": "6 h", "cost": "$0", "why": "Shops need sites."}],
        "scams": [["Pay to unlock tasks", "A deposit first: a scam."]]}
LEADS = {"v": 1, "sample": True, "meta": {"city": "Sample City"}, "packages": [{"id": "starter", "name": "Starter site", "setup": 1500, "monthly": 79, "pitch": "Easy yes."}],
         "leads": [{"id": "w1", "name": "Joe's Secret Garage", "trade_label": "Auto repair", "tier": "A", "phone": "555-0100"},
                   {"id": "w2", "name": "Ann's Salon", "trade_label": "Salon", "tier": "B"}]}


def fixture(root):
    TB.fixture(root)
    w(root, OW.SCOUT_FILE, CRAWLER)
    hub = os.path.join("tools", "web_public", "nq", "hubs")
    w(root, os.path.join(hub, "news.json"), NEWS)
    w(root, os.path.join(hub, "liquidity.json"), LIQ)
    w(root, os.path.join(hub, "today_grade.json"), GRADE)
    w(root, os.path.join(hub, "scores.json"), SCORES)
    w(root, os.path.join(hub, "gamma.json"), {"id": "gamma", "asof": "2026-11-18", "last": {"date": "2026-11-18", "gex": 8.5, "dix": 0.47, "pct": 0.9, "sign": "positive"},
                                              "neg_days": 15, "days": 250, "src": "GEX file"})
    w(root, OW.LEDGER, LEDGER)
    w(root, "docs/MONEY_MACHINES.md", MM)
    w(root, "tools/web_public/business/work.json", WORK)
    w(root, "tools/web_public/agency/leads.json", LEADS)
    w(root, "tools/web_public/agency/jarvis.json", {"lines": ["2 leads in Sample City."]})


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="brain_world_")
    try:
        root, vault = os.path.join(tmp, "repo"), os.path.join(tmp, "vault")
        fixture(root)
        r1 = OB.build(vault, root=root)
        base = os.path.join(vault, OB.SUB)
        N = TB.notes_of(base)
        # a.
        want = ["Markets/Scout Fed.md", "Markets/Scout Filings.md", "Markets/Scout Yields.md", "Markets/Scout NQ.md", "Markets/Hub News reactions.md",
                "Markets/Hub Liquidity map.md", "Markets/Hub Grades (how the hubs did).md", "Markets/Hub Gamma field.md", "ZEUS Markets.md",
                "Findings/Findings 2026-11-18.md", "Findings/Findings 2026-11-19.md", "Findings/Findings 2026-11-20.md", "ZEUS Findings.md",
                "Business/Machine 1 Freelance gigs.md", "Business/Machine 2 Digital products.md", "Business/More work.md", "Business/Agency.md", "ZEUS Business.md",
                "Days/Day 2026-11-19.md", "Days/Day 2026-11-20.md"]
        miss = [x for x in want if x not in N]
        check("a. the build writes Markets (Scout + hubs), Findings, Business notes and their indexes", r1["ok"] and not miss, miss)
        sf = N.get("Markets/Scout Fed.md", "")
        check("a. a Scout note: its facts by the day learned (linked), its documents, its catches", "The vote was 12 to 0." in sf
              and "### Learned [[Day 2026-11-18|2026-11-18]]" in sf and "| FOMC | [[Day 2026-11-18\\|2026-11-18]] |" in sf and "Fed wording changed." in sf, sf[:900])
        check("a. no Scout note for a source with no facts (Auctions)", "Markets/Scout Auctions.md" not in N)
        nw = N.get("Markets/Hub News reactions.md", "")
        check("a. the news hub: one row per release (moves, continues / holds / fades, the 80% band)", "| CPI | 37 | 77.2 | 69.0 | 27.0% / 54.1% / 18.9% | 35.0 | 80.0% |" in nw
              and "[[ZEUS News]]" in nw, nw[:900])
        lq = N.get("Markets/Hub Liquidity map.md", "")
        check("a. the liquidity hub: touch odds per wall kind", "| D_POC | 1060 | 77% | 75% | 48% |" in lq, lq[:700])
        gr = N.get("Markets/Hub Grades (how the hubs did).md", "")
        check("a. grades: the day-by-day accuracy linked to the Day, the graded calls", "3 of 4 proven calls right" in gr and "[[Day 2026-11-18\\|2026-11-18]]" in gr
              and "| PDH taken | yes (60%) | yes | yes |" in gr, gr[:800])
        d19 = N.get("Days/Day 2026-11-19.md", "")
        check("a. the Day note: what Scout learned that day (linked to its source) + the findings", "## Markets learned (Scout)" in d19
              and "[[Scout Yields|UST YIELDS]]: 10-year Treasury 4.9%" in d19 and "[[Findings 2026-11-19|" in d19, d19[:900])
        # b.
        f18, f19, f20 = (N.get(f"Findings/Findings 2026-11-{d}.md", "") for d in ("18", "19", "20"))
        check("b. table rows -> one finding each with its status part (FIXED, CARD) and the strategies named", "fixed: 1" in f18 and "card: 1" in f18
              and "[[Zlarior (LIT)]]" in f18 and "[[ATLAS]]" in f18, f18[:900])
        check("b. an MM-DD bullet gets its year; continuation lines join it; its parts are all tagged", "continued: IDEA a pre-flight check." in f19
              and all(k in f19 for k in ("`FIXED`", "`IDEA`", "`REFUTED`", "`FOUND`")) and "`SKIPPED`" in f19, f19[:1200])
        check("b. a '## <day>' section's plain bullets belong to that day", "Quant hunt: 66 ideas" in f20 and "`REJECTED`" in f20, f20[:600])
        zf = N.get("ZEUS Findings.md", "")
        check("b. ZEUS Findings: totals and every day linked", "5 findings over 3 days" in zf and "[[Findings 2026-11-20\\|2026-11-20]]" in zf, zf[:700])
        check("b. scrub ran on the findings (no account id)", "123456789" not in f18)
        # c.
        m1, ag, zb = N.get("Business/Machine 1 Freelance gigs.md", ""), N.get("Business/Agency.md", ""), N.get("ZEUS Business.md", "")
        check("c. a money machine note: its numbers, risk, steps and the plan in full", "| $0 | 6-10 | $0-400 | $500-2,000 |" in m1 and "The gigs in detail." in m1, m1[:800])
        check("c. the agency note: counts, packages, trades; no business names or phones", "2 leads" in ag and "Starter site" in ag and "Auto repair 1" in ag
              and "Joe's Secret Garage" not in ag and "555-0100" not in ag, ag[:800])
        check("c. ZEUS Business links the machines, more work, the agency and Decisions", all(x in zb for x in ("[[Machine 1 Freelance gigs|Freelance gigs]]", "[[More work]]",
                                                                                                             "[[Agency]]", "[[ZEUS Decisions]]")), zb[:800])
        # d.
        home = N.get("ZEUS Home.md", "")
        check("d. Home maps the new areas", all(x in home for x in ("[[ZEUS Markets]]", "[[ZEUS Findings]]", "[[ZEUS Business]]")), home[-900:])
        bad = TB.dangling(vault)
        check("d. every [[link]] resolves", not bad, bad[:5])
        r2 = OB.build(vault, root=root)
        check("d. a second build writes nothing", r2["wrote"] == [] and r2["removed"] == [], r2["wrote"][:5])
        v2 = os.path.join(tmp, "v2")
        OB.build(v2, root=root)
        check("d. two fresh builds: the same bytes (and the same summary)", TB.notes_of(os.path.join(v2, OB.SUB)) == N
              and OB.build(v2, root=root)["summary"] == r1["summary"])
        check("d. scrub() on every new note (the email in a Scout fact)", "x@example.com" not in "\n".join(N.values()))
        # e.
        check("e. build() never writes the tracked Scout snapshot", not os.path.isfile(os.path.join(root, OW.SCOUT_TRACKED)))
        n = OW.snapshot_scout(root)
        check("e. snapshot_scout keeps every fact; a second run changes nothing", n == 4 and OW.snapshot_scout(root) == 0, n)
        cr = dict(CRAWLER, memory=CRAWLER["memory"][:1])
        w(root, OW.SCOUT_FILE, cr)
        OB.build(vault, root=root)
        sy = open(os.path.join(base, "Markets", "Scout Yields.md"), encoding="utf-8").read()
        check("e. the crawler forgot 3 facts: the brain still has them", "10-year Treasury 4.9%" in sy)
        # f.
        s = r1["summary"]
        ok_schema = (s.get("v") == 1 and s.get("asof") == "2026-11-19T16:00:00-05:00" and s.get("total") == r1["notes"]
                     and [a["id"] for a in s["areas"]] == ["markets", "trading", "research", "business", "system"]
                     and sum(a["n"] for a in s["areas"]) == s["total"] and all(isinstance(a["new7"], int) for a in s["areas"])
                     and 0 < len(s["newest"]) <= 12 and all(set(x) == {"area", "text", "from", "day"} and re.match(r"^\d{4}-\d\d-\d\d$", x["day"]) for x in s["newest"])
                     and len(s["lessons"]) <= 3 and isinstance(s["headline"], str) and s["headline"])
        check("f. brain_summary: the schema (v, asof, total = the notes, 5 areas, newest <= 12 with a day, lessons <= 3, headline)", ok_schema, json.dumps(s)[:700])
        check("f. brain_summary: no $, account word, bot name, URL or email (the $ fact is left out)", not OW.leaks(s)
              and not any("$" in x["text"] or "costing" in x["text"] for x in s["newest"]), OW.leaks(s)[:3])
        check("f. public_text: drops a $ part, renames the bots, refuses account words",
              OW.public_text("CPI moves 77 pts ($154 a contract).") == "CPI moves 77 pts." and OW.public_text("LIT and ATLAS ranked.") == "the live strategy and the second strategy ranked."
              and OW.public_text("The funded account paid out.") == "" and OW.public_text("See https://x.y") == "")
        try:
            OW.write_summary(tmp, dict(s, headline="Zlarior made $500"))
            refused = False
        except ValueError:
            refused = True
        check("f. write_summary refuses a summary that would leak", refused and not os.path.isfile(os.path.join(tmp, OW.SUMMARY)))
        check("f. write_summary writes once, then only on a change", OW.write_summary(tmp, s) is True and OW.write_summary(tmp, s) is False)
        real = os.path.join(ROOT, OW.SUMMARY)
        rs = json.load(open(real, encoding="utf-8")) if os.path.isfile(real) else {}
        txt = json.dumps(rs, ensure_ascii=False)
        check("f. the REAL brain_summary.json is public-clean (no $, account words, bot names, URLs, emails, ids)",
              rs.get("v") == 1 and not OW.leaks(rs) and not re.search(r"\$|https?:|@|\b\d{6,}\b|\b(LIT|ATLAS|BLITZ|Zlarior|MFFU)\b", txt), OW.leaks(rs)[:3])
        # g.
        tr = json.load(open(os.path.join(root, "tools/web_public/trading/trades.json"), encoding="utf-8"))
        tr["trades"].append({"acct": "zlarior", "bot": "LIT", "day": "2026-11-21", "hm": "02:05", "id": "c", "k": "TARGET", "q": 2, "r": 3.0,
                             "side": "SHORT", "src": "live", "usd": 300.0})
        w(root, "tools/web_public/trading/trades.json", tr)
        r3 = OB.build(vault, root=root)
        check("g. a new trade in the feed: its Day and Trade notes appear at the next build", "ZEUS Brain/Days/Day 2026-11-21.md" in r3["wrote"]
              and "ZEUS Brain/Trades/Trade 2026-11-21 0205 LIT short live.md" in r3["wrote"], r3["wrote"][:8])
        # h.
        src = open(os.path.join(ROOT, "tools", "obsidian_world.py"), encoding="utf-8").read()
        check("h. the module: no network, no clock, no broker", not re.search(r"urllib|requests|socket|ninjatrader|engine\.live\b|place_order|time\.time|\.now\(|today\(", src))
        # the real repo: committed vault + summary in step (obsidian_brain --check covers both)
        if os.path.isdir(os.path.join(ROOT, "vault", OB.SUB)):
            diff = OB.check()
            check("f. the committed vault/ and brain_summary.json match a fresh build (else: python tools/obsidian_brain.py)", not diff, diff[:5])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    n, ok = len(RES), sum(RES)
    print(f"obsidian world: {ok}/{n} " + ("ALL PASS" if ok == n else "FAILED"))
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
