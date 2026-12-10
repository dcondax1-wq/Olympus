"""FEED ARCHIVE (tools/feed_archive.py, night-prometheus 2026-12-10) + its claude_watch hook (--archive-dir). Offline, ~1 s.
  a. privacy: account last-4 digits -> the post's own slot key (else ####), e-mails / broker ids / "...1234" / account-number
     keys masked, signature + web-push keys dropped, balances and times kept, plain-text posts scrubbed too
  b. day files: ET date, unique ids across runs, sorted, deterministic gzip (no rewrite when nothing is new), atomic, an
     unreadable day moved aside (never overwritten)
  c. size guards: a day over the cap archives nothing new and says so; an ntfy answer over the cap is refused
  d. --merge: union of several folders, --days, the repo-size guard, missing / same folders skipped
  e. --check: a clean archive passes; duplicates, a wrong day and a leaked id are caught; a committed archive (only once the
     repo is private) passes too
  f. the CLI (--from-file, --merge --fetch, --check) and claude_watch --archive-dir (every run, offline skip, never raises)
  g. the repo gate (lead round 3): nothing is written inside a git checkout unless agency/autopilot/bridge.py repo_private says
     "private": true; public / error / odd answer = the scratchpad copy only, one line why; folders outside never ask GitHub
    python -X utf8 -m tests.test_feed_archive
"""
from __future__ import annotations

import datetime as dt
import gzip
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import feed_archive as FA  # noqa: E402

RES = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  -> {str(info)[:700]}"))


def et(y, mo, d, h, mi=0):
    return int(dt.datetime(y, mo, d, h, mi, tzinfo=FA.ET).timestamp())


def core(t, i, bal=51565.0, extra=None):
    """A made-up core post (the real shape: nt.a rows [last4, slot, ...], ab.cb last-4 list, signature fields)."""
    m = {"v": 1, "kind": "le-live", "t": t, "src": "pc_report", "sg": "SIGNATURExxxxxxxx", "svk": "BKEYxxxx",
         "wp": {"k": "Bxx", "b": "Byy", "d": ["dev1"]},
         "nt": {"t": t, "a": [["9918", "mffu50k_eval", "F", 0, bal, 0, None], ["9917", "atlas", "F", 0, 635, 0, None],
                              ["9915", None, "F", 0, None, 0, None]]},
         "ab": {"cb": ["9918", "9917", "9911"]},
         "board": {"lit": {"name": "Zlarior", "balance": bal, "plan": "MFFU Builder 50K", "account_id": "MFFUEVAL1234567"}}}
    m.update(extra or {})
    return {"id": f"id{i:04d}", "time": t, "expires": t + 43200, "event": "message", "topic": FA.TOPIC, "priority": 3,
            "message": json.dumps(m)}


