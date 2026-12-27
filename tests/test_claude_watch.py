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
W.TC.HUBS = []      # the frozen site is of 2026-11-20, before the data hubs: its missing hub files are no problem of that day (part a2 checks them)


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
    W.TC.HUBS = ["nq/hubs/index.json"]
    miss = [x for x in W.items(run(now)) if "nq/hubs/index.json did not load" in x["txt"]]
    W.TC.HUBS = []
    check("a2. a data hub file missing on the site = one bad line", len(miss) == 1 and miss[0]["lvl"] == "bad", miss)
    check("a. PC report 10 min old: fine (ok)", K.get("pc", {}).get("lvl") == "ok" and K["pc"]["txt"] == "PC report 10 min old: fine", K.get("pc"))
    Fv = dict(F, post=dict(F["post"], pc_verdict={"code": "DOWN", "label": "BOT DOWN", "level": "bad"}, pc=dict(F["post"].get("pc") or {}, position=False)))
    pv = W._pc_item(Fv, now)
    check("a. the PC's own BOT DOWN verdict on a fresh report = a bad line with the fix (12-03 18:34 ET: fresh post said 'fine')",
          pv["lvl"] == "bad" and "BOT DOWN" in pv["txt"] and "flat" in pv["txt"] and "GO_LIVE_EVAL" in pv["txt"], pv)
    Ff = dict(F, post=dict(F["post"], pc_verdict={"code": "FEED", "label": "FEED STALE", "level": "bad"}, pc=dict(F["post"].get("pc") or {}, position=False)))
    pf = W._pc_item(Ff, now)
    check("a. first FEED STALE while flat = warn (12-09: 5-min night gaps clear by themselves)", pf["lvl"] == "warn" and "LE_BarFeed" in pf["txt"], pf)
    for rs in ("FEED STALE: no fresh NinjaTrader bars (last 1-minute bar 25 h old), no new entries. Re-add LE_BarFeed on the MNQ 5-minute chart.",
               "NinjaTrader is not running on the PC: open it and log in."):
        ph = W._pc_item(dict(Ff, post=dict(Ff["post"], pc_verdict=dict(Ff["post"]["pc_verdict"], reason=rs))), now)
        check(f"a. first FEED STALE but '{'bars 25 h old' if 'h old' in rs else 'NinjaTrader not running'}' = bad at once, never 'a few min late' "
              "(12-16 20:16 ET: bars 25 h old read as a few min late while the bot could not enter)",
              ph["lvl"] == "bad" and "few min" not in ph["txt"] and "LE_BarFeed" in ph["txt"], ph)
    pf2 = W._pc_item(dict(Ff, feed_seen_before=True), now)
    check("a. FEED STALE seen at the last check too = bad, pointing at NinjaTrader (not a bot restart)", pf2["lvl"] == "bad" and "FEED STALE" in pf2["txt"] and "LE_BarFeed" in pf2["txt"] and "GO_LIVE" not in pf2["txt"], pf2)
    check("a. the warn just shown counts as seen next check (12-10: phrase must match)", W._feed_seen({"items": [pf]}) is True, pf)
    check("a. a calm last check is not seen", W._feed_seen({"items": [{"k": "pc", "lvl": "ok", "txt": "PC trading"}]}) is False)
    with tempfile.TemporaryDirectory() as td:      # 12-10: FEED STALE at 05:30 + 06:30 ET, TRADING at 05:45 / 06:00 / 06:16 between
        from tools import feed_archive as FA
        t0 = 1796898606.0

        def _fp(t, lvl):
            return {"id": str(int(t)), "kind": "le-live", "time": int(t), "msg": {"pc_verdict": {"level": lvl}}}
        with open(FA.day_path(td, FA.day_of(t0)), "wb") as fh:
            fh.write(FA.encode([_fp(t0, "bad"), _fp(t0 + 909, "good"), _fp(t0 + 3600, "bad")]))
        check("a. a TRADING post since the last check = the feed recovered (no red on a working feed)",
              W._feed_recovered(td, t0 + 60, t0 + 3700) is True)
        check("a. only stale posts since the last check = not recovered (2nd sight still goes red)",
              W._feed_recovered(td, t0 + 1000, t0 + 3700) is False)
        check("a. no archive folder = old rule", W._feed_recovered(None, t0, t0 + 3700) is False
              and W._feed_recovered(os.path.join(td, "none"), t0, t0 + 3700) is False)
    def _fv(reason, pos=False):
        return dict(Ff, feed_seen_before=True, post=dict(Ff["post"], pc_verdict=dict(Ff["post"]["pc_verdict"], reason=reason),
                                                          pc=dict(Ff["post"]["pc"], position=pos)))
    pa = W._pc_item(_fv("FEED STALE: no fresh NinjaTrader bars (last 1-minute bar 5 min old), no new entries."), now)
    check("a. 2nd FEED STALE in a row but the last bar only 5 min old = warn (12-10: bars still arriving, ~1 min late)",
          pa["lvl"] == "warn" and "5 min old" in pa["txt"] and len(pa["txt"]) <= 120 and W._feed_seen({"items": [pa]}), pa)
    pd = W._pc_item(_fv("FEED STALE: no fresh NinjaTrader bars (last 1-minute bar 22 min old), no new entries."), now)
    check("a. 2nd FEED STALE with the last bar 22 min old = bad (the feed really stopped)", pd["lvl"] == "bad" and "LE_BarFeed" in pd["txt"], pd)
    pt = W._pc_item(_fv("FEED STALE: no fresh NinjaTrader bars (last 1-minute bar 5 min old)", pos=True), now)
    check("a. late bars IN a trade = bad at once", pt["lvl"] == "bad", pt)
    Fo = dict(Ff, post=dict(Ff["post"], pc=dict(Ff["post"]["pc"], position=True)))
    check("a. FEED STALE in a trade = bad at once", W._pc_item(Fo, now)["lvl"] == "bad", W._pc_item(Fo, now))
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
    big = {"items": [{"t": int(now) - 3600 + i, "lvl": "ok", "k": f"fixed:old{i}", "txt": f"Fixed: old {i}", "src": "claude"} for i in range(40)]}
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
    check("d. no PC post: a bad 'No PC report' line, no account lines", cn.get("pc", {}).get("lvl") == "bad" and "o PC report" in cn["pc"]["txt"]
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
    redteam(post, now, POST)
    keepalive_and_slots()
    landed()
    power_events()
    readiness_line()
    pc_last()
    k7_silent()
    rules_cloud()
    n = len(RES)
    print(f"\n{sum(RES)}/{n} passed")
    return 0 if all(RES) else 1


def redteam(post, now, post_path):
    """f. red team 2026-12-03 (branch w8-watch-rt): crashes on odd input, false "Fixed" lines, ntfy down vs PC off, low room on
    Board-only accounts, privacy with real ids in the source text, push pacing / author / recovery, gh_publish keeps the newer file."""
    import shutil
    # crashes: a list / text post, text where numbers belong
    for junk in ([1, 2], "x"):
        with tempfile.TemporaryDirectory() as td:
            pf = os.path.join(td, "post.json")
            json.dump(junk, open(pf, "w", encoding="utf-8"))
            try:
                cj = by_k(W.items(run(now, pf)))
                ok = cj.get("pc", {}).get("lvl") in ("warn", "bad")
            except Exception as e:  # noqa: BLE001
                ok, cj = False, repr(e)
        check(f"f. a {type(junk).__name__} PC post is a plain PC line, not a crash", ok, cj)
    Fj = {"now": now, "post": None, "truth": {"z50k": {"balance": "1", "room": "5", "today": "x"}}, "feed": {"problems": ["s", {"what": None, "where": 5}]},
          "board": {"accounts": "x"}, "k7": {"a": [{"hard": "2026-12-09", "lvl": "warn", "left": "3"}, {"hard": 7, "lvl": "bad", "left": None}]}, "errs": []}
    try:
        cj = W.items(Fj)
        ok = cj[0]["k"] == "watch" and any(x["k"].startswith("err:") for x in cj) and "acct:" in Fj["unknown"] and "k7" in Fj["unknown"]
    except Exception as e:  # noqa: BLE001
        ok, cj = False, repr(e)
    check("f. text where numbers belong (accounts, 7-day clocks): an info line, the run goes on", ok, cj)
    # false Fixed: the 7-day clock warning must not turn green when the PC report goes missing
    cur = W.items(run(now))
    d1 = W.merge({}, cur, now)
    Fn = W.collect(SITE, now + 900, None, offline=True, board={})
    cn = W.items(Fn)
    d2 = W.merge(d1, cn, now + 900, Fn["unknown"])
    K = by_k(d2["items"])
    check("f. no PC report: the 7-day clock warning stays (no green 'Fixed: 7-day clock')", K.get("k7", {}).get("lvl") == "warn"
          and "fixed:k7" not in K and "Rapid" not in str(K.get("fixed:feed:PC status post|Rapid EOD K is not in the PC's report", "")), list(K))
    check("f. ... and the summary counts it", re.search(r"(\d+) things to look at", K["watch"]["txt"]) and
          int(re.search(r"(\d+) things", K["watch"]["txt"]).group(1)) == sum(1 for x in d2["items"] if x["lvl"] in ("warn", "bad")
                                                                               and x["k"] != "watch" and not x["k"].startswith("fixed:")), K["watch"])
    d3 = W.merge(d1, cn, now + 900)                                       # the old behaviour, for the record (no unknown passed)
    check("f. (without the unknown list the old code said 'Fixed: 7-day clock')", "fixed:k7" in by_k(d3["items"]), [x["k"] for x in d3["items"]])
    p3 = copy.deepcopy(post)
    p3["pc"]["running"] = False
    lowroom = [dict(x) for x in cur]
    for x in lowroom:
        if x["k"] == "acct:z50k":
            x.update(lvl="warn", txt="Zlarior 50K: $3,807 to pass, room $300 (low room: careful)")
    with tempfile.TemporaryDirectory() as td:
        pf = os.path.join(td, "post.json")
        json.dump(p3, open(pf, "w", encoding="utf-8"))
        Fs = run(now + 900, pf)
        ds = W.merge(W.merge({}, lowroom, now), W.items(Fs), now + 900, Fs["unknown"])
    check("f. bot stopped (last live balances): a low-room warning stays, no 'Fixed'", by_k(ds["items"]).get("acct:z50k", {}).get("lvl") == "warn"
          and "fixed:acct:z50k" not in by_k(ds["items"]), [(x["k"], x["lvl"]) for x in ds["items"]])
    # Fixed lines leave after a day
    old = {"items": [{"t": int(now) - 2 * 86400, "lvl": "ok", "k": "fixed:x", "txt": "Fixed: x", "src": "claude"},
                     {"t": int(now) - 3600, "lvl": "ok", "k": "fixed:y", "txt": "Fixed: y", "src": "claude"}]}
    dk = by_k(W.merge(old, cur, now)["items"])
    check("f. a Fixed line leaves after 24 h, a fresh one stays", "fixed:x" not in dk and "fixed:y" in dk, list(dk))
    # ntfy down is not "the PC is off"
    Fw = {"now": now, "post": None, "why": "URLError", "truth": {}, "feed": {}, "board": {}, "k7": None, "errs": []}
    pw = by_k(W.items(Fw)).get("pc", {})
    check("f. Claude's ntfy read failed: a warn 'could not read', not a bad 'is the PC on?'", pw.get("lvl") == "warn" and "could not read" in pw.get("txt", ""), pw)
    Fo = {"now": now, "post": None, "why": "no status post in the last 70 minutes", "truth": {}, "feed": {}, "board": {}, "k7": None, "errs": []}
    check("f. no post in 70 min: still the bad line", by_k(W.items(Fo)).get("pc", {}).get("lvl") == "bad")
    # Board-only accounts: low room is a warning
    board = {"accounts": [{"key": "rapid9", "name": "Rapid EOD 25K #9", "stage": "eval", "balance": 24300.0, "to_pass": 2200.0, "room": 150.0, "src": "PC live"},
                          {"key": "rapid8", "name": "Rapid EOD 25K #8", "stage": "eval", "balance": 24300.0, "to_pass": 2200.0, "room": 60.0, "src": "PC live"}]}
    cb = by_k(W.items(run(now, board=board)))
    check("f. a Board-only account with $150 of $1,000 room is a warn, $60 is bad", cb.get("acct:rapid", {}).get("lvl") in ("warn", "bad")
          and {cb[k]["lvl"] for k in cb if k.startswith("acct:rapid") and k != "acct:rapid"} | {cb.get("acct:rapid", {}).get("lvl")} >= {"warn"}
          or sorted(x["lvl"] for x in cb.values() if "Rapid EOD 25K #" in x["txt"] and "room" in x["txt"]) == ["bad", "warn"],
          [(k, v["lvl"], v["txt"]) for k, v in cb.items()])
    # privacy with REAL ids / last-4 in the source text (the fixture never put one in a line, so the old check could not fail)
    l4 = [a.get("l4") for a in post["mf"]["a"] if a.get("l4")]
    Fp = {"now": now, "post": None, "truth": {}, "board": {}, "k7": None, "errs": [], "feed": {"problems": [
        {"level": "warn", "where": "accounts.json b25k_2", "what": f"mffu50k_eval [id=x:abc-1] l4 {l4[0]} at MFFUEVBLD25K1234567 differs"},
        {"level": "bad", "where": "PC status post", "what": f"atlas25f acct_b ...{l4[1]} is odd"}]}}
    blob = json.dumps(W.merge({}, W.items(Fp), now))
    check("f. ids / last-4 / broker numbers in a source line never reach the file (k and txt)",
          not re.search(r"mffu50k_eval|b25k_\d|atlas25f|acct_b|\[id=|1234567|" + "|".join(l4), blob), blob[:900])
    # push pacing
    base = W.merge({}, cur, now)
    later = W.merge(base, W.items(run(now + 600)), now + 600)
    check("f. same problems, only ages / check time moved: not pushed", W.should_push(later, base, now + 600)[0] is False,
          W.should_push(later, base, now + 600))
    check("f. 3 h later: heartbeat push", W.should_push(later, base, now + 3 * 3600 + 1)[0] is True)
    chg = copy.deepcopy(later)
    chg["items"].append({"t": int(now), "lvl": "warn", "k": "feed:new", "txt": "new problem", "src": "claude"})
    check("f. a new problem line: pushed", W.should_push(chg, base, now + 600) == (True, "a problem line changed"))
    check("f. 12 pushes today: a warn waits", W.should_push(chg, base, now + 600, 12)[0] is False)
    check("f. 12 pushes today: the 3-hour heartbeat still goes (never frozen all afternoon)", W.should_push(chg, base, now + 3 * 3600 + 1, 12) == (True, "heartbeat"))
    badd = copy.deepcopy(later)
    badd["items"].append({"t": int(now), "lvl": "bad", "k": "k7", "txt": "7-day clock: TODAY", "src": "claude"})
    check("f. a NEW bad line goes even past the daily cap", W.should_push(badd, base, now + 600, 40) == (True, "a new bad line"))
    cleared = {**badd, "items": [x for x in badd["items"] if x.get("lvl") != "bad"]}
    check("f. a bad line that CLEARED goes even past the daily cap (no stale BOT DOWN on the phone)",
          W.should_push(cleared, badd, now + 600, 40) == (True, "a bad line cleared"), W.should_push(cleared, badd, now + 600, 40))
    check("f. the same bad line still there: no repeat push past the cap", W.should_push(badd, badd, now + 600, 40)[0] is False)
    # 12-19: the fresh-session watch tells the owner only NEW bad lines (it has no memory but the pushed copy)
    check("f. new_bad: a bad line the pushed copy lacks is new", W.new_bad(badd, base) == ["7-day clock: TODAY"], W.new_bad(badd, base))
    check("f. new_bad: the same bad line already pushed is not new", W.new_bad(badd, badd) == [], W.new_bad(badd, badd))
    fx = {**later, "items": later["items"] + [{"t": int(now), "lvl": "bad", "k": "fixed:k7", "txt": "Fixed: x", "src": "claude"}]}
    check("f. new_bad: a 'Fixed:' line and a missing/garbage pushed copy never crash or count",
          W.new_bad(fx, later) == [] and W.new_bad(badd, None) == ["7-day clock: TODAY"] and W.new_bad({}, "x") == [])
    # push: author, recovery after the site moved on between pull and push
    with tempfile.TemporaryDirectory() as td:
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
               "GIT_COMMITTER_EMAIL": "t@example.invalid"}
        sh = lambda *a, cwd=td: subprocess.run(list(a), cwd=cwd, env=env, capture_output=True, text=True)  # noqa: E731
        bare, pages, other = (os.path.join(td, x) for x in ("remote.git", "pages", "other"))
        sh("git", "init", "-q", "--bare", "-b", "main", bare)
        sh("git", "clone", "-q", bare, pages)
        open(os.path.join(pages, "index.html"), "w").write("home")
        sh("git", "add", "-A", cwd=pages)
        sh("git", "commit", "-q", "-m", "init", cwd=pages)
        sh("git", "push", "-q", "origin", "HEAD", cwd=pages)
        sh("git", "clone", "-q", bare, other)
        moved = []

        def racing(repo, *args, check=True):
            if args[:1] == ("push",) and not moved:                  # gh_publish pushes between our pull and our push
                open(os.path.join(other, "site.txt"), "w").write("publish")
                sh("git", "add", "-A", cwd=other)
                sh("git", "commit", "-q", "-m", "Olympus phone site", cwd=other)
                sh("git", "push", "-q", "origin", "HEAD", cwd=other)
                moved.append(1)
            r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, timeout=120, env=env)
            if check and r.returncode != 0:
                raise RuntimeError(r.stderr)
            return r
        try:
            r1 = W.push(base, pages, run=racing, now=now)
        except Exception as e:  # noqa: BLE001
            r1 = repr(e)
        log = sh("git", "--git-dir", bare, "log", "--format=%an|%s", "-3").stdout
        check("f. the site moved on between pull and push: rebased and pushed", r1 == "pushed nq/updates.json" and "claude watch" in log
              and "Olympus phone site" in log, (r1, log))
        check("f. the watch commits as the site's own author (same as gh_publish)", log.startswith(W.GIT_NAME + "|claude watch"), log)
        r2 = W.push(later, pages, run=lambda repo, *a, check=True: subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, env=env), now=now + 600)
        check("f. the next run with nothing new: not pushed (no 48 commits a day)", r2.startswith("not pushed"), r2)
    # gh_publish keeps the newer Pages copy of nq/updates.json
    from tools import gh_publish as GP
    with tempfile.TemporaryDirectory() as td:
        out, repo = os.path.join(td, "out"), os.path.join(td, "repo")
        for d, t in ((out, 100), (repo, 200)):
            os.makedirs(os.path.join(d, "nq"))
            json.dump({"v": 1, "t": t, "items": []}, open(os.path.join(d, "nq", "updates.json"), "w"))
        n1 = GP.keep_newer(out, repo)
        t1 = json.load(open(os.path.join(out, "nq", "updates.json")))["t"]
        json.dump({"v": 1, "t": 300, "items": []}, open(os.path.join(out, "nq", "updates.json"), "w"))
        n2 = GP.keep_newer(out, repo)
        t2 = json.load(open(os.path.join(out, "nq", "updates.json")))["t"]
        os.makedirs(os.path.join(out, "cronos"))
        os.makedirs(os.path.join(repo, "cronos"))
        json.dump({"v": 1, "published": False, "tasks": None, "note": "No job log yet"}, open(os.path.join(out, "cronos", "status.json"), "w"))
        json.dump({"v": 1, "published": True, "t": 500, "tasks": {"fates": {"ok": True}}}, open(os.path.join(repo, "cronos", "status.json"), "w"))
        nc = GP.keep_newer(out, repo)
        check("f. gh_publish keeps the Pages copy's real CRONOS run log over a build's 'No job log yet' (2026-12-10)",
              nc == 1 and json.load(open(os.path.join(out, "cronos", "status.json"))).get("published") is True and "cronos/status.json" in GP.KEEP_NEWER, nc)
        shutil.rmtree(os.path.join(repo, "cronos"))
        shutil.rmtree(os.path.join(repo, "nq"))
        n3 = GP.keep_newer(out, repo)
    check("f. gh_publish keeps the Pages copy's newer Updates file, the build's newer one wins, no Pages copy is fine",
          (n1, t1, n2, t2, n3) == (1, 200, 0, 300, 0), (n1, t1, n2, t2, n3))


