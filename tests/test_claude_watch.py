"""CLAUDE WATCH (tools/claude_watch.py, w8-watch 2026-12-03): the dashboard's Updates spot. Offline on the truth fixtures
(tests/fixtures/truth: the PC post + the published feeds of 2026-11-20 ~10:20 ET). ~2 s, no network, no browser, no git push.
  a. this run's lines: PC age, every account in $ (to pass / to payout + room), 7-day clock, site-file problems, a summary on top
  b. merge with the last file: same k replaced, a gone warn/bad leaves "Fixed: ...", a problem back again drops its Fixed line, <= 20
  c. privacy: no internal account ids / last-4 digits, no hidden bot, txt <= 120, src claude, only ok|info|warn|bad
  d. a silent PC / a stopped bot / no sources: plain bad / warn lines, never a crash
  e. --dry-run prints and writes nothing; push() touches ONLY nq/updates.json in a local Pages repo (a bare remote, no network)
    python -X utf8 -m tests.test_claude_watch
"""
from __future__ import annotations

import copy
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import claude_watch as W  # noqa: E402

FX = os.path.join(ROOT, "tests", "fixtures", "truth")
SITE = os.path.join(FX, "site")
POST = os.path.join(FX, "pc_post.json")
RES = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  -> {str(info)[:900]}"))


def run(now, post=POST, board=None):
    return W.collect(SITE, now, post, offline=True, board=board if board is not None else {"accounts": [], "open_notes": []})


def by_k(items):
    return {x["k"]: x for x in items}


