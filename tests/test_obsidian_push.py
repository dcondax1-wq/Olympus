"""ZEUS Brain to the iPhone (tools/obsidian_push.py): a local bare repo stands in for the private obsidian-vault repo. No network.

  a. first run builds the brain into a fresh clone, commits "brain: data to <day>" and pushes; .obsidian look + Inbox start note
  b. second run is a no-op (no new commit); --dry-run commits nothing
  c. the owner's Inbox note, a note outside ZEUS Brain and his own .obsidian settings are never touched
  d. a new owner note (pushed by "the phone") shows once in the board block, not after mark_read; an edit shows again
  e. scrub: planted emails / keys / account ids never reach the vault or the board block
  f. soft failures: unreachable repo = one line, ok False, no exception; board block quiet line; the learn_night + board hooks

    python -X utf8 -m tests.test_obsidian_push
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools import obsidian_brain as OB  # noqa: E402
from tools import obsidian_push as OP  # noqa: E402
from tests.test_obsidian_brain import fixture  # noqa: E402

RES = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("  PASS " if ok else "  FAIL ") + name + ("" if ok else f"   -> {str(info)[:300]}"))


def git(cwd, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a], cwd=cwd,
                          capture_output=True, text=True).stdout.strip()


def rd(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read()


def wr(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="obs_push_")
    old_env = {k: os.environ.get(k) for k in ("LE_OBSIDIAN_REMOTE", "LE_OBSIDIAN_DIR", "LE_OBSIDIAN_REPO", "LE_OBSIDIAN")}
    try:
        src = os.path.join(tmp, "src")
        fixture(src)
        bare = os.path.join(tmp, "vault.git")
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", bare], check=True)
        os.environ["LE_OBSIDIAN_REMOTE"] = bare
        os.environ["LE_OBSIDIAN_DIR"] = os.path.join(tmp, "cache")
        os.environ["LE_OBSIDIAN_REPO"] = "someone/obsidian-vault"
        os.environ.pop("LE_OBSIDIAN", None)
        say = []

        # a. first run on an EMPTY repo: writes + pushes
        r = OP.push(root=src, say=say.append)
        log = git(bare, "log", "--format=%s", "main")
        files = git(bare, "ls-tree", "-r", "--name-only", "main").splitlines()
        check("a. first run commits and pushes the brain", r.get("ok") and r.get("committed") and log.startswith("brain: data to 2026-11-"), (r, log, say))
        check("a. the brain, the .obsidian look and the Inbox start note are in the repo",
              "ZEUS Brain/ZEUS Home.md" in files and ".obsidian/app.json" in files and "Inbox/ZEUS Inbox - start here.md" in files
              and f"{OB.SUB}/{OB.MANIFEST}" in files, files[:10])

        # b. second run straight after: no-op
        n0 = len(git(bare, "log", "--format=%H", "main").splitlines())
        r2 = OP.push(root=src, say=say.append)
        check("b. second run is a no-op (no new commit)", r2.get("ok") and not r2.get("committed")
              and len(git(bare, "log", "--format=%H", "main").splitlines()) == n0, r2)

        # the phone: a clone where the owner writes
        phone = os.path.join(tmp, "phone")
        git(tmp, "clone", "-q", bare, phone)
        wr(os.path.join(phone, "Inbox", "Gym plan.md"), "# Gym\n\nsquat 3x5, mail me at owner.private@example.com\n")
        wr(os.path.join(phone, "Claude", "MONEY.md"), "Claude's own private page\n")   # 2026-12-24: never listed as an owner note
        wr(os.path.join(phone, "Ideas", "Trade idea.md"), "Skip Fridays? key ghp_abcdefghijklmnopqrstuvwxyz0123456789 acct MFFU-123456789\n")
        wr(os.path.join(phone, ".obsidian", "app.json"), '{"mine": true}\n')
        git(phone, "add", "-A")
        git(phone, "commit", "-q", "-m", "vault backup")
        git(phone, "push", "-q", "origin", "main")
        rb = OP.push(root=src, say=say.append)       # Home now links his Inbox note: one brain commit on top of the phone's
        check("b. after the phone's push the brain commits on top (Home links the new Inbox note), no conflict",
              rb.get("ok") and rb.get("committed") and "[[Gym plan]]" in git(bare, "show", "main:ZEUS Brain/ZEUS Home.md"), rb)
        n_after = len(git(bare, "log", "--format=%H", "main").splitlines())
        dl = []
        r3 = OP.push(root=src, dry_run=True, say=dl.append)
        check("b. --dry-run prints and commits nothing", r3.get("ok") and r3.get("dry_run") and dl and
              len(git(bare, "log", "--format=%H", "main").splitlines()) == n_after, (r3, dl))

        # c. a real change: the brain updates, the owner's files stay byte for byte
        wr(os.path.join(src, "STATE.md"), "# STATE\n\nLive: Zlarior. Updated.\n")
        r4 = OP.push(root=src, say=say.append)
        git(phone, "pull", "-q", "origin", "main")
        check("c. a changed input commits once more", r4.get("committed"), r4)
        check("c. the owner's Inbox note, his note outside ZEUS Brain and his .obsidian settings are untouched",
              rd(os.path.join(phone, "Inbox", "Gym plan.md")).startswith("# Gym\n\nsquat 3x5")
              and rd(os.path.join(phone, "Ideas", "Trade idea.md")).startswith("Skip Fridays?")
              and rd(os.path.join(phone, ".obsidian", "app.json")) == '{"mine": true}\n'
              and "Updated." in rd(os.path.join(phone, "ZEUS Brain", "ZEUS State.md")))
        last = git(bare, "show", "--name-only", "--format=", "main").splitlines()
        check("c. the brain commit only touched ZEUS Brain/, the map of the notes and their words", last and all(p.startswith("ZEUS Brain/") or p in (".olympus/map.json", ".olympus/words.json") for p in last), last)

        # d. the owner's notes reach Claude once
        bl = OP.board_lines()
        txt = "\n".join(bl)
        check("d. board block lists the 2 new owner notes", bl[0].startswith("OWNER OBSIDIAN NOTES (new): 2") and "Inbox/Gym plan.md (new)" in txt
              and "Ideas/Trade idea.md (new)" in txt and "ZEUS Brain" not in txt and "MONEY" not in txt and "start here" not in txt, bl)
        check("e. scrub: no email, key or account id in the board block",
              "owner.private@example.com" not in txt and "ghp_abc" not in txt and "123456789" not in txt and "[email]" in txt, txt)
        m = OP.mark_read(say=say.append)
        check("d. mark_read marks 2 and pushes .claude_read.json", m.get("ok") and m.get("marked") == 2
              and git(bare, "log", "-1", "--format=%s", "main") == "claude: read 2 owner notes", (m, say[-3:]))
        check("d. after mark_read: none new", OP.board_lines() == ["OBSIDIAN  phone notes: none new"], OP.board_lines())
        git(phone, "pull", "-q", "origin", "main")
        wr(os.path.join(phone, "Inbox", "Gym plan.md"), "# Gym\n\nsquat 3x5, deadlift 1x5\n")
        git(phone, "commit", "-q", "-am", "vault backup")
        git(phone, "push", "-q", "origin", "main")
        bl2 = OP.board_lines()
        check("d. an edited note shows again as changed (only that one)", bl2[0].endswith(": 1") and "Inbox/Gym plan.md (changed)" in bl2[1], bl2)
        r5 = OP.push(root=src, say=say.append)
        only = git(bare, "show", "--name-only", "--format=", "main").split() if r5.get("committed") else []
        check("d. a push after the phone's edit changes no note (at most the map and the words are drawn again)", r5.get("ok") and not r5.get("wrote") and set(only) <= {".olympus/map.json", ".olympus/words.json"}, (r5, only))
        r6 = OP.push(root=src, say=say.append)
        check("d. and the next one is a no-op", r6.get("ok") and not r6.get("committed"), r6)

        # e. scrub in the vault itself (fixture plants an email, a ghp_ key, MFFU ids)
        allv = "\n".join(rd(os.path.join(dp, f)) for dp, _, fs in os.walk(os.path.join(phone, "ZEUS Brain")) for f in fs if f.endswith(".md"))
        check("e. scrub: no planted email / key / account id in the pushed brain",
              "owner.private@example.com" not in allv and "ghp_abcdefghijklmnop" not in allv and "MFFU-123456789" not in allv)

        # f. soft failures
        os.environ["LE_OBSIDIAN_REMOTE"] = os.path.join(tmp, "nope.git")
        os.environ["LE_OBSIDIAN_DIR"] = os.path.join(tmp, "cache2")
        fl = []
        rf = OP.push(root=src, say=fl.append)
        check("f. unreachable repo: one line, ok False, no exception", rf.get("ok") is False and len(fl) == 1 and "not reachable" in fl[0]
              and "add_repo" in fl[0], (rf, fl))
        bq = OP.board_lines()
        check("f. board block: one quiet line when unreachable; nothing when offline or LE_OBSIDIAN=0",
              len(bq) == 1 and bq[0].startswith("OBSIDIAN  phone notes: vault repo") and OP.board_lines(offline=True) == [], bq)
        os.environ["LE_OBSIDIAN"] = "0"
        check("f. LE_OBSIDIAN=0 turns the block off", OP.board_lines() == [])
        check("f. --repo-dir that is not a checkout: soft", OP.push(repo_dir=tmp, say=lambda *_: None).get("ok") is False)
        check("f. default repo name, no token in code", OP.DEFAULT_REPO == "dcondax1-wq/obsidian-vault" and "token" not in rd(os.path.join(ROOT, "tools", "obsidian_push.py")).lower().replace("no token in code", ""))
        ln = rd(os.path.join(ROOT, "tools", "learn_night.py"))
        bd = rd(os.path.join(ROOT, "tools", "board.py"))
        check("f. hooks: learn_night pushes after the vault rebuild (skippable); board read shows the block; note --obsidian-answered",
              ln.index("obsidian_push.push(") > ln.index("obsidian_brain.build(") and '"obsidian"' in ln
              and "OP.board_lines(" in bd and "--obsidian-answered" in bd and "OP.mark_read()" in bd)
    finally:
        for k, v in old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