def keepalive_and_slots():
    """lead 12-07 (owner: "all of the health check shit, figure out and fix without me"): a 7-day clock keep-alive will handle
    is an info line; red only when keep-alive is off, missed its day, or MFFU's last day comes; an empty slot is never a warn."""
    import datetime as _dt
    et = W._et()
    t_mon = _dt.datetime(2026, 12, 7, 21, 0, tzinfo=et).timestamp()          # Mon 21:00 ET
    t_wed_late = _dt.datetime(2026, 12, 9, 16, 30, tzinfo=et).timestamp()    # Wed 16:30 ET, after the keep-alive's window
    row = {"id": "atlas", "nm": "ATLAS 25K funded", "lf": "2026-12-04", "base": "fill", "hard": "2026-12-11", "left": 3, "act": "2026-12-10",
           "on": True, "lvl": "warn"}
    empty = {"id": "rapid3", "nm": "Rapid EOD 50K", "base": "start", "hard": "2026-12-10", "left": 2, "act": "2026-12-09", "on": True, "lvl": "warn"}
    post = {"nt": {"a": [["9918", "atlas", "F", 0, 867, 0, None], ["9917", None, "F", 0, None, 0, None]]}}
    F = {"now": t_mon, "post": post, "k7": {"a": [row, empty]}}
    k = W._k7_item(F, t_mon)
    check("g. keep-alive ON with its day ahead: an info line saying when it trades (no warn for the owner)",
          k["lvl"] == "info" and "keep-alive ON: it trades 1 micro Dec 10" in k["txt"] and "(+" not in k["txt"], k)
    check("g. an empty slot (never traded, no NinjaTrader row) is left out of the clock and named once as nothing at risk",
          [r["id"] for r in W._empty_slots(F)] == ["rapid3"] and any(x["k"] in ("slot:empty", "slot:notbought") and x["lvl"] == "info" for x in W.items(
              {"now": t_mon, "post": post, "k7": {"a": [row, empty]}, "truth": {}, "feed": {}, "board": {}, "errs": []})), W._empty_slots(F))
    k2 = W._k7_item({"now": t_wed_late, "post": post, "k7": {"a": [dict(row, act="2026-12-09", left=2)]}}, t_wed_late)
    check("g. keep-alive ON but its day passed with no fill: a bad line that says it did not fill", k2["lvl"] == "bad"
          and "keep-alive did not fill on Dec 9" in k2["txt"], k2)
    k3 = W._k7_item({"now": t_mon, "post": post, "k7": {"a": [dict(row, left=0, act="2026-12-08", lvl="bad")]}}, t_mon)
    check("g. MFFU's last day is red even with keep-alive ON", k3["lvl"] == "bad" and "(TODAY)" in k3["txt"], k3)
    k4 = W._k7_item({"now": t_mon, "post": post, "k7": {"a": [dict(row, on=False)]}}, t_mon)
    check("g. keep-alive OFF: the warn stays, with the one-trade fix", k4["lvl"] == "warn" and "keep-alive OFF" in k4["txt"], k4)
    k5 = W._k7_item({"now": t_mon, "post": {}, "k7": {"a": [row, empty]}}, t_mon)
    check("g. no NinjaTrader block: nothing is called empty (both clocks counted)", "(+1 more)" in k5["txt"], k5)


