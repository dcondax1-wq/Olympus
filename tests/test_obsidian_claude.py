"""Claude's side of the private Obsidian vault (tools/obsidian_claude.py) + the new parts in ZEUS Brain (tools/obsidian_parts.py). No network:
a local bare repo stands in for the private obsidian-vault repo.

  a. log appends to Claude/Log/<day>.md, makes Claude Home, commits + pushes; the same entry twice stays one
  b. links only to notes that exist; no link inside a link, a code word or a URL
  c. never touches Inbox/, MONEY.md, a note of the owner or a note it did not make (also when it has the name Claude uses)
  d. scrub: no key, email or account id reaches the vault
  e. read (Home, 2 days, his new notes, not his old ones), ask (best 5, title first), state (12 entries, STATE.md's order)
  f. soft failures: unreachable vault = one line, the entry is kept and written by the next run; two chats at once lose nothing
  g. the parts of Olympus: 5 hub notes linked from ZEUS Home, at most 60 notes, every link resolves, nothing private, same bytes twice,
     no files = no notes; Claude's pages on ZEUS Home only in the vault that has them

    python -X utf8 -m tests.test_obsidian_claude
"""
from __future__ import annotations

import os
os.environ["TWO_CLAUDES"] = "0"                          # the entries here name no Claude, whoever runs the test
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools import obsidian_brain as OB  # noqa: E402
from tools import obsidian_claude as OC  # noqa: E402
from tools import obsidian_parts as PT  # noqa: E402
from tools import obsidian_push as OP  # noqa: E402
from tests.test_obsidian_brain import fixture  # noqa: E402
from tests.test_obsidian_push import git, rd, wr  # noqa: E402

RES = []
ENV = ("LE_OBSIDIAN_REMOTE", "LE_OBSIDIAN_DIR", "LE_OBSIDIAN_REPO", "LE_OBSIDIAN")
STATE = "# STATE\nread first\n\n" + "".join(f"- **12-{25 - i:02d} ~10:00 ET, THING {i} LIVE:** did {i}, see [[nowhere]].\n  - more on {i}\n" for i in range(8)) \
    + "".join(f"Updated 2026-12-{16 - i:02d} ~09:00 ET (old chat): OLD {i} about ATLAS.\n" for i in range(8)) + "\n## Waiting on the owner\n1. Turn the PC on\n2. Say yes or no\n"


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("  PASS " if ok else "  FAIL ") + name + ("" if ok else f"   -> {str(info)[:400]}"))


