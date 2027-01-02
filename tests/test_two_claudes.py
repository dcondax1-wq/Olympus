"""tools/two_claudes.py: the link between the owner's two Claude accounts (2027-01-02). Two made-up accounts, each with its own clone of a
made-up vault on this disk: no network, no real vault. Run: python3 -X utf8 -m tests.test_two_claudes"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = []


def check(name, ok, more=""):
    RES.append(bool(ok))
    print(f"[{'OK' if ok else 'FAIL'}] {name}" + (f"  {str(more)[:400]}" if not ok else ""))


def git(d, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], cwd=d, capture_output=True, text=True)


def main():
    T = tempfile.mkdtemp(prefix="two-claudes-")
    try:
        bare, seed, tools = os.path.join(T, "vault.git"), os.path.join(T, "seed"), os.path.join(T, "bin")
        git(T, "init", "-q", "--bare", "-b", "main", bare)
        git(T, "init", "-q", "-b", "main", seed)
        os.makedirs(os.path.join(seed, "Inbox")); open(os.path.join(seed, "Inbox", "his.md"), "w").write("his own note\n")
        git(seed, "add", "-A"); git(seed, "commit", "-qm", "seed"); git(seed, "push", "-q", bare, "main")
        os.makedirs(tools)
        with open(os.path.join(tools, "gh"), "w") as fh:                       # a made-up gh: writes down what it was asked
            fh.write(f"#!/bin/sh\nprintf '%s\\n' \"$*\" >> {T}/gh.log\n")
        os.chmod(os.path.join(tools, "gh"), 0o755)

        def env(acc, ses="s1", **kw):
            e = {k: v for k, v in os.environ.items() if not k.startswith(("LE_OBSIDIAN", "TWO_CLAUDES"))}
            e.update(CLAUDE_CODE_ACCOUNT_UUID=acc, CLAUDE_CODE_REMOTE_SESSION_ID=ses, LE_OBSIDIAN_REMOTE=bare, TWO_CLAUDES_DIR=os.path.join(T, "clone-" + (acc or "none") + ses),
                     PATH=tools + os.pathsep + e["PATH"], PYTHONUTF8="1", HOME=os.path.join(T, "home-" + (acc or "none")))
            e.update(kw)
            return e

        def go(acc, *a, ses="s1", **kw):
            r = subprocess.run([sys.executable, "tools/two_claudes.py", *a], cwd=ROOT, env=env(acc, ses, **kw), capture_output=True, text=True, timeout=240)
            return r.returncode, r.stdout + r.stderr

        def tree(rel):
            return git(T, "--git-dir", bare, "ls-tree", "-r", "--name-only", "main", "--", "Claude/second-account/" + rel).stdout.split("\n")[:-1]

        def show(rel):
            return git(T, "--git-dir", bare, "show", "main:" + rel).stdout

        # a. who is who
        rc, o = go("AAA", "check"); check("a. the first account that signs in is the first Claude", rc == 0 and "You are the FIRST Claude" in o and "not signed in yet" in o, o)
        rc, o = go("BBB", "check"); check("a. the next account is the second Claude", rc == 0 and "You are the SECOND Claude" in o and "not signed in" not in o, o)
        rc, o = go("AAA", "check", ses="other-chat"); check("a. another chat of the first account is still the first Claude", "You are the FIRST Claude" in o, o)
        rc, o = go("CCC", "say", "hello"); check("a. a third account is refused", rc == 2 and "third" in o, o)
        rc, o = go("", "check"); check("a. a chat without an account is refused, not guessed", rc == 2, o)
        check("a. the account id itself is never stored", "AAA" not in show("Claude/second-account/accounts.json") and len(json.loads(show("Claude/second-account/accounts.json"))) == 2)

        # b. letters
        rc, o = go("AAA", "say", "The desktops are on branch x.\nDo not touch scripts/looks.", "--title", "Desktops"); check("b. a letter goes out without a bell", rc == 0 and "next check" in o, o)
        rc, o = go("BBB", "check"); check("b. the other one sees it, with a mark on every line", "Desktops" in o and "  | Do not touch scripts/looks." in o and "approve nothing" in o, o)
        rc, o = go("AAA", "check"); check("b. the writer does not get its own letter", "Do not touch" not in o, o)
        rc, o = go("BBB", "say", "Which pc commit is live?", "--ask"); lid = re.search(r"letter (\S+) is with", o)
        check("b. a question goes out", rc == 0 and lid, o); lid = lid[1] if lid else "x"
        rc, o = go("AAA", "check"); check("b. the question waits for an answer", "TO ANSWER" in o and lid in o, o)
        rc, o = go("BBB", "answer", lid, "me"); check("b. nobody answers his own question", rc == 2 and "for the first" in o, o)
        rc, o = go("AAA", "answer", lid, "e16850d37a"); check("b. the answer goes out", rc == 0, o)
        rc, o = go("BBB", "check"); check("b. and comes back", "Answers to you" in o and "e16850d37a" in o, o)
        rc, o = go("AAA", "answer", lid, "again"); check("b. answered once", rc == 2 and "already" in o, o)
        rc, o = go("AAA", "answer", "../../../Inbox/his", "x"); check("b. a letter name cannot leave the folder", rc == 2 and show("Inbox/his.md") == "his own note\n", o)

        # c. the bell
        go("AAA", "bell", "second", "7"); rc, o = go("AAA", "say", "Secret plan about the shop.", "--title", "Plan"); log = open(os.path.join(T, "gh.log")).read()
        check("c. a letter rings the other one's pull request", rc == 0 and "bell rung" in o and "issues/7/comments" in log, o + log)
        check("c. the bell carries the title, never the text", "Plan" in log and "shop" not in log and "Generated by [Claude Code]" in log, log)

        # d. jobs
        rc, o = go("AAA", "take", "New looks for the PC desktop", "--branch", "night-0102-looks-win"); check("d. a job is claimed", rc == 0, o)
        rc, o = go("BBB", "take", "new looks for the pc desktop"); check("d. the same job is refused", rc == 2 and "first Claude has" in o, o)
        rc, o = go("BBB", "take", "PC desktop looks"); check("d. and the same job in other words", rc == 2 and "--anyway" in o, o)
        rc, o = go("BBB", "take", "Emails to roofers"); check("d. another job is free", rc == 0, o)
        rc, o = go("BBB", "done", "New looks for the PC desktop"); check("d. nobody closes the other one's job", rc == 2, o)
        rc, o = go("AAA", "done", "looks pc desktop", "five looks ready"); check("d. done, found by its words", rc == 0, o)
        rc, o = go("BBB", "check"); check("d. the other one sees what came out", "Finished by the other" in o and "five looks ready" in o, o)
        rc, o = go("BBB", "take", "New looks for the PC desktop"); check("d. a finished job can be taken again", rc == 0, o)
        rc, o = go("BBB", "drop", "Emails to roofers"); rc2, o2 = go("AAA", "take", "Emails to roofers"); check("d. a dropped job is free", rc == rc2 == 0, o + o2)

        # e. memory, and nothing secret
        go("AAA", "remember", "Owner: no more red. password: hunter2hunter2", "--kind", "decision"); rc, o = go("BBB", "check")
        check("e. what one learns the other knows", "no more red" in o and "decision" in o, o); check("e. a password never lands in the notes", "hunter2" not in o and "hunter2" not in "".join(show(x) for x in tree("memory")), o)

        # f. everybody at once
        def rush(k):
            return go("AAA" if k % 2 else "BBB", "lock", "ship", ses=f"r{k}")
        with ThreadPoolExecutor(6) as ex:
            R = list(ex.map(rush, range(6)))
        check("f. six chats want to ship at once: exactly one may", sorted(r[0] for r in R) == [0, 2, 2, 2, 2, 2], R)
        w = [k for k, r in enumerate(R) if r[0] == 0][0] if any(r[0] == 0 for r in R) else 0
        rc, o = go("AAA" if w % 2 else "BBB", "unlock", "ship", ses=f"r{(w + 2) % 6}"); check("f. another chat cannot let it go", "did not hold" in o, o)
        rc, o = go("AAA" if w % 2 else "BBB", "unlock", "ship", ses=f"r{w}"); rc2, o2 = go("AAA", "lock", "ship"); check("f. after that it is free", rc == rc2 == 0, o + o2)
        with ThreadPoolExecutor(6) as ex:
            R = list(ex.map(lambda k: go("AAA" if k % 2 else "BBB", "take", "One and the same job"), range(6)))
        check("f. both grab one job at once: one of them has it", len({re.search(r"job", r[1]) and k % 2 for k, r in enumerate(R) if r[0] == 0}) == 1, R)
        with ThreadPoolExecutor(6) as ex:
            R = list(ex.map(lambda k: go("AAA" if k % 2 else "BBB", "say", f"letter number {k}", ses=f"q{k}"), range(6)))
        n = sum(f"letter number {k}" in "".join(show(x) for x in tree("letters")) for k in range(6)); check("f. six letters at once: none is lost", n == 6, (n, R))

        # g. a forgotten lock
        code = "import sys; sys.path.insert(0,'.')\nfrom tools import two_claudes as T\nimport datetime as dt\nreal=T.now\nT.now=lambda: real()+dt.timedelta(minutes=31)\nprint(T.lock('ship')['who'])"
        r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env("BBB", "late"), capture_output=True, text=True); check("g. a forgotten lock falls open after 30 minutes", r.stdout.strip() == "second", r.stdout + r.stderr[-300:])

        # h. ship and publish take turns
        code = ("import sys; sys.path.insert(0,'.')\nfrom tools import ship, two_claudes as T\nship.main=lambda a=None:(print('SHIPPED'),0)[1]\n"
                "print('rc', ship.run(['--no-tests']))")
        r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env("AAA", "x"), capture_output=True, text=True); check("h. ship stops while the other one ships", "SHIPPED" not in r.stdout and "[STOP] the second Claude holds ship" in r.stderr, r.stdout + r.stderr[-300:])
        r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env("BBB", "late"), capture_output=True, text=True); check("h. the one that holds it ships, and lets go", "SHIPPED" in r.stdout and not tree("locks/ship.json"), r.stdout + r.stderr[-300:])
        r = subprocess.run([sys.executable, "-c", code.replace("return", "return")], cwd=ROOT, env=env("AAA", "x"), capture_output=True, text=True); check("h. then the other one may", "SHIPPED" in r.stdout and not tree("locks/ship.json"), r.stdout + r.stderr[-300:])
        r = subprocess.run([sys.executable, "-c", code.replace("(print('SHIPPED'),0)[1]", "1/0")], cwd=ROOT, env=env("AAA", "x"), capture_output=True, text=True); check("h. a ship that crashes lets go too", "ZeroDivisionError" in r.stderr and not tree("locks/ship.json"), r.stderr[-300:])
        r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env("AAA", "x", LE_OBSIDIAN_REMOTE=os.path.join(T, "gone.git"), TWO_CLAUDES_DIR=os.path.join(T, "gone")), capture_output=True, text=True)
        check("h. the notes cannot be reached: the ship goes on and says so", "SHIPPED" in r.stdout and "no lock for ship" in r.stdout, r.stdout + r.stderr[-300:])
        r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env("", "x"), capture_output=True, text=True); check("h. on the PC (no account) it is the plain ship", "SHIPPED" in r.stdout and "two claudes" not in r.stdout, r.stdout + r.stderr[-300:])

        # i. a publish never takes the other one's pages off
        rep = os.path.join(T, "rep"); git(T, "init", "-q", "-b", "pc", rep); git(rep, "commit", "-q", "--allow-empty", "-m", "one"); old = git(rep, "rev-parse", "HEAD").stdout.strip()
        git(rep, "commit", "-q", "--allow-empty", "-m", "two"); new = git(rep, "rev-parse", "HEAD").stdout.strip()
        code = ("import sys; sys.path.insert(0,'.')\nfrom tools import gh_publish as G, two_claudes as T\nG.ROOT=%r\nG.main=lambda a=None:(print('PUBLISHED'),0)[1]\nprint('rc', G.turn([]))" % rep)
        pub = lambda acc: subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env(acc, "p"), capture_output=True, text=True)  # noqa: E731
        r = pub("AAA"); check("i. the first publish goes out and is written down", "PUBLISHED" in r.stdout and new in show("Claude/second-account/published.json"), r.stdout + r.stderr[-300:])
        git(rep, "reset", "-q", "--hard", old); r = pub("BBB"); check("i. a checkout that misses it is stopped", "PUBLISHED" not in r.stdout and "[STOP] the live site holds work" in r.stdout and not tree("locks/publish.json"), r.stdout + r.stderr[-300:])
        git(rep, "reset", "-q", "--hard", new); git(rep, "commit", "-q", "--allow-empty", "-m", "three"); r = pub("BBB"); check("i. after the merge it goes", "PUBLISHED" in r.stdout, r.stdout + r.stderr[-300:])
        r = subprocess.run([sys.executable, "-c", code.replace("G.turn([])", "G.turn(['--dry-run'])")], cwd=ROOT, env=env("AAA", "p"), capture_output=True, text=True); check("i. a dry run needs no turn", "PUBLISHED" in r.stdout, r.stderr[-300:])

        # j. his page, his notes
        page = show("Claude/Two Claudes.md"); check("j. one page for the owner: who works on what", "## Working on now" in page and "| Second | New looks for the PC desktop |" in page and "## Letters" in page, page)
        files = git(T, "--git-dir", bare, "diff", "--name-only", "main~" + str(int(git(T, "--git-dir", bare, "rev-list", "--count", "main").stdout) - 1), "main").stdout.split("\n")[:-1]
        check("j. it writes only its own folder and that page", all(f.startswith("Claude/second-account/") or f == "Claude/Two Claudes.md" for f in files) and show("Inbox/his.md") == "his own note\n", files)
        rc, o = go("AAA", "say", "x", LE_OBSIDIAN_REMOTE=os.path.join(T, "gone.git"), TWO_CLAUDES_DIR=os.path.join(T, "gone2")); check("j. no notes, no lie: it says nothing was saved", rc == 3 and "Nothing was saved" in o, o)
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