def landed():
    """lead 2026-12-10: the nightly fresh-session jobs (Nightly learning, hub keeper) failed to ship for ~13 nights and nothing noticed.
    A [bad] line when their output did not land: no "Nightly learning" commit on pc in 30 weekday hours, hub scores older than 30,
    CRONOS's published run log older than 26 or empty. Weekday hours, so a weekend is not an alarm. git log on a local repo only."""
    import datetime as _dt
    et = W._et()
    ts = lambda *a: _dt.datetime(*a, tzinfo=et).timestamp()  # noqa: E731
    wed = ts(2026, 12, 9, 10, 0)
    fresh_ = {"learn_t": int(ts(2026, 12, 8, 20, 50)), "hubs_t": int(ts(2026, 12, 8, 21, 45)), "oldest_t": int(ts(2026, 10, 16, 16)),
              "cronos": {"t": int(ts(2026, 12, 8, 23, 35)), "tasks": 4}}
    base = {"now": wed, "post": None, "truth": {}, "feed": {}, "board": {}, "k7": None, "errs": []}
    K = by_k(W.items(dict(base, landed=fresh_)))
    check("h. everything landed last night: no landed line at all", not [k for k in K if k.startswith("landed:")], list(K))
    never = dict(fresh_, learn_t=None)
    old = dict(fresh_, hubs_t=int(ts(2026, 12, 3, 2, 12)), cronos={"t": int(ts(2026, 12, 7, 23, 30)), "tasks": 4})
    Kn, Ko = by_k(W.items(dict(base, landed=never))), by_k(W.items(dict(base, landed=old)))
    check("h. no 'Nightly learning' commit ever on pc: a bad line that says so and since when",
          Kn.get("landed:learn", {}).get("lvl") == "bad" and "never landed on pc (none since Oct 16)" in Kn["landed:learn"]["txt"], Kn.get("landed:learn"))
    check("h. hub scores 6 days old (Dec 3) and CRONOS last ran Mon night: both bad, with the day",
          Ko.get("landed:hubs", {}).get("lvl") == "bad" and "Dec 3" in Ko["landed:hubs"]["txt"]
          and Ko.get("landed:cronos", {}).get("lvl") == "bad" and "Dec 7" in Ko["landed:cronos"]["txt"], [Ko.get("landed:hubs"), Ko.get("landed:cronos")])
    Kb = by_k(W.items(dict(base, landed=dict(old, bars_t=int(ts(2026, 12, 3, 16, 59))))))
    check("h. hub scores stale but the cloud's bars end the same day -> a warn naming the bars, not a bad",
          Kb.get("landed:hubs", {}).get("lvl") == "warn" and "bars end Dec 3" in Kb["landed:hubs"]["txt"], Kb.get("landed:hubs"))
    Kz = by_k(W.items(dict(base, landed=dict(old, bars_t=int(ts(2026, 12, 8, 16, 59))))))
    check("h. new bars since the last scores -> still bad (the keeper did not land)", Kz.get("landed:hubs", {}).get("lvl") == "bad", Kz.get("landed:hubs"))
    check("h. the summary line counts them and goes red", Ko["watch"]["lvl"] == "bad")
    empty = dict(fresh_, cronos={"t": None, "tasks": 0})
    unread = dict(fresh_, cronos=None, cronos_why="HTTPError: 404")
    Ke, Ku = by_k(W.items(dict(base, landed=empty))), by_k(W.items(dict(base, landed=unread)))
    check("h. CRONOS's run log empty ('No job log yet') or unreadable: bad, in plain words",
          "never published a run log" in Ke.get("landed:cronos", {}).get("txt", "") and "not readable (HTTPError" in Ku.get("landed:cronos", {}).get("txt", ""),
          [Ke.get("landed:cronos"), Ku.get("landed:cronos")])
    mon = ts(2026, 12, 14, 10, 0)                                         # Mon 10:00 ET after Fri-night runs: 24-ish weekday hours
    wk = {"learn_t": int(ts(2026, 12, 11, 20, 50)), "hubs_t": int(ts(2026, 12, 13, 21, 45)), "oldest_t": None,
          "cronos": {"t": int(ts(2026, 12, 11, 23, 35)), "tasks": 4}}
    Kw = by_k(W.items(dict(base, now=mon, landed=wk)))
    check("h. a weekend is not an alarm (weekday hours: Fri-night output still fine on Monday morning)",
          not [k for k in Kw if k.startswith("landed:")], [(k, v["txt"]) for k, v in Kw.items() if k.startswith("landed:")])
    allt = [x["txt"] for F_ in (never, old, empty, unread) for x in W.items(dict(base, landed=F_)) if x["k"].startswith("landed:")]
    check("h. every landed line fits the 120-char limit and keeps its words after clean()",
          allt and all(len(t) <= W.MAX_TXT and not t.endswith("...") for t in allt), [(len(t), t) for t in allt])
    d1 = W.merge({}, W.items(dict(base, landed=old)), wed)
    Fo = W.collect(SITE, wed + 900, POST, offline=True, board={"accounts": [], "open_notes": []})
    d2 = W.merge(d1, W.items(Fo), wed + 900, Fo["unknown"])
    check("h. offline (landed not checked): 'landed:' is unknown, so the bad lines stay (never a false 'Fixed')",
          "landed:" in Fo["unknown"] and Fo["landed"] is None and by_k(d2["items"]).get("landed:hubs", {}).get("lvl") == "bad"
          and "fixed:landed:hubs" not in by_k(d2["items"]), [x["k"] for x in d2["items"]])
    d3 = W.merge(d1, W.items(dict(base, now=wed + 900, landed=fresh_)), wed + 900, [])
    check("h. once the output lands, the bad line leaves a 'Fixed: ...' line", "fixed:landed:hubs" in by_k(d3["items"]), [x["k"] for x in d3["items"]])

    # landed_facts on a real (temporary) git repo: commit dates set, no network
    with tempfile.TemporaryDirectory() as td:
        repo, pages = os.path.join(td, "repo"), os.path.join(td, "pages")
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")

        def commit(msg, when, path=None):
            if path:
                os.makedirs(os.path.dirname(os.path.join(repo, path)), exist_ok=True)
                with open(os.path.join(repo, path), "a") as fh:
                    fh.write(msg + "\n")
            e = dict(env, GIT_AUTHOR_DATE=f"@{int(when)} +0000", GIT_COMMITTER_DATE=f"@{int(when)} +0000")
            subprocess.run(["git", "-C", repo, "add", "-A"], capture_output=True, env=e)
            subprocess.run(["git", "-C", repo, "commit", "-q", "--allow-empty", "-m", msg], capture_output=True, env=e)
        subprocess.run(["git", "init", "-q", repo], capture_output=True, env=env)
        commit("first", ts(2026, 12, 1, 9), "README")
        commit("hubs rebuilt + scores row", ts(2026, 12, 3, 2), W.HUB_SCORES)
        commit("Nightly learning 2026-12-08", ts(2026, 12, 8, 20, 55), "research/learn/x.md")
        commit("something else", ts(2026, 12, 9, 8))
        os.makedirs(os.path.join(pages, "cronos"))
        with open(os.path.join(pages, "cronos", "status.json"), "w") as fh:
            json.dump({"v": 1, "published": True, "t": int(ts(2026, 12, 8, 23, 40)),
                       "tasks": {"fates": {"ok": True, "last_run_t": int(ts(2026, 12, 8, 23, 31))}, "oracle": {"ok": True, "last_run_t": int(ts(2026, 12, 8, 23, 33))}}}, fh)
        f = W.landed_facts(repo, SITE, pages)
        check("h. landed_facts (real git log): the last 'Nightly learning' commit, the last commit touching the hub scores, the oldest "
              "commit, CRONOS's newest last_run_t from the Pages copy",
              f["learn_t"] == int(ts(2026, 12, 8, 20, 55)) and f["hubs_t"] == int(ts(2026, 12, 3, 2)) and f["oldest_t"] == int(ts(2026, 12, 1, 9))
              and f["cronos"] == {"t": int(ts(2026, 12, 8, 23, 33)), "tasks": 2}, f)
        Kf = by_k(W.items(dict(base, landed=f)))
        check("h. ... -> only the hub scores line is bad (learning + CRONOS landed last night)",
              sorted(k for k in Kf if k.startswith("landed:")) == ["landed:hubs"], [(k, v["txt"]) for k, v in Kf.items() if k.startswith("landed:")])
        f2 = W.landed_facts(repo, os.path.join(td, "nosite"), os.path.join(td, "nopages"))
        check("h. no Pages copy and no site file: cronos None with the reason (a bad 'not readable' line, not a crash)",
              f2["cronos"] is None and f2.get("cronos_why"), f2)
        try:
            W.landed_facts(os.path.join(td, "not_a_repo"), SITE, pages)
            check("h. not a git clone: raises (collect turns it into an info line + unknown)", False)
        except Exception:  # noqa: BLE001
            check("h. not a git clone: raises (collect turns it into an info line + unknown)", True)


