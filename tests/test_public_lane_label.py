"""Privacy: the hidden lane's name never rides the PUBLIC status post (e4-publabel 2026-12-02).

    python -X utf8 -m tests.test_public_lane_label        (< 2 s)

The status post's "ck" block (engine/pc_checklist.block -> tools/pc_report ext "ck", "p4") is on a public ntfy topic. Its pillar list
named the hidden paper lane "BLITZ" ("practice on Sim101: 0 trades today, 0 of 40 to graduate"). It now carries the neutral label
"LAB"; every reader (the cloud's graduation job, the week review, pillar_lines) reads the new label and still reads old posts.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from engine import pc_checklist as PCC  # noqa: E402

RES = []


def check(name, ok, info=""):
    print(f"{'ok  ' if ok else 'FAIL'} {name}{(': ' + str(info)[:300]) if info != '' and not ok else ''}")
    RES.append(bool(ok))


def main() -> int:
    glance = {"bots": [{"id": "lit", "on": True, "armed": True}, {"id": "atlas", "on": True, "armed": True}]}
    bl = {"on": True, "account": "Sim101", "n": 2, "f": 41, "need": 40, "g": "graduated", "pf": 1.6, "net": 2100, "dd": -600, "slip": 1.2,
          "pm": 800, "since": "2027-01-20", "ga": "the ATLAS funded 25K", "gs": "$150 risk a trade"}
    cases = {"Sim practice lane (graduated)": dict(bl=bl), "Sim lane collecting": dict(bl={**bl, "g": "collecting"}),
             "paper lane": dict(bp={"paper": True, "fresh": True, "today_n": 1}), "BLITZ badge on": dict(blitz={"badge": "PAPER"}),
             "off": dict()}
    for nm, kw in cases.items():
        ck = PCC.block({}, glance=glance, tr={"on": True, "d": 3, "of": 60}, running=True, **kw)
        txt = json.dumps(ck)
        check(f"{nm}: the public ck block never says BLITZ", "blitz" not in txt.lower(), txt[:300])
        lab = next((p for p in ck.get("pl") or [] if p[0] == PCC.LANE_LABEL), None)
        check(f"{nm}: the lane is the neutral pillar {PCC.LANE_LABEL!r} (third, before order flow)",
              lab is not None and [p[0] for p in ck["pl"]] == ["LIT", "ATLAS", PCC.LANE_LABEL, "OF"], ck.get("pl"))
        check(f"{nm}: ck.bz still follows the lane's state", ck.get("bz") == lab[1], (ck.get("bz"), lab))
    check("pillar_lines: 'Lab: ...', never BLITZ", all("BLITZ" not in x for x in PCC.pillar_lines(ck)) and any(x.startswith("Lab: ") for x in PCC.pillar_lines(ck)),
          PCC.pillar_lines(ck))

    # the readers
    import blitz_grad_nightly as N
    for lbl in (PCC.LANE_LABEL, "BLITZ"):       # new posts + the old ones still on the topic
        r = N.run({"kind": "le-live", "ck": {"pl": [[lbl, "paper", "practice on Sim101: 0 trades today, 3 of 40 to graduate"]]}},
                  decisions=os.devnull)
        check(f"blitz_grad_nightly reads the {lbl} pillar's words", "3 of 40" in r["line"], r["line"])
    import week_review as WR
    for lbl in (PCC.LANE_LABEL, "BLITZ"):
        b = WR.blitz_block({"ck": {"pl": [[lbl, "paper", "practice on Sim101: 0 trades today, 3 of 40 to graduate"]]}})
        check(f"week_review.blitz_block reads the {lbl} pillar", "3 of 40" in str(b.get("state")), b.get("state"))
    check("is_lane: the new label and the old one", PCC.is_lane([PCC.LANE_LABEL, "off", "x"]) and PCC.is_lane(["BLITZ", "off", "x"])
          and not PCC.is_lane(["LIT", "run", "x"]))

    # red team 2026-12-02 (lead): the strategy room (nq/strat.js blitzState) reads the lane by its pillar label: LAB too
    import re
    import shutil
    import subprocess
    src = open(os.path.join(ROOT, "tools", "web_public", "nq", "strat.js"), encoding="utf-8").read()
    fn = re.search(r"function blitzState\(L\) \{.*?\n\}\n", src, re.S)
    node = shutil.which("node")
    if fn and node:
        js = ("const startsW = () => 'Not reported yet';\n" + fn.group(0) +
              "const out = ['LAB', 'BLITZ'].map((l) => blitzState({ ck: { pl: [['LIT', 'run', 'x'], [l, 'paper', 'practice on Sim101: 3 of 40']] } }));\n"
              "console.log(JSON.stringify(out));")
        r = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=30)
        try:
            o = json.loads(r.stdout.strip() or "[]")
        except ValueError:
            o = []
        check("nq/strat.js blitzState reads the LAB pillar (and old BLITZ posts): ON (paper) + its words",
              len(o) == 2 and all(x.get("on") and "3 of 40" in x.get("line", "") for x in o), (o, r.stderr[-200:]))
    else:
        check("nq/strat.js blitzState found (node present)", False, (bool(fn), node))
    from engine import blitz_grad as G
    g = G.evaluate([], {"grad_rule": "g1"}, {"state": "graduated", "since": "2027-01-20", "card": {"id": G.DECIDE_ID}})
    t = G.tiny(g) or {}
    check("the graduation card id riding the public bzl block is neutral (no BLITZ)", t.get("card") and "blitz" not in str(t["card"]).lower(), t)

    # D7 re-RT: the graduation card lands in tools/web_public/business/decisions.json (public site): neutral words, no code paths
    import re as _re
    import tempfile
    feed = {"bzl": {"on": True, "account": "Sim101", "g": "graduated", "f": 41, "n": 41, "pf": 1.6, "net": 2100, "dd": -600,
                    "slip": 1.2, "pm": 800, "ga": "the ATLAS funded 25K", "gs": "$150 risk a trade", "since": "2027-01-20"}}
    with tempfile.TemporaryDirectory() as td:
        dp = os.path.join(td, "decisions.json")
        json.dump({"v": 1, "kind": "olympus-decisions", "items": []}, open(dp, "w"))
        c = G.card_from_feed(feed)
        r = G.add_card(c, dp)
        raw = open(dp, encoding="utf-8").read()
        it = (json.loads(raw).get("items") or [{}])[0]
        check("public card: added once, the owner's question in neutral words",
              r.get("added") and it.get("question", "").startswith("Lab lane graduated: put it on the ATLAS funded 25K"), (r, it.get("question")))
        check("public card: never says BLITZ anywhere in decisions.json", "blitz" not in raw.lower(), raw[:400])
        paths = _re.findall(r"(?:engine|tools|data|research)/[\w./-]+|\b\w+\.(?:py|json)\b", raw)
        check("public card: no code / file paths in decisions.json", not paths, paths)
        check("public card: still a real card ($ impact, yes/no/later, the typed live phrase)", "$" in it.get("impact", "")
              and it.get("options") == ["yes", "no", "later"] and "live phrase" in it.get("applies", ""), it)
        raw_in = dict(G.card(dict(n=41, pf=1.6, net=2100, dd=-600, slip=1.2, per_month=800), {}), status="open")
        dp2 = os.path.join(td, "d2.json")
        json.dump({"v": 1, "kind": "olympus-decisions", "items": []}, open(dp2, "w"))
        G.add_card(raw_in, dp2)
        check("add_card neutralizes a raw card too (any caller)", "blitz" not in open(dp2, encoding="utf-8").read().lower())

    n = sum(RES)
    print(f"\n{n}/{len(RES)} passed")
    return 0 if n == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
