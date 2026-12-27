"""PRIVACY LANE 12-26 (q-privacy): the gaps found on the live site and in the cloud publish stay closed. Seconds, no network.

  a. LEADS    the lead lists (kinds web_leads_town, redesign-list: thousands of rows with phone + street) are withheld from the public site
  a5. NAMES   a public file with a private file's name (papers inbox, heartbeat hub) is published, the private one is not
  b. OWNER    the owner's name check also reads the other refs, so a shallow cloud clone still has something to compare with, and a
              bot's name or a one-word author never becomes a value to mask
  c. BRANCH   tools/branch_privacy flags planted private things by kind, passes the fakes and the normal lines, never prints a value
  d. DIFF     the same on a real temporary git repo: only what the branch ADDS is read

  e. MONEY    his savings, job income and what he saves for never leave with home.json / data.json, unless he switched them on

    python -X utf8 -m tests.test_w26_q_privacy
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import branch_privacy as BP  # noqa: E402
from tools import site_privacy as SP  # noqa: E402

RES: list = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({str(info)[:600]})" if info and not cond else ""), flush=True)


def leads():
    town = json.dumps({"v": 1, "kind": "web_leads_town", "town": "X", "leads": [{"id": "1", "name": "A Shop"}]}).encode()
    check("a1. a town's lead list is withheld", SP.private_file("agency/leads/towns/x.json", town))
    check("a2. the redesign list is withheld", SP.private_file("agency/leads/redesign.json", b'{"kind":"redesign-list","leads":[]}'))
    check("a3. the page's own words are not", SP.private_file("agency/callscript.json", b'{"kind":"call-script","v":1}') is None)
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "agency", "leads", "towns"))
        for rel, raw in (("agency/leads/towns/x.json", town), ("agency/offers.json", b'{"kind":"offers"}')):
            with open(os.path.join(d, *rel.split("/")), "wb") as fh:
                fh.write(raw)
        SP.scrub(d)
        left = [r for _p, r in SP.iter_files(d)]
        check("a4. the build's last step takes it out and keeps the rest", left == ["agency/offers.json"], left)


def namesakes():
    """a public file that shares a private file's name goes out; the private one never does, not even at that path"""
    with open(os.path.join(ROOT, "tools", "web_public", "deepfield", "data", "inbox.json"), "rb") as fh:
        papers = fh.read()
    check("a5. Deep Field's papers go out", SP.private_file("deepfield/data/inbox.json", papers) is None)
    pc = b'{"pc": "x", "bot": {}, "accounts": []}'
    check("a6. a PC heartbeat, an inbox elsewhere, an unread file and an account id at that path stay in",
          SP.private_file("nq/hubs/heartbeat.json", pc) and SP.private_file("day/inbox.json", papers) and SP.private_file("deepfield/data/inbox.json")
          and SP.private_file("nq/hubs/heartbeat.json", b'{"asof_et":1,"source":"MFFUEVBLDR' + b'618293570","qs":[],"ratio":1}'))


def owner():
    rows = ("Pat Q Sample\x1fpat.sample.77" + "@gmail.com\nClaude\x1fnoreply@anthropic.com\nNight Crew\x1fcrew@olympus.local\n"
            "solo\x1fsolo.dev.88" + "@gmail.com\n")
    real = SP._git
    SP._git = lambda *a: rows if "--all" in a else "Claude\x1fnoreply@anthropic.com\x1fClaude\x1fnoreply@anthropic.com\n"
    try:
        ids = SP.owner_idents()
        can = SP.canaries(None, env={"OLYMPUS_HOME": tempfile.gettempdir()}, handles=False)
    finally:
        SP._git = real
    names = [v for lb, v in ids if lb.endswith("name")]
    check("b1. the name comes from the other refs", names == ["Pat Q Sample"], len(names))
    check("b2. a bot with two words and a one-word author are not names to mask", not any(v in ("Night Crew", "solo") for _l, v in ids))
    check("b3. the publish's own list has it even when this branch holds bot commits only", ("a git author name", "Pat Q Sample") in can)