def power_events():
    """12-11: the PC report's "pw" (engine/ops_checks.power_tiny) rides the core post and the watch turns it into one info line."""
    from tools import pc_report as PR
    now = 1796960000                                   # Fri Dec 11 2026 05:33 ET
    pw = [[1796952672, "s12"], [1796893200, "uTrustedInstaller"], [1796803200, "x"]]
    snap = {"t": now, "hb": {}, "nt_folder": "", "pw": [list(r) for r in pw]}
    core, exts = PR.split(PR.full(snap))
    check("i. pc_report: 'pw' is a core key and rides the core post as is", "pw" in PR.CORE_KEYS and core.get("pw") == pw
          and not any("pw" in e.get("x", {}) for e in exts), core.get("pw"))
    bad = [[[1796952672, "went to sleep at C:\\Users\\me"]], [["t", "s"]], "slept", [[1.5, "s"]], [[1, "u" + "x" * 30]]]
    check("i. pc_report: a damaged 'pw' never reaches the post (shape-checked codes only)",
          all("pw" not in PR.full({**snap, "pw": b}) for b in bad), [PR.full({**snap, "pw": b}).get("pw") for b in bad])
    it = W._pw_item({"post": {"pw": pw}}, now)
    check("i. watch: one info line naming the sleep (Windows reason) and the Windows Update restart, oldest first, last 24 h only",
          it and it["lvl"] == "info" and it["k"] == "pw" and "slept" in it["txt"] and "reason 12" in it["txt"]
          and "TrustedInstaller" in it["txt"] and it["txt"].index("TrustedInstaller") < it["txt"].index("slept")
          and "clean shutdown" not in it["txt"], it)
    check("i. watch: only wakes / boots, or nothing in 24 h, or no pw -> no line",
          W._pw_item({"post": {"pw": [[now - 60, "w"], [now - 120, "b"]]}}, now) is None
          and W._pw_item({"post": {"pw": pw}}, now + 3 * 86400) is None and W._pw_item({"post": {}}, now) is None)
    # 12-11 evening: the charger (pw "a0" / "a1") and the "pb" = [ac, battery %] core line
    ia = W._pw_item({"post": {"pw": [[now - 600, "a0"], [now - 4000, "a1"]]}}, now)
    check("j. watch: an unplug in 24 h -> the power line says 'unplugged (on battery)'", ia and "unplugged (on battery)" in ia["txt"]
          and "plugged back in" in ia["txt"], ia)
    check("j. watch: only a plug-in -> no power line", W._pw_item({"post": {"pw": [[now - 600, "a1"]]}}, now) is None)
    check("j. watch: unplugged then plugged back in -> no power line", W._pw_item({"post": {"pw": [[now - 500, "a1"], [now - 600, "a0"]]}}, now) is None)
    cpw = PR.full({**snap, "pw": [[now - 600, "a0"], [now - 4000, "a1"]]})
    check("j. pc_report: a0 / a1 codes pass the pw shape check", cpw.get("pw") == [[now - 600, "a0"], [now - 4000, "a1"]], cpw.get("pw"))
    cpb, _ = PR.split(PR.full({**snap, "pb": [0, 15]}))
    check("j. pc_report: 'pb' is a core key and rides the core post", "pb" in PR.CORE_KEYS and cpb.get("pb") == [0, 15], cpb.get("pb"))
    badpb = [[True, 50], [0, 101], [0, -1], [0, 1.5], [2, 50], [None, None], [0], "battery", [0, "15%"], [1, True]]
    check("j. pc_report: a damaged 'pb' never reaches the post", all("pb" not in PR.full({**snap, "pb": b}) for b in badpb),
          [PR.full({**snap, "pb": b}).get("pb") for b in badpb])
    check("j. pc_report: plugged in / unknown % shapes pass", PR.full({**snap, "pb": [1, None]}).get("pb") == [1, None]
          and PR.full({**snap, "pb": [None, 40]}).get("pb") == [None, 40])
    ib = W._pb_item({"post": {"pb": [0, 15], "t": now - 60}}, now)
    check("j. watch: on battery -> one warn line 'PC was on battery (15% left)' + plug in", ib and ib["lvl"] == "warn" and ib["k"] == "pb"
          and "on battery (15% left)" in ib["txt"] and "charger" in ib["txt"] and "report" not in ib["txt"], ib)
    io = W._pb_item({"post": {"pb": [0, None], "t": now - 7200}}, now)
    check("j. watch: an old report on battery names the report's time", io and "on battery:" not in io["txt"] and "ET report" in io["txt"]
          and "% left" not in io["txt"], io)
    check("j. watch: plugged in / unknown / damaged / none -> no line",
          all(W._pb_item({"post": {"pb": b, "t": now}}, now) is None for b in ([1, 80], [None, 40], [False, 10], "x", None))
          and W._pb_item({"post": None}, now) is None)
    its = W.items({"now": now, "post": {"pb": [0, 30], "t": now}})
    check("j. watch: items() carries the battery line", any(i.get("k") == "pb" and i["lvl"] == "warn" for i in its), [i.get("k") for i in its])