def main():
    t0 = time.time()
    tmp = tempfile.mkdtemp(prefix="feed_archive_test_")
    try:
        _privacy()
        _days(tmp)
        _guards(tmp)
        _merge(tmp)
        _check(tmp)
        _cli_and_watch(tmp)
        _gate(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ok = sum(RES)
    print(f"\n{ok}/{len(RES)} passed in {time.time() - t0:.1f}s")
    return 0 if ok == len(RES) else 1


# ------------------------------------------------------------------------------------------------ a
def _privacy():
    r = FA.record(core(et(2026, 12, 9, 9, 30), 1))
    m = r["msg"]
    check("a. the account last-4 digits in nt.a become the slot key the same row names; an unmapped one becomes ####",
          [row[0] for row in m["nt"]["a"]] == ["mffu50k_eval", "atlas", "####"], m["nt"]["a"])
    check("a. ab.cb (combo accounts by last-4) mapped through the same post", m["ab"]["cb"] == ["mffu50k_eval", "atlas", "####"], m["ab"])
    check("a. balances, nicknames and the plan stay (numbers are never touched)",
          m["nt"]["a"][0][4] == 51565.0 and m["board"]["lit"]["balance"] == 51565.0 and m["board"]["lit"]["name"] == "Zlarior"
          and m["board"]["lit"]["plan"] == "MFFU Builder 50K", m["board"])
    check("a. an account-number key is dropped, the signature / web-push keys are dropped, the count is recorded",
          "account_id" not in m["board"]["lit"] and not ({"sg", "svk", "wp"} & set(m)) and r["scrubbed"] >= 7, (sorted(m), r.get("scrubbed")))
    check("a. the ntfy envelope: id, time, kind, priority kept; topic / expires / event dropped",
          r["id"] == "id0001" and r["kind"] == "le-live" and r["priority"] == 3 and not ({"topic", "expires", "event"} & set(r)), sorted(r))
    txt, n = FA.scrub_text("mail me at someone@example.com, acct MFFUEV00123456, card ...4321, account #98765, Sim101 ok, 23:30 ET 2026-12-09")
    check("a. free text: e-mail, broker id, '...1234' and 'account #...' masked; Sim101, times and dates kept",
          "@" not in txt and "00123456" not in txt and "4321" not in txt and "98765" not in txt and "Sim101" in txt
          and "23:30 ET 2026-12-09" in txt and n == 4, (txt, n))
    p = FA.record({"id": "t1", "time": et(2026, 12, 9, 10), "event": "message", "message": "BOT DOWN on ...7361 (a@b.co)", "title": "acct 123456"})
    check("a. a plain-text post (not JSON) is kept as text, scrubbed, its title too",
          p["kind"] == "text" and "7361" not in p["text"] and "a@b.co" not in p["text"] and "123456" not in p["title"], p)
    check("a. non-message events (open / keepalive) and rows without an id or time are skipped",
          FA.record({"id": "k", "time": 1, "event": "keepalive"}) is None and FA.record({"event": "message", "message": "x"}) is None)
    check("a. leaks(): a scrubbed row is clean, a raw one is not", FA.leaks(r) == [] and FA.leaks({"msg": {"a": ["9918"], "e": "x@y.io"}}) != [])


# ------------------------------------------------------------------------------------------------ b
def _days(tmp):
    d = os.path.join(tmp, "days")
    late, early = et(2026, 12, 9, 23, 59), et(2026, 12, 10, 0, 1)
    rows = [FA.record(core(late, 1)), FA.record(core(early, 2)), FA.record(core(et(2026, 12, 9, 9, 30), 3))]
    res = FA.add(rows, d, echo=lambda *a: None)
    check("b. posts go to their ET day: 23:59 ET -> 12-09, 00:01 ET -> 12-10", sorted(res) == ["2026-12-09", "2026-12-10"]
          and res["2026-12-09"]["new"] == 2 and res["2026-12-10"]["new"] == 1, res)
    p9 = FA.day_path(d, "2026-12-09")
    got = FA.read_day(p9)
    check("b. a day file is sorted by time", [r["id"] for r in got] == ["id0003", "id0001"], [r["id"] for r in got])
    m0, b0 = os.path.getmtime(p9), open(p9, "rb").read()
    time.sleep(0.02)
    res2 = FA.add(rows, d, echo=lambda *a: None)
    check("b. the same posts again: nothing new, the file is not rewritten (unique ids across runs)",
          res2["2026-12-09"]["new"] == 0 and os.path.getmtime(p9) == m0 and open(p9, "rb").read() == b0, res2)
    check("b. deterministic gzip: the same rows give the same bytes", FA.encode(got) == FA.encode(list(reversed(got))) == b0)
    dup = dict(FA.record(core(et(2026, 12, 9, 9, 30), 3, bal=1.0)))
    FA.add([dup, FA.record(core(et(2026, 12, 9, 12), 4))], d, echo=lambda *a: None)
    got = FA.read_day(p9)
    check("b. an id already archived keeps its first copy; a new id is added", [r["id"] for r in got] == ["id0003", "id0004", "id0001"]
          and got[0]["msg"]["nt"]["a"][0][4] == 51565.0, [(r["id"], r["msg"]["nt"]["a"][0][4]) for r in got])
    check("b. atomic: no temp file left behind", not [f for f in os.listdir(d) if ".tmp" in f], os.listdir(d))
    with open(FA.day_path(d, "2026-12-08"), "wb") as fh:
        fh.write(b"\x1f\x8bnot really gzip")
    said = []
    FA.add([FA.record(core(et(2026, 12, 8, 10), 5))], d, echo=said.append)
    aside = [f for f in os.listdir(d) if f.startswith("2026-12-08.jsonl.gz.unreadable-")]
    check("b. an unreadable day file is moved aside (kept), never overwritten; the day starts again",
          len(aside) == 1 and [r["id"] for r in FA.read_day(FA.day_path(d, "2026-12-08"))] == ["id0005"] and "unreadable" in " ".join(said), (aside, said))


# ------------------------------------------------------------------------------------------------ c
def _guards(tmp):
    d = os.path.join(tmp, "guard")
    FA.add([FA.record(core(et(2026, 12, 9, 9), 1))], d, echo=lambda *a: None)
    before = open(FA.day_path(d, "2026-12-09"), "rb").read()
    said = []
    res = FA.add([FA.record(core(et(2026, 12, 9, 10, i), 10 + i)) for i in range(40)], d, max_day=len(before) + 50, echo=said.append)
    check("c. a day that would pass the size guard archives nothing new, keeps its file, and says SIZE GUARD",
          res["2026-12-09"]["new"] == 0 and res["2026-12-09"]["guard"] and open(FA.day_path(d, "2026-12-09"), "rb").read() == before
          and "SIZE GUARD" in " ".join(said), (res, said))

    class Fake:
        def __init__(self, data):
            self.data = data

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, n=-1):
            return self.data[:n] if n and n > 0 else self.data
    keep = FA.MAX_FETCH_BYTES
    try:
        FA.MAX_FETCH_BYTES = 100
        FA.fetch(opener=lambda req, timeout: Fake(b"x" * 500))
        check("c. an ntfy answer over the fetch guard is refused", False)
    except ValueError as e:
        check("c. an ntfy answer over the fetch guard is refused (nothing archived)", "size guard" in str(e), e)
    finally:
        FA.MAX_FETCH_BYTES = keep
    lines = "\n".join(json.dumps(m) for m in (core(et(2026, 12, 9, 9), 1), {"event": "open", "id": "o", "time": 1})) + "\nnot json\n"
    seen = {}

    def opener(req, timeout):
        seen["url"] = req.full_url
        return Fake(lines.encode())
    got = FA.fetch("topicX", "12h", "https://ntfy.example/", opener=opener)
    check("c. fetch: poll url with since, JSON lines parsed (bad lines skipped)",
          seen["url"] == "https://ntfy.example/topicX/json?poll=1&since=12h" and len(got) == 2, (seen, len(got)))
    # the measured volume (2026-12-10 real fetch: 88 posts in 12 h -> 13 KB archived) is far under the guard
    check("c. the guard sits far above a real day (>= 50x the ~30 KB measured)", FA.MAX_DAY_BYTES >= 50 * 30 * 1024)