def links(text):
    return {m.split("|")[0].split("#")[0].rstrip("\\") for m in re.findall(r"\[\[([^\]]+)\]\]", text)}


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="obs_claude_")
    old = {k: os.environ.get(k) for k in ENV}
    q = lambda *_: None  # noqa: E731
    try:
        src, bare = os.path.join(tmp, "src"), os.path.join(tmp, "vault.git")
        fixture(src)
        wr(os.path.join(src, "STATE.md"), STATE)
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", bare], check=True)
        os.environ.update(LE_OBSIDIAN_REMOTE=bare, LE_OBSIDIAN_DIR=os.path.join(tmp, "cache"), LE_OBSIDIAN_REPO="someone/obsidian-vault")
        os.environ.pop("LE_OBSIDIAN", None)
        OP.push(root=src, say=q)
        phone = os.path.join(tmp, "phone")
        git(tmp, "clone", "-q", bare, phone)
        wr(os.path.join(phone, "Inbox", "Gym plan.md"), "# Gym\n\nsquat 3x5 on Mondays\n")
        wr(os.path.join(phone, "Claude", "MONEY.md"), "# MONEY\n\nmine\n")
        git(phone, "add", "-A")
        git(phone, "commit", "-q", "-m", "vault backup")
        git(phone, "push", "-q", "origin", "main")
        show = lambda rel: git(bare, "show", f"main:{rel}")  # noqa: E731
        commits = lambda: len(git(bare, "log", "--format=%H", "main").splitlines())  # noqa: E731
        notes = OC.titles(phone)
        dname = next(n for n in sorted(notes) if n.startswith("Day 2026-"))

        # a + b
        r = OC.log(f"Built the thing for ATLAS and Zlarior on {dname[4:]}. See `ATLAS` and https://x.y/ATLAS and [[Not A Note|that]].", title="First thing", next_="check ZEUS Lessons",
                   ask_="Keep it?", decided="Yes to the first", day="2026-12-25", time="09:05", root=src, say=q)
        t1 = show("Claude/Log/2026-12-25.md")
        check("a. log writes the day's file with its marker, commits and pushes", r.get("ok") and r.get("committed") and OC.MARK in t1 and "## 09:05 ET · First thing" in t1, (r, t1))
        OC.log("Second piece of work", day="2026-12-25", time="10:00", root=src, say=q)
        t2 = show("Claude/Log/2026-12-25.md")
        check("a. a second log is appended below, the first stays word for word", t2.startswith(t1) and "## 10:00 ET · Second piece of work" in t2, t2)
        n = commits()
        r3 = OC.log("Second piece of work", day="2026-12-25", time="10:00", root=src, say=q)
        check("a. the same entry twice stays one (no new commit)", r3.get("ok") and commits() == n and show("Claude/Log/2026-12-25.md") == t2, r3)
        h = show("Claude/Claude Home.md")
        check("a. Claude Home: the day, the open question, the decision, what waits, ZEUS Home and MONEY", all(x in h for x in (
            "[[Claude/Log/2026-12-25|Fri Dec 25 2026]]: First thing; Second piece of work", "Keep it?", "Yes to the first", "Turn the PC on", "[[ZEUS Home]]", "[[Claude/MONEY|MONEY]]")), h)
        have = {os.path.basename(x)[:-3] for x in git(bare, "ls-tree", "-r", "--name-only", "-z", "main").split("\0") if x.endswith(".md")}
        full = {x[:-3] for x in git(bare, "ls-tree", "-r", "--name-only", "-z", "main").split("\0") if x.endswith(".md")}
        dj = os.path.join(src, "tools", "web_public", "business", "decisions.json")
        keep = rd(dj) if os.path.isfile(dj) else None
        wr(dj, '{"items": [], "todo": [{"what": "Leave the PC on", "by": "until 4 PM", "do": "Nothing", "until": "2999-01-01"}, {"what": "Too late", "until": "2020-01-01"}]}')
        w8 = OC.waiting(src)
        wr(dj, keep) if keep is not None else os.remove(dj)
        check("a. what waits for him = the one to-do list, past items left out", len(w8) == 1 and w8[0].startswith("**Leave the PC on** (until 4 PM). Nothing."), w8)
        lk = OC.linkify('the atlas of ATLAS, "ATLAS he said"', {"atlas": "a", "ATLAS": "b"}, quotes=False)
        check("b. a one-word small-letter file name is not linked, his quoted words stay as he said them", lk.endswith('"ATLAS he said"') and lk.count("[[") == 1, lk)
        bad = {x for x in links(t2) | links(h) if x not in have and x not in full}
        check("b. every link goes to a note that exists; the named notes are linked", not bad and {"ATLAS", "Zlarior (LIT)", dname, "ZEUS Lessons"} <= links(t1), (bad, links(t1)))
        check("b. no link inside code, a URL, or to a note that is not there", "`ATLAS`" in t1 and "https://x.y/ATLAS" in t1 and "Not A Note" not in t1 and "that." in t1 and t1.count("[[ATLAS]]") == 1, t1)

        # c
        git(phone, "pull", "-q", "origin", "main")
        changed = [x for c in git(bare, "log", "--format=%H", "--grep=^claude:", "main").split() for x in git(bare, "show", "--name-only", "--format=", c).splitlines()]
        check("c. Claude's commits touch only its own files; Inbox and MONEY.md stay byte for byte",
              changed and all(x.strip('"').startswith("Claude/") and "MONEY" not in x for x in changed) and rd(os.path.join(phone, "Inbox", "Gym plan.md")) == "# Gym\n\nsquat 3x5 on Mondays\n"
              and rd(os.path.join(phone, "Claude", "MONEY.md")) == "# MONEY\n\nmine\n", changed)
        work = os.path.join(tmp, "work")
        shutil.copytree(phone, work, ignore=shutil.ignore_patterns(".git"))
        his = "# his own page with my name\n"
        wr(os.path.join(work, "Claude", "Log", "2026-12-20.md"), his)
        says = []
        rx = OC.log("x y z", day="2026-12-20", time="08:00", repo_dir=work, no_push=True, root=src, say=says.append)
        check("c. a note it did not make is left alone, one soft line", not rx.get("ok") and rd(os.path.join(work, "Claude", "Log", "2026-12-20.md")) == his and len(says) == 1, (rx, says))
        check("c. mine() refuses everything outside Claude/", not any(OC.mine(work, x) for x in ("Inbox/new.md", "Claude/../Inbox/new.md", "ZEUS Brain/ZEUS Home.md", "Claude/MONEY.md", "x.md"))
              and OC.mine(work, "Claude/New page.md"))
        os.remove(os.path.join(work, "Claude", "Log", "2026-12-20.md"))

        # d
        OC.log("mail owner.private@example.com key ghp_abcdefghijklmnopqrstuvwxyz0123456789 acct MFFU-123456789", title="to owner.private@example.com", next_="use sk-abcdefghijklmnop1234", day="2026-12-24", time="08:00",
               root=src, say=q)
        allc = show("Claude/Log/2026-12-24.md") + show("Claude/Claude Home.md")
        check("d. scrub: no email, key or account id in the log or on Claude Home", "[email]" in allc and not re.search(r"owner\.private|ghp_abc|123456789|sk-abc", allc), allc)

        # 12-28: an answered question leaves the open list (his Home still asked things he had answered days before)
        OC.log("Asked", day="2026-12-23", time="09:00", ask_="Which look for ATLAS, 1 or 2?", root=src, say=q)
        OC.log("Asked more", day="2026-12-23", time="09:30", ask_="Which color?", root=src, say=q)
        had = show("Claude/Claude Home.md").split("## What you decided")[0]
        OC.log("He picked", day="2026-12-24", time="09:00", answered="which look for ATLAS | something never asked", root=src, say=q)
        now = show("Claude/Claude Home.md").split("## What you decided")[0]
        check("e. an answered question leaves 'Open questions', the others stay, the day's log keeps it", "Which look for" in had and "Which look for" not in now and "Which color?" in now and "Keep it?" in now
              and "Which look for" in show("Claude/Log/2026-12-23.md") and "**Answered:** " in show("Claude/Log/2026-12-24.md"), now)

        # e
        OC.log("An old day", day="2026-12-20", time="08:00", root=src, say=q)
        rs = OC.write(state=True, root=src, say=q)
        s = show("Claude/State now.md")
        check("e. state: the 12 top entries in STATE.md's order with their sub-lines, no dead link", rs.get("entries") == 12 and s.index("THING 0") < s.index("THING 7") < s.index("OLD 0") < s.index("OLD 3") and "OLD 4" not in s
              and "more on 7" in s and "[[nowhere" not in s and OC.MARK in s, s[:600])
        out = []
        rr = OC.read(say=out.append)
        txt = "\n".join(out)
        check("e. read: Home, the last 2 days, his new note; not the third day", rr.get("ok") and "# Claude Home" in txt and "What Claude did, Fri Dec 25 2026" in txt and "What Claude did, Thu Dec 24 2026" in txt
              and "What Claude did, Sun Dec 20" not in txt and "Inbox/Gym plan.md (new)" in txt and "made-by" not in txt, txt[-900:])
        OP.mark_read(say=q)
        out = []
        OC.read(say=out.append)
        check("e. read: a note marked read is not shown again", "His new notes: none" in "\n".join(out), out[-3:])
        res = OC.ask("gym squat", say=q)
        out = []
        res2 = OC.ask("atlas", say=out.append)
        check("e. ask: finds his note first, title before text, at most 5, with lines", res and res[0][1] == "Inbox/Gym plan.md" and "squat" in " ".join(res[0][2]) and res2 and "ATLAS" in res2[0][1]
              and len(res2) <= 5 and out[0].startswith("1. "), (res, [x[:2] for x in res2]))
        check("e. ask: nothing found, one line; only small words, one line", OC.ask("zzqqxx", say=q) == [] and OC.ask("what is the", say=q) == [])

        # f
        other = os.path.join(tmp, "other")
        git(tmp, "clone", "-q", bare, other)
        real, hit = OP._commit_push, []

        def race(d, branch, paths, msg):
            if not hit:                                    # another chat logs the same day between our checkout and our push
                hit.append(1)
                p = os.path.join(other, "Claude", "Log", "2026-12-25.md")
                wr(p, rd(p) + "\n## 11:00 ET · The other chat\n\nits work\n")
                git(other, "commit", "-q", "-am", "claude: log 2026-12-25")
                git(other, "push", "-q", "origin", "main")
            return real(d, branch, paths, msg)
        OP._commit_push = race
        try:
            rf = OC.log("My work in the race", day="2026-12-25", time="11:01", root=src, say=q)
        finally:
            OP._commit_push = real
        t = show("Claude/Log/2026-12-25.md")
        check("f. two chats at once: both entries are in the file", rf.get("ok") and "The other chat" in t and "My work in the race" in t and "<<<<" not in t, (rf, t[-500:]))
        os.environ["LE_OBSIDIAN_REMOTE"] = os.path.join(tmp, "nope.git")
        says = []
        ru = OC.log("Written while offline, mail a.b@example.com", day="2026-12-25", time="12:00", root=src, say=says.append)
        kept = rd(OC.pending_path())
        check("f. unreachable: one line, no exception, the entry is kept (scrubbed)", not ru.get("ok") and len(says) == 1 and "not reachable" in says[0] and "offline" in kept and "a.b@example.com" not in kept, (ru, says))
        out = []
        OC.read(say=out.append)
        check("f. read still works from the copy on this machine", "# Claude Home" in "\n".join(out) and "copy on this machine" in out[0], out[:1])
        os.environ["LE_OBSIDIAN_REMOTE"] = bare
        OC.write(state=True, root=src, say=q)
        check("f. the next run writes the kept entry and clears it", "Written while offline" in show("Claude/Log/2026-12-25.md") and not os.path.isfile(OC.pending_path()))
        check("f. main() ends with 0 on every command, also without words", all(OC.main(a + ["--repo-dir", tmp]) == 0 for a in (["read"], ["ask"], ["log"], ["state"])))

        # h. jobs he hands over through JARVIS (jarvis/jobs.js): read() shows them, job answers, his other notes stay his
        git(phone, "pull", "-q", "origin", "main")
        jn = "2026-12-30 2220 make three logo ideas"
        wr(os.path.join(phone, "Jobs for Claude", jn + ".md"), '---\ntags:\n  - job\nmade-by: "olympus_journal"\ndate: "2026-12-30"\n---\n# Make three logo ideas\n\nHe told JARVIS on 2026-12-30 at 22:20 ET, in his own words:\n\n> make three logo ideas\n\nstate: waiting\n')
        wr(os.path.join(phone, "Jobs for Claude", "my own list.md"), "# mine\n\n> not a job\n")
        git(phone, "add", "-A"), git(phone, "commit", "-q", "-m", "job"), git(phone, "push", "-q", "origin", "main")
        says = []
        OC.read(say=says.append)
        t = "\n".join(says)
        check("h. read shows the job in his words, and not his own note as a job", "Jobs he handed over through JARVIS: 1" in t and f"{jn} (waiting): make three logo ideas" in t and "my own list (waiting)" not in t, t[-900:])
        for args, st in ((["1"], "working"), (["three logo"], "done")):
            OC.write({"day": "2026-12-31", "job": args[0], "state": st, "what": f"{st}: three logos on [[Agency]]."}, root=src, say=q)
        t = show(f"Claude/Jobs/{jn}.md")
        check("h. the answer has the same name, the newest state, and is Claude's note", "state: done" in t and "state: working" not in t and OC.MARK in t and "three logos" in t, t)
        says = []
        OC.read(say=says.append)
        check("h. a finished job is not shown again; nothing of his was changed", "Jobs he handed over" not in "\n".join(says) and "state: waiting" in show(f"Jobs for Claude/{jn}.md"), says[-6:])
        r = OC.write({"day": "2026-12-31", "job": "no such job", "state": "done", "what": "x"}, root=src, say=q)
        check("h. an answer to nothing is one soft line, and is not kept (it would block every later entry)", not r.get("ok") and not OB.read_jsonl(OC.pending_path()), r)

        # g. the parts of Olympus, from the real files
        b = OB.Brain(ROOT)
        notes = b.build()
        made = {r: t for r, t in notes.items() if os.path.basename(r)[:-3] in b.parts.made}
        hubs = ["ZEUS Kalshi Lab", "ZEUS Deep Field", "ZEUS Data hubs", "ZEUS Order flow", "ZEUS JARVIS"]
        check("g. five hub notes, each linked from ZEUS Home", all(x + ".md" in notes and x in links(notes["ZEUS Home.md"]) for x in hubs), [x for x in hubs if x + ".md" not in notes])
        check(f"g. {len(made)} new notes, at most {PT.MAX_NOTES}", 20 <= len(made) <= PT.MAX_NOTES)
        dead = {(r, x) for r, t in made.items() for x in links(t) if x not in b.names}
        check("g. every link in them resolves, and each note links back to a hub", not dead and all(links(t) for t in made.values()), sorted(dead)[:5])
        priv = [r for r, t in made.items() if re.search(r"(?i)blitz|bankroll|@[a-z]+\.com|\bMFFU-?\d", t) or chr(8212) in t]
        check("g. nothing private in them: no hidden bot, no bankroll, no email, no account id; no long dash", not priv, priv)
        import json
        flow = json.load(open(os.path.join(ROOT, PT.FLOW, "KNOWLEDGE.json"), encoding="utf-8"))
        reg = json.load(open(os.path.join(ROOT, PT.REGISTRY), encoding="utf-8"))
        check("g. the numbers are the files' numbers", f"{len(flow['findings'])} findings" in notes["ZEUS Order flow.md"] and f"{len(reg['hubs'])} hubs" in notes["ZEUS Data hubs.md"])
        check("g. deterministic: the same bytes twice", OB.Brain(ROOT).build() == notes)
        e = OB.Brain(src)
        en = e.build()
        check("g. no files, no notes, no empty heading on Home", not e.parts.made and "The parts of Olympus" not in en["ZEUS Home.md"])
        check("g. Claude's pages are on ZEUS Home only in a vault that has them (never the public one)", "## Claude" not in notes["ZEUS Home.md"] and not os.path.isdir(os.path.join(ROOT, "vault", "Claude")))
        OP.push(root=src, say=q)
        zh = show("ZEUS Brain/ZEUS Home.md")
        check("g. in the private vault ZEUS Home links Claude Home, State now and MONEY", all(f"[[Claude/{x}|{x}]]" in zh for x in ("Claude Home", "State now", "MONEY")), zh[-500:])
        cm = rd(os.path.join(ROOT, "CLAUDE.md"))
        check("g. the rule for every chat is in CLAUDE.md", "tools/obsidian_claude.py read" in cm and "obsidian_claude.py log" in cm and "obsidian_claude.write(" in rd(os.path.join(ROOT, "tools", "learn_night.py")))
    finally:
        for k, v in old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