def readiness_line():
    """12-16 finder: the PC report's readiness block "rd" becomes one warn line (12-15: "Windows restart is pending" from 17:00 ET
    reached nobody before the PC went silent at 19:17 ET). 12-16 owner: a day listed in research/livegap/pc_off.json = PC off on purpose."""
    import datetime as _dt
    keep = W.PC_OFF
    W.PC_OFF = os.path.join(tempfile.mkdtemp(), "none.json")    # the repo's real off-days must not change these checks
    try:
        _readiness_line(_dt)
    finally:
        W.PC_OFF = keep


def _readiness_line(_dt):
    ts = lambda *a: _dt.datetime(*a, tzinfo=W._et()).timestamp()  # noqa: E731
    now = ts(2026, 12, 15, 17, 30)
    rd = {"s": "warn", "w": "02:00", "b": "Windows restart is pending", "n": 1,
          "f": "On the PC: restart it yourself after 16:00 ET, never during the night session."}
    it = W._rd_item({"post": {"rd": rd, "t": now - 60}}, now)
    check("m. live post, rd warn -> one warn line 'PC says before 02:00 ET: <blocker>. Fix: <fix>'",
          it and it["lvl"] == "warn" and it["k"] == "rd" and it["txt"].startswith("PC says before 02:00 ET: Windows restart is pending")
          and "Fix: On the PC: restart it yourself after 16:00 ET" in it["txt"] and "sign-in" not in it["txt"], it)
    no = W._rd_item({"post": {"rd": {"s": "no", "b": "Dashboard server is not running"}}}, now)
    check("m. rd 'no' (not ready) -> also a warn line, no window / fix when the post has none",
          no and no["lvl"] == "warn" and no["txt"] == "PC says: Dashboard server is not running", no)
    check("m. rd ok / no blocker / damaged / missing -> no line",
          all(W._rd_item({"post": {"rd": r}}, now) is None for r in ({"s": "ok"}, {"s": "warn"}, {"s": "warn", "b": ""}, "x", [1], None))
          and W._rd_item({"post": {}}, now) is None and W._rd_item({"post": None}, now) is None)
    last = ts(2026, 12, 15, 19, 17)
    later = ts(2026, 12, 16, 9, 41)
    sil = W._rd_item({"post": None, "k7_post": {"rd": rd, "reporter": {"t": last}}}, later)
    check("m. PC silent: the archived last post's restart blocker -> 'PC's last report (Tue 7:17 PM ET): ... sign in on the PC'",
          sil and sil["lvl"] == "warn" and sil["txt"] == "PC's last report (Tue 7:17 PM ET): Windows restart is pending. "
          "Likely restarted: sign in on the PC", sil)
    oth = W._rd_item({"post": None, "k7_post": {"rd": {"s": "no", "b": "Price bars are stale (1 min feed)"}, "t": last}}, later)
    check("m. PC silent, another blocker -> named, no sign-in advice",
          oth and oth["txt"] == "PC's last report (Tue 7:17 PM ET): Price bars are stale (1 min feed)", oth)
    check("m. PC silent, no archived post -> no line", W._rd_item({"post": None, "k7_post": None}, later) is None)
    its = W.items({"now": now, "post": {"rd": rd, "t": now}})
    check("m. items() carries the readiness line", any(i.get("k") == "rd" and i["lvl"] == "warn" for i in its), [i.get("k") for i in its])
    # night-1217: "rd" rides the le-live-ext post (every 2nd run); 12-16 21:33 ET the core said TRADING YOUR EVAL (good) while the
    # 21:18 ext still said "Price bars are stale (1 min feed)" -> the fixed problem stayed on the site as a warn
    from tools import pc_feed as PF
    t1, t2 = ts(2026, 12, 16, 21, 18), ts(2026, 12, 16, 21, 33)
    srd = {"s": "no", "b": "Price bars are stale (1 min feed)", "n": 1}
    msg = lambda j, t: {"event": "message", "time": int(t), "message": json.dumps(j)}  # noqa: E731
    ext1 = {"v": 1, "kind": "le-live-ext", "t": t1, "rt": t1, "part": 1, "of": 1, "x": {"rd": srd}}
    feed = {"v": 1, "kind": "le-live", "t": t1, "reporter": {"t": t1}, "pc_verdict": {"code": "FEED", "label": "FEED STALE", "level": "bad"}}
    good = {"v": 1, "kind": "le-live", "t": t2, "reporter": {"t": t2}, "pc_verdict": {"code": "TRADING", "label": "TRADING YOUR EVAL", "level": "good"}}
    Lg = PF.pick([msg(ext1, t1), msg(feed, t1 + 5), msg(good, t2)])
    check("m. the merged post keeps each ext block's own time (ext_kt): rd from 21:18, core from 21:33",
          Lg and Lg.get("rd") == srd and (Lg.get("ext_kt") or {}).get("rd") == int(t1) and Lg["reporter"]["t"] == t2, Lg)
    check("m. rd OLDER than a newer core that says TRADING (good) -> no line (the blocker is old news)",
          W._rd_item({"post": Lg}, t2 + 60) is None and not any(i.get("k") == "rd" for i in W.items({"now": t2 + 60, "post": Lg})))
    Lb = PF.pick([msg(ext1, t1), msg(dict(feed, t=t2, reporter={"t": t2}), t2)])
    check("m. rd older but the newer core is still FEED STALE (bad) -> the line stays",
          (W._rd_item({"post": Lb}, t2 + 60) or {}).get("txt") == "PC says: Price bars are stale (1 min feed)", W._rd_item({"post": Lb}, t2 + 60))
    # 12-17 finder: rd is read from data/ready_last.json (the 5-min readiness tick), so in the SAME post it is never fresher than the
    # core's own live probe: 19:19 ET TRADING (the server answered) next to "Dashboard server is not running" -> a false warn on the site
    Ls = PF.pick([msg(dict(ext1, t=t2, rt=t2), t2), msg(good, t2)])
    check("m. rd from the SAME run as the TRADING core (ext time == core time) -> no line (the core's live probe is the fresher fact)",
          W._rd_item({"post": Ls}, t2 + 60) is None, Ls)
    srv = {"s": "no", "w": "02:00", "b": "Dashboard server is not running", "n": 1, "f": "Double-click START DASHBOARD (it starts the bot server)."}
    Lsv = PF.pick([msg(dict(ext1, t=t2, rt=t2, x={"rd": srv}), t2), msg(good, t2)])
    check("m. 12-17 19:19 ET: same-run 'Dashboard server is not running' next to TRADING -> no line",
          W._rd_item({"post": Lsv}, t2 + 60) is None and not any(i.get("k") == "rd" for i in W.items({"now": t2 + 60, "post": Lsv})), Lsv)
    Ln = PF.pick([msg(good, t2), msg(dict(ext1, t=t2 + 300, rt=t2 + 300, x={"rd": srv}), t2 + 300)])
    check("m. an ext NEWER than the TRADING core (the server may have gone down since) -> the line stays",
          (W._rd_item({"post": Ln}, t2 + 360) or {}).get("txt", "").startswith("PC says before 02:00 ET: Dashboard server is not running"),
          W._rd_item({"post": Ln}, t2 + 360))
    Lsb = PF.pick([msg(dict(ext1, t=t2, rt=t2, x={"rd": srv}), t2), msg(dict(feed, t=t2, reporter={"t": t2}), t2)])
    check("m. same run but the core is NOT good (FEED STALE) -> the line stays",
          W._rd_item({"post": Lsb}, t2 + 60) is not None, Lsb)
    nokt = {k: v for k, v in Lg.items() if k != "ext_kt"}
    check("m. an older merge without ext_kt: ext_t older than a good core also drops it; no ext times at all -> kept",
          W._rd_item({"post": nokt}, t2 + 60) is None
          and W._rd_item({"post": {k: v for k, v in nokt.items() if k != "ext_t"}}, t2 + 60) is not None)
    check("m. PC silent: an archived last post that said TRADING with an older rd -> no line",
          W._rd_item({"post": None, "k7_post": Lg}, t2 + 3 * 3600) is None
          and W._rd_item({"post": None, "k7_post": Lb}, t2 + 3 * 3600) is not None)
    # a blocker that CAN stand next to TRADING (a pending Windows restart, the clock) rides the every-2nd-run ext too: kept, or the
    # line would flap on / off from one hourly check to the next; so is a stale-bars blocker that is not the only one
    rst = {"s": "warn", "w": "02:00", "b": "Windows restart is pending", "n": 1}
    Lr = PF.pick([msg(dict(ext1, x={"rd": rst}), t1), msg(feed, t1 + 5), msg(good, t2)])
    L2 = PF.pick([msg(dict(ext1, x={"rd": dict(srd, n=2)}), t1), msg(feed, t1 + 5), msg(good, t2)])
    check("m. an older 'Windows restart is pending' next to a newer TRADING core is KEPT (no hour-to-hour flapping)",
          (W._rd_item({"post": Lr}, t2 + 60) or {}).get("txt", "").startswith("PC says before 02:00 ET: Windows restart is pending"),
          W._rd_item({"post": Lr}, t2 + 60))
    check("m. an older stale-bars blocker that is 1 of 2 blockers is kept (the other one is unknown here)",
          W._rd_item({"post": L2}, t2 + 60) is not None)
    off = os.path.join(tempfile.mkdtemp(), "pc_off.json")
    with open(off, "w") as f:
        json.dump({"days": ["2026-12-16"], "why": "owner turned it off for the day"}, f)
    W.PC_OFF = off
    pi = W._pc_item({"post": None, "pc_last_t": last}, later)
    check("m. off day + silent PC -> one info line 'PC off today on purpose', not a red 'PC SILENT'",
          pi["lvl"] == "info" and pi["txt"].startswith("PC off today on purpose (owner turned it off for the day)"), pi)
    check("m. off day: the old readiness line stays quiet", W._rd_item({"post": None, "k7_post": {"rd": rd, "reporter": {"t": last}}}, later) is None)
    nxt = ts(2026, 12, 17, 9, 0)
    check("m. the next day (not listed) -> the silent-PC alarm is back", W._pc_item({"post": None, "pc_last_t": last}, nxt)["lvl"] == "bad")
    check("m. off day but the PC reports -> normal lines (live post wins)", W._rd_item({"post": {"rd": rd, "t": later}}, later) is not None)
    Fo = {"now": later, "post": None, "feed": {"problems": [
        {"level": "warn", "where": "edge.json", "what": "42.0 h old (allowed 30.0 h)"},
        {"level": "warn", "where": "PC status post", "what": "Zlarior 50K is not in the PC's report (plan says 'live')"}]}}
    fo = {x["k"]: x for x in W._feed_items(Fo, later)}
    check("m. off day: 'not in the PC's report' and PC-fed stale files are info (no '4 things to look at' for a planned day off)",
          all(x["lvl"] == "info" for x in fo.values()) and any(x["txt"] == "Zlarior 50K: no PC numbers today (PC off on purpose)" for x in fo.values())
          and any(x["txt"].endswith(": they refresh when the PC is back") for x in fo.values()), fo)
    Fo["feed"]["problems"].append({"level": "warn", "where": "nq/brief.json", "what": "30.0 h old (allowed 26.0 h)"})
    check("m. off day: a cloud-built file going stale is still a warn", any(x["lvl"] == "warn" and x["k"] == "feed:stale"
          for x in W._feed_items(Fo, later)), W._feed_items(Fo, later))
    check("m. not an off day -> the same lines stay warn", all(x["lvl"] == "warn" for x in W._feed_items(dict(Fo, now=nxt), nxt)))
    Fu = dict(Fo, unknown=["acct:", "k7", "feed:PC status post"])
    cu = W._feed_items(Fu, later)
    prev = {"items": [dict(x, lvl="warn", txt="Zlarior 50K: not in the PC's report yet") for x in cu if x["k"].startswith("feed:PC status post")]}
    doc = W.merge(prev, cu, later, Fu["unknown"])
    check("m. off day: an earlier run's 'not in the PC's report' warn is not kept as 'unseen' (merge) -> the info line shows",
          Fu["unknown"] == ["acct:", "k7"] and not any(x.get("lvl") == "warn" and x["k"].startswith("feed:PC status post")
                                                        for x in doc["items"]), doc["items"])
    bars = {"stale": True, "last_day": "2026-12-14", "need": "2026-12-16", "behind": 2}
    bo = W._bars_items({"post": None, "bars": bars}, later)
    check("m. off day: stale cloud bars (they come only from the PC) are info, the next day a warn again",
          len(bo) == 1 and bo[0]["lvl"] == "info" and bo[0]["txt"] == "Cloud NQ/ES bars end Mon Dec 14: the PC sends them when it is back on"
          and W._bars_items({"post": None, "bars": bars}, nxt)[0]["lvl"] == "warn", bo)
    with open(off, "w") as f:
        f.write("{broken")
    check("m. damaged off-day file -> ignored (alarm as usual)", W._pc_item({"post": None, "pc_last_t": last}, later)["lvl"] == "bad")