# ------------------------------------------------------------------------------------------------ d
def _merge(tmp):
    a, b, dest = (os.path.join(tmp, x) for x in ("src_a", "src_b", "dest"))
    FA.add([FA.record(core(et(2026, 12, 8, 9), 1)), FA.record(core(et(2026, 12, 9, 9), 2))], a, echo=lambda *x: None)
    FA.add([FA.record(core(et(2026, 12, 9, 9), 2)), FA.record(core(et(2026, 12, 9, 15), 3))], b, echo=lambda *x: None)
    said = []
    res = FA.merge([a, b, os.path.join(tmp, "nope")], dest, echo=said.append)
    check("d. merge: the union of both folders per day, a shared id once, a missing folder skipped with a word",
          [r["id"] for r in FA.read_day(FA.day_path(dest, "2026-12-09"))] == ["id0002", "id0003"]
          and [r["id"] for r in FA.read_day(FA.day_path(dest, "2026-12-08"))] == ["id0001"] and "no folder" in " ".join(said), (res, said))
    res = FA.merge([a, b], dest, echo=lambda *x: None)
    check("d. merging again adds nothing (idempotent)", all(v["new"] == 0 for v in res.values()), res)
    d2 = os.path.join(tmp, "dest2")
    FA.merge([a], d2, days=1, echo=lambda *x: None)
    check("d. --days 1: only the newest day file of a source", [os.path.basename(p) for p in FA.day_files(d2)] == ["2026-12-09.jsonl.gz"])
    said = []
    res = FA.merge([b], dest, max_total=10, echo=said.append)
    check("d. the repo guard: a destination already over max_total merges nothing and says so", res == {} and "SIZE GUARD" in " ".join(said), said)
    check("d. merging a folder into itself is a no-op", all(v["new"] == 0 for v in FA.merge([dest], dest, echo=lambda *x: None).values()))


