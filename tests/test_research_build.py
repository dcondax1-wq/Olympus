"""Data hub 04, Research galaxy (day-1220-hubs-events): tools/hubs/research_build.py -> nq/hubs/research.json, and the page parts.
Offline (reads the repo's write-ups and a fixture ledger).
  a. scrub(): strategy names -> "the live strategy" / "the second strategy"; a sentence with $, an account word or another name
     is dropped; paths, parentheses, hashes go; boilerplate goes
  b. verdict classes: adopted / adopt-candidate -> kept, promising -> testing, rejected -> rejected, the rest -> note
  c. the live path: ids of kept write-ups about the live strategy, oldest first, none about money / accounts
  d. ledger: research lines of the last 7 days only (ops rounds left out), scrubbed
  e. build(): counts add up, week list, headline; nothing banned anywhere in the output; the committed file passes too
  f. page: s_brain.js verdict colours + key, the constellation path, research.json picks, search (text only), the comet; brain.html
     key, search box, stale line; nightly runs the builder

  python -X utf8 -m tests.test_research_build        # ~2 s
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools.hubs import research_build as RB  # noqa: E402

RES = []
NOW = dt.datetime(2026, 12, 20, 10, 0, tzinfo=RB.ET)
BANNED = re.compile(r"\$\s?\d|\bbalance|\bprofit|\bpayout|\bdrawdown|\bto pass\b|\bfunded\b|\beval\b|\baccount|\b(LIT|ATLAS|Zlarior|BLITZ|Rapid|EMA)\b|…", re.I)
LEDGER = """# ledger
| Date | Finding | $ | Status |
|---|---|---|---|
| 2026-12-18 | ATLAS fills 14 ticks worse | ~$7 a trade | WATCH |
- 12-17 00:00 ET NIGHT edge tests (branch night-x, research/edge/RESULTS.md): REJECTED, nothing for the owner. 46 rules on NQ, costs in, coin-flip placebo. None beats its coin-flip twin in every span.
- 12-19 09:30 ET light finder round: 0 owner notes; PC fresh; smoke 11/11.
- 12-01 NIGHT old study: REJECTED. Too old for this week.
"""


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:400]}"))


def main() -> int:
    # a
    s = RB.scrub("Zlarior (LIT) wins more with a tighter stop (tools/x.py). ATLAS gains 2R a week. The eval pays $500 sooner. Commit abc1234def fixed it.")
    check("a. scrub: names -> plain words; money / account sentences dropped; paths gone",
          "the live strategy" in s.lower() and "the second strategy" in s and "$" not in s and "eval" not in s and "tools/" not in s and "abc1234" not in s, s)
    check("a. scrub: boilerplate and empty results", RB.scrub("PAPER RESEARCH ONLY. Pre-registered first.") == "" and RB.scrub("$5 a day on the 50K account.") == "")
    # b
    check("b. verdict classes", RB.VCLASS["adopted"] == "kept" and RB.VCLASS["adopt-candidate"] == "kept" and RB.VCLASS["promising"] == "testing"
          and RB.VCLASS["rejected"] == "rejected" and RB.VCLASS["info"] == "note")
    # c
    from tools import obsidian_brain as OB
    W = OB.writeups(ROOT)
    live = RB.live_chain(W)
    by = {RB.hid(w["stem"]): w for w in W}
    check("c. live path: kept write-ups about the live strategy, oldest first, none about money",
          live and all(RB.VCLASS.get(by[i]["verdict"]) == "kept" and not RB.DROP.search(by[i]["title"]) for i in live)
          and [by[i]["date"] for i in live] == sorted(by[i]["date"] for i in live), live)
    # d
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "L.md")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(LEDGER)
        items = RB.ledger_items(p, NOW.date())
    check("d. ledger: last 7 days, research lines only, scrubbed", len(items) == 1 and items[0]["t"].lower().startswith("edge tests")
          and items[0]["v"] == "rejected" and not BANNED.search(json.dumps(items)), items)
    # e
    rec = RB.build(now=NOW)
    c = rec["counts"]
    check("e. build: counts add up, findings keyed by write-up id, week list, headline", sum(c.values()) == len(rec["findings"]) == len(W)
          and rec["week"] and rec["headline"] and rec["id"] == "research" and all("id" in f and "v" in f for f in rec["findings"]), c)
    txt = json.dumps(rec, ensure_ascii=False)
    check("e. output: no $ amount, account word, bot name or cut-off text", not BANNED.search(txt), (BANNED.search(txt) or [""])[0])
    if os.path.isfile(RB.OUT):
        with open(RB.OUT, encoding="utf-8") as fh:
            t = fh.read()
        check("e. committed research.json: id research, clean", json.loads(t).get("id") == "research" and not BANNED.search(t), (BANNED.search(t) or [""])[0])
    # f
    web = os.path.join(ROOT, "tools", "web_public", "renaissance", "hubs")
    js = open(os.path.join(web, "s_brain.js"), encoding="utf-8").read()
    html = open(os.path.join(web, "brain.html"), encoding="utf-8").read()
    check("f. s_brain.js: reads research.json (optional), verdict colours, the live path, the comet, picks from findings",
          all(x in js for x in ("nq/hubs/research.json", "maybe(", "const VCOL", "kept:", "rejected:", "testing:", "live strategy's path", "TubeGeometry", "runComet", "VKICK[f.v]")))
    check("f. search: lights matches, dims the rest, results set as text", all(x in js for x in ("doSearch", "uSearch", "textContent = t", "hlA.needsUpdate")) and "innerHTML" not in js)
    check("f. never names the strategy in its own words", not re.search(r"\b(LIT|ATLAS|Zlarior|BLITZ)\b", "\n".join(ln for ln in re.sub(r"/\*.*?\*/", "", js, flags=re.S).splitlines() if ".test(" not in ln)))
    check("f. ids are hashes (FNV-1a, same in the page)", RB.hid("abc") == "1a47e90b" and "0x01000193" in js and "0x811c9dc5" in js.lower())
    check("f. brain.html: key, search box, results, stale line", all(x in html for x in ('id="brKey"', 'id="brQ"', 'id="brRes"', 'data-k="stale"', 'data-k="v-kept"')))
    check("f. no gold / purple in the page's own style", not re.search(r"gold|champagne|#FFD700|purple", html, re.I))
    check("f. nightly runs research_build.py", "research_build.py" in open(os.path.join(ROOT, "tools", "hubs", "nightly.py"), encoding="utf-8").read())
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