def main():
    post = json.load(open(POST, encoding="utf-8"))
    now = post["reporter"]["t"] + 600
    F = run(now)
    cur = W.items(F)
    K = by_k(cur)
    # ------------------------------------------------------------------ a
    check("a. the summary line is first and counts the problems", cur[0]["k"] == "watch" and "to look at" in cur[0]["txt"]
          and cur[0]["lvl"] == "warn", cur[0])
    check("a. PC report 10 min old: fine (ok)", K.get("pc", {}).get("lvl") == "ok" and K["pc"]["txt"] == "PC report 10 min old: fine", K.get("pc"))
    check("a. 50K: $ to pass + room in whole dollars", K.get("acct:z50k", {}).get("txt") == "Zlarior 50K: $3,807 to pass, room $1,025",
          K.get("acct:z50k"))
    check("a. ATLAS funded: $949 to payout (the payout coach's number), room, today", K.get("acct:atlas", {}).get("txt")
          == "ATLAS 25K: $949 to payout, room $1,401, today +$514", K.get("acct:atlas"))
    check("a. 7-day clock: Zlarior 50K last day Nov 23 is a warn (3 days)", K.get("k7", {}).get("lvl") == "warn"
          and "Zlarior 50K last day Nov 23 (in 3 days)" in K["k7"]["txt"], K.get("k7"))
    check("a. the cloud's paper twin on home.json is one plain line (3 truth flags of the same account -> 1 text)",
          sum(1 for x in cur if "home.json shows Zlarior 50K at $49,900, the PC says $49,193" in x["txt"]) == 1,
          [x["txt"] for x in cur])
    check("a. worst first after the summary", [W.LEVELS.index(x["lvl"]) for x in cur[1:]] == sorted(W.LEVELS.index(x["lvl"]) for x in cur[1:]))
    Fs = {"now": now, "feed": {"problems": [
        {"level": "warn", "where": "edge.json", "what": "13.4 days old (allowed 1.2 days)"},
        {"level": "warn", "where": "trading/trades.json", "what": "2.1 h old (allowed 3.0 days)"},
        {"level": "warn", "where": "edge.json eh.a", "what": "ATLAS's edge light uses data to 2026-11-19 (13.9 days old): LEAD_WIRES nqdash3 F"},
        {"level": "warn", "where": "PC status post", "what": "Zlarior 25K #2 is not in the PC's report"},
        {"level": "warn", "where": "PC status post", "what": "Rapid EOD 25K #3 is not in the PC's report"}]}}
    fs = W._feed_items(Fs, now, covered=["Zlarior 25K #2"])
    txts = [x["txt"] for x in fs]
    check("a. stale site files are ONE line in plain words (oldest named)",
          "2 site files not refreshed: edge, trades (oldest 13.4 days)" in txts, txts)
    check("a. no internal jargon (LEAD_WIRES) and dates in owner words", "ATLAS edge light on the site uses old data (to Nov 19)" in txts
          and not any("LEAD_WIRES" in t for t in txts), txts)
    check("a. an account the Board shows with PC numbers is not called missing; an unknown one is",
          "Rapid EOD 25K #3: not in the PC's report yet" in txts and not any(t.startswith("Zlarior 25K #2") for t in txts), txts)
    # 7-day clocks all OK: a fresh fill on every account
    p2 = copy.deepcopy(post)
    for a in p2["mf"]["a"]:
        a["lt"] = "2026-11-20"
    with tempfile.TemporaryDirectory() as td:
        pf = os.path.join(td, "post.json")
        json.dump(p2, open(pf, "w", encoding="utf-8"))
        k7 = by_k(W.items(run(now, pf))).get("k7", {})
    check("a. 7-day clocks: all OK, next <day> (ok)", k7.get("lvl") == "ok" and re.fullmatch(r"7-day clocks: all OK, next Nov \d+", k7.get("txt", "")), k7)
    # ------------------------------------------------------------------ b
    doc1 = W.merge({}, cur, now)
    check("b. a fresh file: v 1, t, items newest first, <= 20", doc1["v"] == 1 and doc1["t"] == int(now) and 0 < len(doc1["items"]) <= 20, doc1)
    # an hour later: the 50K mismatch is gone, the PC is late
    later = now + 3600
    F2 = copy.deepcopy(F)
    F2["now"] = later
    F2["feed"]["problems"] = [p for p in F2["feed"]["problems"] if "home.json" not in str(p.get("where"))]
    cur2 = W.items(F2)
    doc2 = W.merge(doc1, cur2, later)
    K2 = by_k(doc2["items"])
    fixed = [x for x in doc2["items"] if x["k"].startswith("fixed:feed:home.json")]
    check("b. a gone problem leaves one ok 'Fixed: ...' line", len(fixed) >= 1 and all(x["lvl"] == "ok" and x["txt"].startswith("Fixed: ") for x in fixed),
          [x for x in doc2["items"]])
    check("b. the PC line is replaced (one 'pc' item, now late = warn/bad)", sum(1 for x in doc2["items"] if x["k"] == "pc") == 1
          and K2["pc"]["lvl"] in ("warn", "bad") and "late" in K2["pc"]["txt"], K2.get("pc"))
    check("b. one summary line only", sum(1 for x in doc2["items"] if x["k"] == "watch") == 1)
    # the next run: PC fine again -> 'Fixed: PC report ...'; the 50K mismatch comes back -> its Fixed line goes
    cur3 = W.items(run(now))                                  # a new PC report (10 min old again)
    for x in cur3:
        x["t"] = int(later + 60)
    doc3 = W.merge(doc2, cur3, later + 60)
    K3 = by_k(doc3["items"])
    check("b. a warn that is ok again leaves 'Fixed: PC report ... late'", K3.get("fixed:pc", {}).get("txt", "").startswith("Fixed: PC report"),
          [x["k"] for x in doc3["items"]])
    check("b. a problem back again drops its Fixed line", not any(x["k"].startswith("fixed:feed:home.json accounts") for x in doc3["items"]),
          [x["k"] for x in doc3["items"]])
    big = {"items": [{"t": i, "lvl": "ok", "k": f"fixed:old{i}", "txt": f"Fixed: old {i}", "src": "claude"} for i in range(40)]}
    doc4 = W.merge(big, cur, now)
    check("b. capped at 20, the oldest history goes first", len(doc4["items"]) == 20 and doc4["items"][-1]["k"] != "fixed:old0"
          and any(x["k"] == "fixed:old39" for x in doc4["items"]), [x["k"] for x in doc4["items"]])
    # ------------------------------------------------------------------ c
    blob = json.dumps(doc3)
    l4s = [a.get("l4") for a in post["mf"]["a"] if a.get("l4")]
    check("c. no last-4 digits of any account in the file", not any(l4 in blob for l4 in l4s), [l for l in l4s if l in blob])
    check("c. no internal account ids (mffu50k_eval, b25k_2, atlas25f, [id=...])", not re.search(r"mffu50k_eval|b25k_\d|atlas25f|\[id=", blob),
          re.findall(r"mffu50k_eval|b25k_\d|atlas25f|\[id=[^\]]*\]", blob))
    check("c. every item: t, lvl in ok|info|warn|bad, k, txt <= 120, src claude", all(
        set(x) == {"t", "lvl", "k", "txt", "src"} and x["lvl"] in W.LEVELS and len(x["txt"]) <= 120 and x["src"] == "claude"
        for x in doc3["items"]), doc3["items"])
    hb = W.merge({}, [W._it("warn", "feed:x", "BLITZ 25K paper: room $300", now), W._it("info", "acct:x", "Rapid #2 MFFU 1234567 at $25,100", now)], now)
    hb_blob = json.dumps(hb).lower()
    check("c. a hidden bot never reaches the file", "blitz" not in hb_blob, hb)
    check("c. a long id in a line is cut, the $ stays", "1234567" not in hb_blob and "$25,100" in hb_blob, hb)
    check("c. clean() keeps years and money", W.clean("the 2026-11-20 trade (-$1,234.50)") == "the 2026-11-20 trade (-$1,234.50)",
          W.clean("the 2026-11-20 trade (-$1,234.50)"))
    # ------------------------------------------------------------------ d
    Fn = W.collect(SITE, now, None, offline=True, board={})
    cn = by_k(W.items(Fn))
    check("d. no PC post: a bad 'No PC report' line, no account lines", cn.get("pc", {}).get("lvl") == "bad" and "No PC report" in cn["pc"]["txt"]
          and not any(k.startswith("acct:") for k in cn), cn)
    Fb = W.collect(SITE, now, None, offline=True, board={"pc": {"t": now - 300}})
    check("d. no ntfy but a fresh heartbeat: PC fine via heartbeat", by_k(W.items(Fb)).get("pc", {}).get("lvl") == "ok", by_k(W.items(Fb)).get("pc"))
    p3 = copy.deepcopy(post)
    p3["pc"]["running"] = False
    with tempfile.TemporaryDirectory() as td:
        pf = os.path.join(td, "post.json")
        json.dump(p3, open(pf, "w", encoding="utf-8"))
        cs = by_k(W.items(run(now, pf)))
    check("d. a stopped bot: warn line, accounts show the last live balance", cs.get("pc", {}).get("lvl") == "warn" and "stopped" in cs["pc"]["txt"]
          and "last live balance" in cs.get("acct:z50k", {}).get("txt", ""), cs)
    Fe = {"now": now, "post": None, "truth": {}, "feed": {}, "board": {}, "k7": None, "errs": ["board: OSError"]}
    ce = W.items(Fe)
    check("d. a source that failed is an info line, not a crash", any(x["k"] == "err:board" and x["lvl"] == "info" for x in ce), ce)
    board = {"accounts": [{"key": "rapid1", "name": "Rapid EOD 25K", "stage": "eval", "balance": 25300.0, "to_pass": 1200.0, "room": 900.0,
                           "src": "PC live"}, {"key": "atlas", "name": "ATLAS 25K", "balance": 1.0, "src": "PC live"},
                          {"key": "rapid2", "name": "Rapid EOD 25K #2", "balance": None, "src": "PLAN"}],
             "open_notes": [{"id": "n1"}, {"id": "n2"}]}
    cb = by_k(W.items(run(now, board=board)))
    check("d. a board account the post lacks gets its own line; one the post has is not doubled; plan-only skipped",
          cb.get("acct:rapid1", {}).get("txt") == "Rapid EOD 25K: $1,200 to pass, room $900" and "acct:rapid2" not in cb
          and sum(1 for k in cb if "atlas" in k) == 1, list(cb))
    check("d. open owner notes: one info line", cb.get("notes", {}).get("txt") == "2 notes from you waiting for Claude", cb.get("notes"))
    # ------------------------------------------------------------------ e
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "updates.json")
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = W.main(["--dry-run", "--offline", "--site", SITE, "--feed", POST, "--out", out, "--pages", os.path.join(td, "nopages")])
        check("e. --dry-run prints the items and writes nothing", rc == 0 and "[" in buf.getvalue() and "PC report" in buf.getvalue()
              and not os.path.exists(out), buf.getvalue()[:400])
        with redirect_stdout(io.StringIO()):
            rc = W.main(["--offline", "--site", SITE, "--feed", POST, "--out", out, "--pages", os.path.join(td, "nopages")])
        d = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else {}
        check("e. a normal run writes {v:1, t, items}", rc == 0 and d.get("v") == 1 and d.get("items"), d)
        # push into a local Pages repo with a bare remote
        bare, pages = os.path.join(td, "remote.git"), os.path.join(td, "pages")
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
               "GIT_COMMITTER_EMAIL": "t@example.invalid"}
        sh = lambda *a, cwd=td: subprocess.run(list(a), cwd=cwd, env=env, capture_output=True, text=True)  # noqa: E731
        sh("git", "init", "-q", "--bare", bare)
        sh("git", "clone", "-q", bare, pages)
        os.makedirs(os.path.join(pages, "nq"))
        open(os.path.join(pages, "index.html"), "w").write("home")
        sh("git", "add", "-A", cwd=pages)
        sh("git", "commit", "-q", "-m", "init", cwd=pages)
        sh("git", "push", "-q", "origin", "HEAD", cwd=pages)
        open(os.path.join(pages, "index.html"), "w").write("someone's unrelated local edit")
        old = dict(os.environ)
        os.environ.update(env)
        try:
            r1 = W.push(doc1, pages)
            r2 = W.push(doc1, pages)
        finally:
            os.environ.clear()
            os.environ.update(old)
        files = sh("git", "show", "--name-only", "--format=", "HEAD", cwd=pages).stdout.split()
        remote_head = sh("git", "--git-dir", bare, "log", "--oneline", "-1").stdout
        check("e. push commits ONLY nq/updates.json and pushes it", r1 == "pushed nq/updates.json" and files == ["nq/updates.json"]
              and "claude watch" in remote_head, (r1, files, remote_head))
        check("e. the unrelated local edit is left alone (not committed)", "index.html" in sh("git", "status", "--porcelain", cwd=pages).stdout)
        check("e. an unchanged file is not pushed again", r2.startswith("Pages copy unchanged"), r2)
        check("e. no Pages checkout: plain 'not pushed', no crash", "not pushed" in W.push(doc1, os.path.join(td, "nope")))
    n = len(RES)
    print(f"\n{sum(RES)}/{n} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