def pc_last():
    """12-12: past ntfy's 12-hour cache the PC line names the last post from the archive folder, not "in the last 70 min"."""
    import gzip
    import tempfile
    import datetime as _dt
    from tools import feed_archive as FA
    ts = lambda *a: _dt.datetime(*a, tzinfo=W._et()).timestamp()  # noqa: E731
    now = ts(2026, 12, 12, 4, 44)
    last = ts(2026, 12, 11, 16, 19)
    with tempfile.TemporaryDirectory() as td:
        p = FA.day_path(td, FA.day_of(last))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        rows = [{"kind": "le-live", "time": int(last) - 900, "msg": {}}, {"kind": "le-live-ext", "time": int(last), "msg": {}},
                {"kind": "other", "time": int(last) + 60}]
        op = gzip.open if p.endswith(".gz") else open
        with op(p, "wt", encoding="utf-8") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rows))
        t = W._archive_last_t(td, now)
        check("k. archive: the newest PC post time (le-live / le-live-ext only)", t == int(last), t)
        it = W._pc_item({"post": None, "board": {}, "why": "offline", "pc_last_t": t}, now)
        check("k. no post in ntfy's cache -> 'No PC report since Fri 4:19 PM ET (12.4 h ago)', still bad",
              it["lvl"] == "bad" and "since Fri 4:19 PM ET" in it["txt"] and "12.4 h" in it["txt"], it)
    check("k. no archive folder -> None, the old line", W._archive_last_t(None, now) is None and W._archive_last_t("/nope", now) is None
          and "last 70 min" in W._pc_item({"post": None, "board": {}, "why": "offline"}, now)["txt"])
    mon = ts(2026, 12, 14, 2, 41)
    it = W._pc_item({"post": None, "board": {}, "why": "offline", "pc_last_t": last}, mon)
    check("k. Mon 02:41 ET (trading hours) the same silence reads 'PC SILENT IN TRADING HOURS' (a NEW line, not the weekend's)",
          it["lvl"] == "bad" and it["txt"].startswith("PC SILENT IN TRADING HOURS: no PC report since Fri 4:19 PM ET"), it)
    check("k. Sat (no trading) keeps the plain line", W._pc_item({"post": None, "board": {}, "why": "offline", "pc_last_t": last},
                                                                 ts(2026, 12, 12, 13, 0))["txt"].startswith("No PC report since"))
    check("k. trading-hours line fits 120 chars uncut", W.clean(it["txt"]) == it["txt"], len(it["txt"]))