# ------------------------------------------------------------------------------------------------ e
def _check(tmp):
    d = os.path.join(tmp, "chk")
    FA.add([FA.record(core(et(2026, 12, 9, 9), 1)), FA.record(core(et(2026, 12, 9, 10), 2))], d, echo=lambda *x: None)
    check("e. a clean archive passes --check", FA.check(d) == [], FA.check(d))
    rows = FA.read_day(FA.day_path(d, "2026-12-09"))
    raw = "".join(json.dumps(r) + "\n" for r in rows + [rows[0], {"id": "x", "time": et(2026, 12, 10, 9), "msg": {"a": "9918"}}])
    with gzip.open(FA.day_path(d, "2026-12-09"), "wt", encoding="utf-8") as fh:
        fh.write(raw)
    bad = " | ".join(FA.check(d))
    check("e. --check catches duplicate ids, an unsorted file, a post from another day and a leaked id",
          "duplicate" in bad and "sorted" in bad and "another ET day" in bad and "id-looking" in bad, bad)
    real = os.path.join(ROOT, "research", "feed_archive")
    files = FA.day_files(real)
    # Lead round 3: the repo is public, so nothing is committed there (the gate keeps it out); once it is private and the
    # nightly merges, whatever is committed must still pass --check and stay small.
    check("e. a committed archive (research/feed_archive, none while the repo is public) passes --check",
          not files or FA.check(real) == [], (files, FA.check(real) if files else ""))
    check("e. committed day files, if any, are small (< 1 MB each; measured ~13 KB per 12 h)",
          all(os.path.getsize(p) < 1024 * 1024 for p in files), [os.path.getsize(p) for p in files])


