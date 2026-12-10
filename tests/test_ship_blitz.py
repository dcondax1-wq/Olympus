"""tools/ship.py site data + hidden bots (night-shipfix 2026-12-10). The old order deadlocked every ship since 2026-12-03: the
builders write BLITZ into their archives (scrubbed at publish), `hide_public --check` stripped it, the builder's --check then called
the stripped file stale, and round again; the nightly jobs lost 6 commits. ship.site_data_sync is now REBUILD -> HIDE -> CHECK ONCE,
judged on the hidden form (what the public site gets). Temp git repos + fake builders + the REAL hide_public / site_privacy; no push.

  a. the old order, replayed on a temp repo with the real hide_public: never ships (stale / hidden / stale / ...): the bug.
  b. the new order from the repo's state today (raw archives committed): one data commit, then nothing: converges.
  c. from the stuck nightly state (everything committed hidden): one commit, then nothing.
  d. real data change: rebuilt + committed once, then nothing.
  e. after ship, the PUBLIC copies (the real site_privacy.scrub, the public build's last step) carry no BLITZ text; hand-made files
     and non-owned builder files carry none in the repo either (as before). agency/ untouched.
  f. a privacy pass that would leak (broken scrub) stops the ship: nothing committed, nothing pushed.
  g. the real tools/web_public: every published copy is BLITZ-free (site_privacy.scrub on a temp copy) and nothing outside the
     owner-approved builder archives / page examples names it: BLITZ stays hidden on the public site exactly as today.
  h. main(): data gate before smoke and push; the old looping `hide_public --check` step is gone.

    python -X utf8 -m tests.test_ship_blitz
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ship as S  # noqa: E402
from tests import test_no_blitz_public as NB  # noqa: E402
from tools import hide_public as HP  # noqa: E402
from tools import site_privacy as SP  # noqa: E402

HIDE = ("blitz",)
RES: list = []
A_OUT, B_OUT = "tools/web_public/pillars/pillars-data.json", "tools/web_public/cities/lab-data.json"   # owned / not owned
BUILDERS = (("tools/fake_a.py", A_OUT), ("tools/fake_b.py", B_OUT))
FAKE = '''import json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(R, %r)
src = json.load(open(os.path.join(R, "src.json")))
doc = {"v": src["v"], "pillars": [{"id": "lit", "name": "LIT"}, {"id": "blitz", "name": "BLITZ", "status": "OFF"},
       {"id": "atlas", "name": "ATLAS"}], "note": "LIT, ATLAS, BLITZ", "acctc": {"pnl": 1}}
text = json.dumps(doc, separators=(",", ":"), ensure_ascii=False, sort_keys=True)
if "--check" in sys.argv:
    sys.exit(0 if os.path.exists(OUT) and open(OUT, encoding="utf-8").read().strip() == text else 1)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(text)
'''


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:300]}"))


def git(root, *a):
    return subprocess.run(["git", *a], cwd=root, capture_output=True, text=True, check=True).stdout


def write(root, rel, obj):
    p = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(obj if isinstance(obj, str) else json.dumps(obj, indent=1))


def world(hidden_all=False) -> str:
    """a temp repo shaped like Olympus today: raw builder archives committed, a hand-made file and a page example naming BLITZ"""
    t = tempfile.mkdtemp(prefix="shipblitz_")
    git(t, "init", "-q")
    git(t, "config", "user.email", "t@example.invalid")
    git(t, "config", "user.name", "t")
    write(t, "src.json", {"v": 1})
    for tool, out in BUILDERS:
        write(t, tool, FAKE % out)
        subprocess.run([sys.executable, tool], cwd=t, check=True)
    write(t, "tools/web_public/notes/hand.json", {"title": "Bots", "rows": [{"bot": "lit"}, {"bot": "blitz"}], "t": "BLITZ is paper"})
    write(t, "tools/web_public/demo/fixture.json", {"bots": [{"id": "lit"}, {"id": "blitz"}]})
    write(t, "tools/web_public/agency/leads.json", {"shops": ["Pizza Blitz"]})
    if hidden_all:                         # what a stuck nightly run left: hide_public's rewrite committed
        site = os.path.join(t, "tools", "web_public")
        for p, rel in HP.files(site):
            HP.clean_file(p, rel, HIDE)
    git(t, "add", "-A")
    git(t, "commit", "-q", "-m", "base")
    return t


def head(t):
    return git(t, "rev-parse", "HEAD").strip()


def clean(t):
    return not git(t, "status", "--porcelain").strip()


def old_round(t) -> str:
    """tools/ship.py lines 120-127 before night-shipfix, on the temp repo (hide_public's own functions on its site)"""
    for tool, _out in BUILDERS:
        if subprocess.run([sys.executable, tool, "--check"], cwd=t).returncode != 0:
            subprocess.run([sys.executable, tool], cwd=t)
            return "STOP stale"
    site = os.path.join(t, "tools", "web_public")
    if HP.leaks(site, HIDE):
        for p, rel in HP.files(site):
            HP.clean_file(p, rel, HIDE)
        return "STOP hidden"
    return "PUSH"


def sync(t):
    return S.site_data_sync(root=t, builders=BUILDERS, hide=HIDE)


def public_leaks(site) -> list:
    """publish a temp copy through the real public privacy pass; -> BLITZ text left in any public data file"""
    pub = tempfile.mkdtemp(prefix="shipblitz_pub_")
    try:
        out = []
        for p, rel in SP.iter_files(site):
            if rel.endswith((".json", ".webmanifest")):
                d = os.path.join(pub, *rel.split("/"))
                os.makedirs(os.path.dirname(d), exist_ok=True)
                shutil.copyfile(p, d)
        SP.scrub(pub)
        for p, rel in HP.files(pub):
            try:
                doc = json.load(open(p, encoding="utf-8"))
            except ValueError:
                continue
            out += [f"{rel}:{x}" for x in NB.leaks_in(doc)]
        return out
    finally:
        shutil.rmtree(pub, ignore_errors=True)


def main() -> int:
    os.environ["LE_SCRUB_CACHE"] = "0"
    made = []
    try:
        t = world(); made.append(t)
        seq = []
        for _ in range(6):
            r = old_round(t)
            seq.append(r)
            if r == "PUSH":
                break
            git(t, "add", "-A")
            git(t, "commit", "-q", "-m", r)
        check("a. old order (builder --check, then hide_public --check): 6 ship+commit rounds, never pushes (the deadlock)",
              "PUSH" not in seq and seq.count("STOP stale") >= 2 and seq.count("STOP hidden") >= 2, seq)

        t = world(); made.append(t)
        h0 = head(t)
        d1 = sync(t)
        h1 = head(t)
        d2 = sync(t)
        check("b. new order from today's repo state: ship 1 = one data commit (the non-owned builder file + the hand-made file)",
              h1 != h0 and sorted(d1) == sorted([B_OUT, "tools/web_public/notes/hand.json"]) and clean(t), (d1, git(t, "status", "--porcelain")))
        check("b. ship 2: nothing rebuilt, nothing committed, tree clean (converges, no loop)", d2 == [] and head(t) == h1 and clean(t), (d2,))
        site = os.path.join(t, "tools", "web_public")
        a_doc = json.load(open(os.path.join(t, *A_OUT.split("/"))))
        check("e. repo after ship: hand-made + non-owned builder files name no BLITZ; the owned archive keeps its raw rows (scrubbed at publish)",
              not NB.leaks_in(json.load(open(os.path.join(t, *B_OUT.split("/")))))
              and not NB.leaks_in(json.load(open(os.path.join(site, "notes", "hand.json"))))
              and [p["id"] for p in a_doc["pillars"]] == ["lit", "blitz", "atlas"], a_doc)
        pl = public_leaks(site)
        check("e. PUBLIC copies after ship (real site_privacy.scrub): no BLITZ text in any data file", not pl, pl[:5])
        check("e. agency/ (business leads) untouched", json.load(open(os.path.join(site, "agency", "leads.json"))) == {"shops": ["Pizza Blitz"]})

        write(t, "src.json", {"v": 2})
        git(t, "commit", "-qam", "new research")
        h2 = head(t)
        d3 = sync(t)
        d4 = sync(t)
        a_now = json.load(open(os.path.join(t, *A_OUT.split("/"))))
        check("d. real data change: both builders rebuilt + committed once, then nothing",
              head(t) != h2 and sorted(d3) == sorted([A_OUT, B_OUT]) and d4 == [] and a_now["v"] == 2 and clean(t), (d3, d4))

        t = world(hidden_all=True); made.append(t)
        h0 = head(t)
        d1 = sync(t)
        h1 = head(t)
        d2 = sync(t)
        check("c. from the stuck nightly state (all hidden): one commit (owned archive back to raw), then nothing",
              d1 == [A_OUT] and h1 != h0 and d2 == [] and head(t) == h1 and clean(t), (d1, d2))
        check("c. ... and its public copies still carry no BLITZ", not public_leaks(os.path.join(t, "tools", "web_public")))

        t = world(); made.append(t)
        h0 = head(t)
        real = SP.hide_bots_doc
        SP.hide_bots_doc = lambda rel, doc, hide=None: doc          # a privacy pass that would leak
        try:
            sync(t)
            stopped = ""
        except SystemExit as ex:
            stopped = str(ex)
        finally:
            SP.hide_bots_doc = real
        check("f. a leaking privacy pass stops the ship (nothing committed, nothing pushed)",
              "public build would still show" in stopped and head(t) == h0, stopped)

        site = os.path.join(ROOT, "tools", "web_public")
        fix, unsafe = S.privacy_check(site, HIDE)
        check("g. real tools/web_public: every published copy hides BLITZ; nothing outside the approved archives / page examples names it",
              not fix and not unsafe, (fix[:6], unsafe[:6]))
        pl = public_leaks(site)
        check("g. real tools/web_public through the real site_privacy.scrub: no BLITZ text in any public data file", not pl, pl[:5])

        src = open(os.path.join(ROOT, "tools", "ship.py"), encoding="utf-8").read()
        body = src[src.index("def main("):]
        check("h. main(): data gate before smoke and push; the old `hide_public --check` loop step is gone",
              body.index("site_data_sync()") < body.index("tests/smoke.py") < body.index("push(rem")
              and '"tools/hide_public.py", "--check"' not in src, "")
    finally:
        for t in made:
            shutil.rmtree(t, ignore_errors=True)
    print(f"\ntest_ship_blitz: {sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