def k7_silent():
    """12-12: PC silent past ntfy's cache -> the 7-day clocks come from the archived post (core + ext k7), re-dated to now,
    keep-alive never counts as cover, warn 5 days out, bad on the clock's own red; a never-bought slot stays out."""
    import gzip
    import tempfile
    import datetime as _dt
    from tools import feed_archive as FA
    ts = lambda *a: _dt.datetime(*a, tzinfo=W._et()).timestamp()  # noqa: E731
    last = ts(2026, 12, 11, 16, 19)
    k7 = {"a": [{"id": "rapid3", "nm": "Rapid EOD 50K", "base": "start", "dl": "2026-12-09", "hard": "2026-12-10", "left": -1,
                 "lvl": "bad", "on": True},
                {"id": "atlas", "nm": "ATLAS 25K funded", "base": "fill", "lf": "2026-12-09", "dl": "2026-12-15",
                 "hard": "2026-12-16", "left": 5, "lvl": "ok", "on": True, "act": "2026-12-15"},
                {"id": "mffu50k_eval", "nm": "Zlarior 50K", "base": "fill", "lf": "2026-12-09", "dl": "2026-12-15",
                 "hard": "2026-12-16", "left": 5, "lvl": "ok", "on": True, "act": "2026-12-15"}]}
    core = {"kind": "le-live", "t": int(last), "src": "pc", "nt": {"a": [["x", "atlas"], ["x", "mffu50k_eval"]]}}
    ext = {"kind": "le-live-ext", "t": int(last) - 60, "part": 1, "of": 1, "rt": int(last) - 60, "x": {"k7": k7}}
    with tempfile.TemporaryDirectory() as td:
        p = FA.day_path(td, FA.day_of(last))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with gzip.open(p, "wt", encoding="utf-8") as f:
            f.write(json.dumps({"kind": "le-live-ext", "time": int(last) - 60, "msg": ext}) + "\n"
                    + json.dumps({"kind": "le-live", "time": int(last), "msg": core}) + "\n")
        def run(now):
            F = {"post": None, "k7": None, "unknown": ["acct:", "k7", "feed:PC status post"]}
            W.k7_from_archive(F, td, now)
            return F, W._k7_item(F, now)
        F, it = run(ts(2026, 12, 12, 9, 34))
        check("l. Sat: clocks rebuilt from the archive, 'k7' no longer unknown, re-dated (4 days, not the post's 5)",
              F["k7"] and "k7" not in F["unknown"] and it and "(in 4 days)" in it["txt"], (F.get("unknown"), it))
        check("l. Sat: warn (PC off, 4 days out), both accounts named as '2 accounts', keep-alive day + PC off since",
              it["lvl"] == "warn" and "2 accounts last day Dec 16" in it["txt"] and "on by Dec 15 3 PM ET" in it["txt"]
              and "PC off since Fri 4:19 PM" in it["txt"], it)
        check("l. the never-bought slot (no NinjaTrader row in the archived post) stays out of the clock line",
              "Rapid EOD 50K" not in it["txt"] and [r["id"] for r in W._empty_slots(F)] == ["rapid3"], W._empty_slots(F))
        check("l. the line fits the public 120 chars uncut", W.clean(it["txt"]) == it["txt"], len(it["txt"]))
        _, it = run(ts(2026, 12, 15, 9, 34))
        check("l. Tue (last day tomorrow): bad, keep-alive still named (Tue 3 PM)", it["lvl"] == "bad" and "(in 1 day)" in it["txt"]
              and "on by Dec 15" in it["txt"], it)
        _, it = run(ts(2026, 12, 16, 10, 0))
        check("l. Wed (last day): bad, 'turn it on so a trade can keep it open'", it["lvl"] == "bad" and "(TODAY)" in it["txt"]
              and "so a trade" in it["txt"], it)
        F, it = run(ts(2026, 12, 11, 20, 0))
        check("l. Fri night, 5 days out: warn already (the owner has to get to the PC)", it["lvl"] == "warn", it)
        F = {"post": {"t": 1}, "k7": None, "unknown": []}
        W.k7_from_archive(F, td, ts(2026, 12, 12, 9, 34))
        check("l. a live post -> the archive is not used", F["k7"] is None and "k7_old" not in F)
        F, it = run(ts(2026, 12, 12, 9, 34))
        seed = W.k7_seed(F)
        check("l. seed: names + days only (no ids, no $), the never-bought slot left out, the post's time",
              seed and seed["t"] == int(last) and sorted(r["nm"] for r in seed["a"]) == ["ATLAS 25K funded", "Zlarior 50K"]
              and all("id" not in r for r in seed["a"]) and "$" not in json.dumps(seed), seed)
    for when, want in ((ts(2026, 12, 12, 9, 34), ("warn", "(in 4 days)")), (ts(2026, 12, 15, 9, 34), ("bad", "(in 1 day)"))):
        F = {"post": None, "k7": None, "unknown": ["k7"]}
        W.k7_from_archive(F, "/nope", when, seed)
        it = W._k7_item(F, when)
        check(f"l. archive gone (new container) -> clocks from the seed, re-dated: {want}",
              it and it["lvl"] == want[0] and want[1] in it["txt"] and "2 accounts" in it["txt"] and "k7" not in F["unknown"], it)
    F = {"post": None, "k7": None, "unknown": ["k7"]}
    W.k7_from_archive(F, None, ts(2026, 12, 30, 9, 0), seed)
    check("l. a seed older than 14 days is not used", F["k7"] is None and F["unknown"] == ["k7"])
    F = {"post": None, "k7": None, "unknown": ["k7"]}
    W.k7_from_archive(F, None, ts(2026, 12, 12, 9, 34))
    W.k7_from_archive(F, "/nope", ts(2026, 12, 12, 9, 34))
    check("l. no archive folder -> nothing changes ('k7' stays unknown)", F["k7"] is None and F["unknown"] == ["k7"])
    far = ts(2026, 12, 20, 9, 0)
    check("l. ARCHIVE_DAYS reaches back past a Fri -> Tue silence", W.ARCHIVE_DAYS >= 8)
    rows = {"a": [{"id": "a", "nm": "A", "base": "fill", "lf": "2026-12-09", "hard": "2026-12-16", "on": False}]}
    check("l. re-date: a stale 'left' is recomputed from the last fill", W._k7_redate(rows, far)["a"][0]["left"] < 0
          and W._k7_redate({"a": [{"id": "x"}]}, far) is None and W._k7_redate(None, far) is None)