def own_money():
    """made-up figures: the card's shape is engine/money_goal.build's"""
    from engine import money_goal as MG
    card = MG.build({}, {"settings": {"start": {"usd": 1111.0, "day": "2026-01-02"}, "plan": {"jobs": 2222.0}}}, now=1798306992)
    doc = {"goals": {"money": card}, "bot": {"room": 1500}}
    raw = json.dumps(doc)
    his = [str(g["title"]) for g in card["goals"][1:]]                       # read from the card, never written here
    check("e1. the fixture is the live site's case: his figures are in, nobody hid them", "1111" in raw and "2222" in raw and card["hidden"] is False)
    with tempfile.TemporaryDirectory() as d:
        for n in ("home.json", "data.json"):
            with open(os.path.join(d, n), "w", encoding="utf-8") as fh:
                fh.write(raw)
        SP.scrub(d)
        outs = [open(os.path.join(d, n), encoding="utf-8").read() for n in ("home.json", "data.json")]
    m = json.loads(outs[0])["goals"]["money"]
    check("e2. the build's last step takes savings, job income and what he saves for out of both files",
          not any(re.search(r"1,?111|2,?222", o) or any(x in o for x in his) for o in outs) and m["hidden"] is True and m["saved"] is None)
    check("e3. the account plan, the month goal and the rest of the file stay", m["stack"]["of"] == card["stack"]["of"] and m["goals"][0]["goal"] == 10000.0
          and [g["kind"] for g in m["goals"]] == ["month"] and json.loads(outs[0])["bot"] == {"room": 1500})
    on = MG.build({}, {"v": 1, "t": 1798306000, "inputs": {"settings": {"publish": True}, "savings": [{"day": "2026-12-01", "usd": 3333}]}}, now=1798306992)
    check("e4. his own switch still shows them", SP.hide_owner_money(on) == on and "3333" in json.dumps(on))
    check("e5. the public status post has the same pass", "1111" not in json.dumps(SP.public_status({"money": card}, extra=())))


VALS = [("a git author name", "Pat Q Sample")]
HIDE = ("blitz",)
W = "tools/web_public/"
PLANT = [("a key", "engine/x.py", "t = 'ghp_" + "Q7mZ2vK9pL4xR8tN1wB6yH3jF5dC0sGaE2uT" + "'"),
         ("the owner's name", "docs/x.md", "written by pat q sample today"),
         ("a webmail address", "docs/x.md", "write to someone.real" + "@gmail.com"),
         ("an account id", "docs/x.md", "account MFFUEVBLDR" + "618293570"),
         ("a phone", "docs/x.md", "call 410-" + "867-5309"),
         ("a card", W + "money/x.json", '{"n": "4539 1488 0343 ' + '6467"}'),
         ("his age in a page's code", W + "jarvis/x.js", "`He is " + "19 and building a bot`"),
         ("his age beside a date", "docs/x.md", "before he " + "turns 23 (2030-01-02)"),
         ("a folder", "docs/x.md", "C:\\Users\\" + "patquill\\Desktop\\a.txt"),
         ("the hidden bot in a page", W + "nq/x.html", "<b>BLITZ</b> made two trades"),
         ("the hidden bot in data", W + "nq/x.json", '{"bot": "BLITZ", "n": 2}')]
FINE = [("a fake key in a test", "tests/test_x.py", "k = 'ghp_" + "x" * 36 + "'"),
        ("a business's phone in the agency list", "agency/calls/x.csv", "Shop,410-" + "867-5309"),
        ("a fiction phone", "docs/x.md", "call 410-555-0142"),
        ("a masked account", "docs/x.md", "account MFFUEVBLDR…3570"),
        ("the hide switch itself", W + "nq/x.json", '{"hidden_bots": ["blitz"]}'),
        ("a plain result line", "research/x.json", '{"n": 1184, "pf": 1.32, "usd": 4120.5, "from": "2021-01-04"}'),
        ("a coin's price table", "memelab/x.csv", "2024-01-02,0.0000104,4539148803436467,77"),
        ("a font's licence", W + "f/x-OFL.txt", "Copyright (c) A Maker, a.maker.fonts" + "@gmail.com"),
        ("ages of other things", "docs/x.md", "median age 19 s, idm age 24, he is 2 trades behind, a 20-year bond"),
        ("a library's name for a time zone", W + "x.js", "const z = 'America/New_York';")]


def branch():
    miss = [n for n, rel, line in PLANT if not any(lv == "STOP" for lv, _k in BP.check_line(line, rel, VALS, HIDE))]
    check(f"c1. all {len(PLANT)} planted things are stopped", not miss, miss)
    false = [(n, BP.check_line(line, rel, VALS, HIDE)) for n, rel, line in FINE if any(lv == "STOP" for lv, _k in BP.check_line(line, rel, VALS, HIDE))]
    check(f"c2. none of {len(FINE)} normal lines is", not false, false)
    f = lambda rel, size=10, raw=None: [lv for lv, _k in BP.check_file(rel, size, raw)]
    check("c3. files: raw ticks, fills, a private name and a place in a photo stop; a big file is a look; a result file passes",
          f("data/pc/NQ_ticks_2026-12-24.csv.gz") == ["STOP"] and f("research/x/nt_fills.csv") == ["STOP"] and f(W + "money/household.json", 10, b"{}") == ["STOP"]
          and f("docs/a.jpg", 10, b"..GPSLatitude..") == ["STOP"] and f("research/x.json", 5_000_000) == ["LOOK"] and f("research/x/results.json") == [])