# ------------------------------------------------------------------------------------------------ f
def _cli_and_watch(tmp):
    dump = os.path.join(tmp, "dump.jsonl")
    with open(dump, "w", encoding="utf-8") as fh:
        for i in range(3):
            fh.write(json.dumps(core(et(2026, 12, 9, 11, i), 100 + i)) + "\n")
    d = os.path.join(tmp, "cli")
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc1 = FA.main(["--from-file", dump, "--dir", d])
        rc2 = FA.main(["--check", "--stats", "--dir", d])
    out = buf.getvalue()
    check("f. CLI --from-file archives a saved dump; --check --stats say all fine", rc1 == 0 and rc2 == 0 and "+3" in out and "all fine" in out, out)
    keep = FA.fetch
    try:
        FA.fetch = lambda topic=FA.TOPIC, since=FA.SINCE, base=FA.NTFY, **k: [core(et(2026, 12, 9, 12), 200)]
        src = os.path.join(tmp, "watch_arch")
        FA.add([FA.record(core(et(2026, 12, 9, 6), 300))], src, echo=lambda *a: None)
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = FA.main(["--fetch", "--merge", src, "--dir", d])
        ids = [r["id"] for r in FA.read_day(FA.day_path(d, "2026-12-09"))]
        check("f. CLI --fetch --merge SRC (the nightly line): fetches into --dir, then unions SRC in",
              rc == 0 and "id0200" in ids and "id0300" in ids and len(ids) == 5, (rc, ids, buf.getvalue()))
        FA.fetch = lambda *a, **k: (_ for _ in ()).throw(OSError("network down"))
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = FA.main(["--dir", d])
        check("f. a failed fetch is one line and exit 1, nothing written", rc == 1 and "fetch failed" in buf.getvalue(), buf.getvalue())

        from tools import claude_watch as W
        wd = os.path.join(tmp, "hourly")
        FA.fetch = lambda topic=FA.TOPIC, since=FA.SINCE, base=FA.NTFY, **k: (seen.update(topic=topic, base=base), [core(et(2026, 12, 9, 13), 400)])[1]
        seen = {}
        line = W.archive_feed(wd, {"feed_cfg": {"topic": "the-sites-topic", "ntfy": "https://ntfy.example"}})
        check("f. claude_watch.archive_feed: archives with the site's topic + server, one line back",
              seen == {"topic": "the-sites-topic", "base": "https://ntfy.example"} and "+1" in line
              and [r["id"] for r in FA.read_day(FA.day_path(wd, "2026-12-09"))] == ["id0400"], (seen, line))
        check("f. claude_watch.archive_feed: --offline skips (no network)", W.archive_feed(wd, {}, offline=True) == "feed archive: skipped (offline)")
        FA.fetch = lambda *a, **k: (_ for _ in ()).throw(TimeoutError("slow"))
        line = W.archive_feed(wd, {})
        check("f. claude_watch.archive_feed never raises: a failure is one line and the watch carries on",
              line.startswith("feed archive failed (TimeoutError") and "carries on" in line, line)
        FA.fetch = lambda topic=FA.TOPIC, since=FA.SINCE, base=FA.NTFY, **k: [core(et(2026, 12, 9, 14), 500)]
        post = os.path.join(ROOT, "tests", "fixtures", "truth", "pc_post.json")
        fixture_site = os.path.join(ROOT, "tests", "fixtures", "truth", "site")
        real_collect = W.collect
        try:
            W.collect = lambda *a, **k: real_collect(fixture_site, time.time(), post, offline=True, board={"accounts": [], "open_notes": []})
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = W.main(["--site", fixture_site, "--feed", post, "--out", os.path.join(tmp, "upd.json"), "--pages", os.path.join(tmp, "nopages"),
                             "--archive-dir", wd])
        finally:
            W.collect = real_collect
        check("f. claude_watch main --archive-dir: every run archives (exit 0, the Updates file still written)",
              rc == 0 and "id0500" in [r["id"] for r in FA.read_day(FA.day_path(wd, "2026-12-09"))]
              and os.path.exists(os.path.join(tmp, "upd.json")) and "feed archive" in buf.getvalue(), buf.getvalue()[-400:])
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = W.main(["--offline", "--site", fixture_site, "--feed", post, "--out", os.path.join(tmp, "upd2.json"),
                         "--pages", os.path.join(tmp, "nopages"), "--archive-dir", wd])
        check("f. claude_watch main --offline --archive-dir: archive skipped, the watch still runs", rc == 0
              and "skipped (offline)" in buf.getvalue(), buf.getvalue()[-300:])
    finally:
        FA.fetch = keep