def rules_cloud():
    """12-18: MFFU's rules checked from the cloud once an ET day (the PC's own check skips its off days): cached in the archive
    folder, a failed fetch keeps the last result, a changed rule = a bad line with old -> new, all fine = one info line."""
    import datetime as _dt
    import tempfile
    from tools import rules_watch as RW
    et = W._et()

    def ts(y, mo, d, h, mi=0):
        return _dt.datetime(y, mo, d, h, mi, tzinfo=et).timestamp()

    money = next(r["id"] for r in RW.WATCH if r.get("kind") == "money")
    rows = [{"id": money, "what": "Builder 25K max loss (MLL)", "status": "ok", "stored": 1000, "seen": 1000},
            {"id": "x2", "what": "Inactivity days", "status": "ok", "stored": 7, "seen": 7},
            {"id": "x3", "what": "Builder 25K max micros", "status": "ok", "stored": 20, "seen": 20}]
    calls = []

    def runner():
        calls.append(1)
        return {"t": int(ts(2026, 12, 18, 18, 40)), "day": "x", "counts": {"ok": 3}, "rows": rows}

    check("n. no archive folder -> no rule check (None)", W.rules_daily(None, ts(2026, 12, 18, 18, 40), runner=runner) is None and not calls)
    with tempfile.TemporaryDirectory() as td:
        r1 = W.rules_daily(td, ts(2026, 12, 18, 18, 40), runner=runner)
        r2 = W.rules_daily(td, ts(2026, 12, 18, 23, 40), runner=runner)
        check("n. once an ET day: the second check the same day reads the saved result (no fetch)",
              len(calls) == 1 and r1 and r2 and r2["day"] == "2026-12-18" and len(r2["rows"]) == 3, (calls, r2))
        r3 = W.rules_daily(td, ts(2026, 12, 19, 0, 10), runner=runner)
        check("n. a new ET day fetches again", len(calls) == 2 and r3["day"] == "2026-12-19", calls)

        def boom():
            raise OSError("no network")
        r4 = W.rules_daily(td, ts(2026, 12, 20, 9, 0), runner=boom)
        check("n. a failed fetch keeps the last result, never raises", r4 and r4["day"] == "2026-12-19", r4)
        r5 = W.rules_daily(td, ts(2026, 12, 21, 9, 0), run=False, runner=runner)
        check("n. --dry-run / --offline: the saved result only, nothing fetched", len(calls) == 2 and r5["day"] == "2026-12-19", calls)
    now = ts(2026, 12, 18, 18, 45)
    it = W._rules_items({"rules": {"t": ts(2026, 12, 18, 18, 40), "rows": rows}}, now)
    check("n. all rules match: one info line (n/n, when), no alarm",
          len(it) == 1 and it[0]["lvl"] == "info" and it[0]["k"] == "rules" and "3/3 match" in it[0]["txt"], it)
    ch = [dict(rows[0], status="changed", seen=800)] + rows[1:]
    it = W._rules_items({"rules": {"t": ts(2026, 12, 18, 18, 40), "rows": ch}}, now)
    check("n. a changed rule: a bad line, old -> new in $, the bot still uses the old value, <= 120 chars",
          len(it) == 1 and it[0]["lvl"] == "bad" and it[0]["k"] == f"rules:{money}" and "$1,000 -> $800" in it[0]["txt"]
          and "still uses $1,000" in it[0]["txt"] and len(it[0]["txt"]) <= 120, it)
    un = [dict(rows[0], status="unreachable", seen=None)] + rows[1:]
    it = W._rules_items({"rules": {"t": ts(2026, 12, 18, 18, 40), "rows": un}}, now)
    check("n. an unreadable page is not a change: info, '1 not readable'", len(it) == 1 and it[0]["lvl"] == "info"
          and "2/3 match" in it[0]["txt"] and "1 not readable" in it[0]["txt"], it)
    check("n. no result (never checked) -> no line", W._rules_items({"rules": None}, now) == [] and W._rules_items({}, now) == [])
    post = json.load(open(POST, encoding="utf-8"))
    F = run(post["reporter"]["t"] + 600)
    F["rules"] = {"t": post["reporter"]["t"], "rows": ch}
    K = by_k(W.items(F))
    check("n. the watch carries the changed-rule line in this run's items (and counts it)",
          K.get(f"rules:{money}", {}).get("lvl") == "bad" and "to look at" in W.items(F)[0]["txt"], list(K)[:30])


if __name__ == "__main__":
    sys.exit(main())