def ages():
    """no file of the public site, no doc and no builder says how old he is (seconds: git grep first)"""
    r = subprocess.run(["git", "-C", ROOT, "grep", "-lIiE", r"year[- ]old|turns? (1[6-9]|2[0-9]|30)|(he is|he's|i am|i'm|owner is) (1[6-9]|2[0-9])|age[- ](1[6-9]|2[0-9])",
                        "--", "*.md", "*.js", "*.json", "*.html", "*.py", ":!tests", ":!agency", ":!tools/web_public/agency", ":!*.min.js"], capture_output=True, text=True)
    bad = []
    for rel in r.stdout.splitlines():
        with open(os.path.join(ROOT, rel), encoding="utf-8", errors="replace") as fh:
            t = fh.read()
        bad += [f"{rel}:{t.count(chr(10), 0, m.start()) + 1}" for m in SP.OWNER_AGE_RX.finditer(t)]
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import pinakes_build as PB
    check("f2. the data catalogue shows no contact value, and still shows a name and a town",
          all(PB.CONTACT_RX.search(k) for k in ("phone", "biz.email", "address")) and not any(PB.CONTACT_RX.search(k) for k in ("name", "town", "telemetry_t.x", "kind")))
    check("f1. nothing in the repo says his age (path and line only)", not bad, bad[:20])


def media():
    """random bytes of a video are no address; a real one in a file's tags still is"""
    def kinds(t, b):
        return [f["kind"] for f in SP.scan_text(t, "x.mp4", [], binary=b)]
    noise, real = "Q@" + "ab.Zq", "jo.doe" + "@" + "webhost-mail.de"
    check("g1. eight random bytes in a video are not an email", "email" not in kinds(noise, True))
    check("g2. a real address in a video's tags is, and so is a short one ending in .me", "email" in kinds(real, True) and "email" in kinds("a@" + "bc.me", True))
    check("g3. in a text file the short one still counts", "email" in kinds(noise, False))


def graph():
    hid = "bli" + "tz"
    doc = {"fam": ["A", hid.upper(), "Ops"], "n": [{"i": k, "f": (0, 1, 2, 2)[k], "t": f"{hid} test" if k == 1 else f"test {k}"} for k in range(4)]
           + [{"i": 4, "f": 1, "t": "its other test"}], "e": [[0, 1], [0, 2], [2, 3], [3, 4]]}
    out = SP.hide_bots_doc("cities/brain-data.json", doc, (hid,))
    names = [x["t"] for x in out["n"]]
    check("h2. every node keeps its own family's name", [out["fam"][x["f"]] for x in out["n"]] == ["A", "Ops", "Ops"], out)
    check("h1. a hidden node leaves the brain page's graph and every link still joins the same two nodes",
          names == ["test 0", "test 2", "test 3"] and [[names[a], names[b]] for a, b in out["e"]] == [["test 0", "test 2"], ["test 2", "test 3"]]
          and [x["i"] for x in out["n"]] == [0, 1, 2], out)


def diff():
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
    with tempfile.TemporaryDirectory() as d:
        def g(*a):
            r = subprocess.run(["git", "-C", d, "-c", "user.name=Claude", "-c", "user.email=noreply@anthropic.com", *a], capture_output=True, text=True, env=env)
            if r.returncode:      # say why: the bare exit code hid it
                raise RuntimeError(f"git {a[0]}: {r.stderr.strip()[:300]}")

        def put(rel, text):
            p = os.path.join(d, *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(text)
        secret = "618293570"
        g("init", "-q", "-b", "base")
        put("docs/old.md", "call 410-867-" + "5309\n")
        g("add", "-A"); g("commit", "-qm", "a")
        g("checkout", "-qb", "work")
        put("docs/old.md", "call 410-867-" + "5309\nnothing new\n")
        put("docs/new.md", "fine\nMFFUEVBLDR" + secret + "\n")
        g("add", "-A"); g("commit", "-qm", "b")
        root, BP.ROOT = BP.ROOT, d
        buf = io.StringIO()
        try:
            rep = BP.scan("work", "base")
            with contextlib.redirect_stdout(buf):
                rc = BP.main(["--base", "base", "work"])
        finally:
            BP.ROOT = root
        got = [(f["file"], f["line"], f["kind"]) for f in rep["findings"]]
        check("d1. only the new line is read, with its file and line", got == [("docs/new.md", 2, "broker account id")], got)
        check("d2. it stops (exit 1) and never prints the value", rc == 1 and secret not in buf.getvalue() and "docs/new.md:2" in buf.getvalue())


def main() -> int:
    leads()
    namesakes()
    owner()
    own_money()
    branch()
    ages()
    media()
    graph()
    diff()
    bad = RES.count(False)
    print(f"\n{len(RES) - bad}/{len(RES)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