# ------------------------------------------------------------------------------------------------ g
def _gate(tmp):
    asked = []

    def fake(answer):
        def rp(url, *a, **k):
            asked.append(url)
            if isinstance(answer, Exception):
                raise answer
            return answer
        return rp

    outside = os.path.join(tmp, "scratch_copy")
    repo = os.path.join(tmp, "a_checkout")
    os.makedirs(repo)
    git_ok = subprocess.run(["git", "init", "-q", repo], capture_output=True).returncode == 0
    inrepo = os.path.join(repo, "research", "feed_archive")
    check("g. in_repo: a folder of this checkout (even not made yet) and a folder of another git work tree are 'in a repo'; "
          "a plain temp folder is not",
          FA.in_repo(os.path.join(ROOT, "research", "feed_archive", "x")) and (FA.in_repo(inrepo) or not git_ok)
          and not FA.in_repo(outside), (git_ok, FA.git_top(inrepo), FA.git_top(outside)))
    asked.clear()
    check("g. a folder outside any checkout never asks GitHub (gate = None, no call)", FA.gate(outside, check=fake(False)) is None
          and asked == [], asked)
    check("g. inside a checkout + repo private (\"private\": true) -> writes allowed", FA.gate(inrepo, check=fake(True)) is None
          and asked == [FA.REPO_URL], asked)
    why = FA.gate(inrepo, check=fake(False))
    check("g. inside a checkout + repo public -> one line saying why, naming the repo and the scratchpad copy",
          why and "\n" not in why and "public" in why and "dcondax1-wq/Olympus" in why and "scratchpad" in why, why)
    check("g. fail closed: GitHub erroring, or any answer but True (e.g. 'yes', 1), counts as public",
          FA.gate(inrepo, check=fake(OSError("api down"))) and FA.gate(inrepo, check=fake("yes")) and FA.gate(inrepo, check=fake(1)))
    from agency.autopilot import bridge as B
    keep_rp, seen = B.repo_private, []
    try:
        B.repo_private = lambda url, opener=None: (seen.append(url), True)[1]
        check("g. the default check IS the agency-inbox gate (agency/autopilot/bridge.py repo_private) on the Olympus URL",
              FA.repo_is_private() is True and seen == ["https://github.com/dcondax1-wq/Olympus"], seen)
    finally:
        B.repo_private = keep_rp

    dump = os.path.join(tmp, "gate_dump.jsonl")
    with open(dump, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(core(et(2026, 12, 9, 16), 700)) + "\n")
    keep_f, keep_c = FA.fetch, FA._CHECK
    ghost = os.path.join(ROOT, "research", "feed_archive_gate_test_%d" % os.getpid())   # inside THIS checkout, must stay unmade
    try:
        FA.fetch = lambda topic=FA.TOPIC, since=FA.SINCE, base=FA.NTFY, **k: [core(et(2026, 12, 9, 17), 800)]
        FA._CHECK = fake(False)
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = FA.main(["--fetch", "--merge", outside, "--dir", ghost])
        out = buf.getvalue()
        ids = [r["id"] for r in FA.read_day(FA.day_path(outside, "2026-12-09"))] if FA.day_files(outside) else []
        check("g. public: the nightly line (--fetch --merge SRC --dir <repo>) fetches into SRC only, skips the merge, exit 0, "
              "one line why", rc == 0 and ids == ["id0800"] and not os.path.exists(ghost) and out.count("public") == 1
              and "merge ->" not in out, (rc, ids, out))
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc1 = FA.main(["--dir", ghost])
            rc2 = FA.main(["--from-file", dump, "--dir", ghost])
        check("g. public: a plain fetch or --from-file into the repo writes nothing (exit 0, one line each)",
              rc1 == 0 and rc2 == 0 and not os.path.exists(ghost) and buf.getvalue().count("public") == 2, buf.getvalue())
        if git_ok:
            FA._CHECK = fake(True)
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = FA.main(["--fetch", "--merge", outside, "--dir", inrepo])
            ids = [r["id"] for r in FA.read_day(FA.day_path(inrepo, "2026-12-09"))] if FA.day_files(inrepo) else []
            check("g. private: the same nightly line fetches into the checkout and merges the scratchpad copy in (scrubbed: "
                  "--check clean)", rc == 0 and ids == ["id0800"] and FA.check(inrepo) == [], (rc, ids, buf.getvalue()))
        from tools import claude_watch as W
        called = []
        FA.fetch = lambda *a, **k: (called.append(1), [])[1]
        line = W.archive_feed(ghost, {}, check=fake(False))
        check("g. claude_watch --archive-dir inside a checkout of a public repo: one line why, no fetch, nothing written",
              "public" in line and called == [] and not os.path.exists(ghost), line)
        FA.fetch = lambda topic=FA.TOPIC, since=FA.SINCE, base=FA.NTFY, **k: [core(et(2026, 12, 9, 18), 900)]
        asked.clear()
        line = W.archive_feed(outside, {}, check=fake(False))
        check("g. claude_watch --archive-dir in the scratchpad: archives as before, never asks GitHub", "+1" in line and asked == [], (line, asked))
    finally:
        FA.fetch, FA._CHECK = keep_f, keep_c
        shutil.rmtree(ghost, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
