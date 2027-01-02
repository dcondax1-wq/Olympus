"""ZEUS Brain to the owner's iPhone: push the brain into his PRIVATE GitHub repo `obsidian-vault`, read his phone notes back.

The iPhone clones that repo with Obsidian's free Git community plugin (docs/OBSIDIAN.md); no PC, no iCloud, no paid Sync.

    python tools/obsidian_push.py                      build ZEUS Brain into the vault repo, commit "brain: data to <day>", push
    python tools/obsidian_push.py --dry-run            only print what would change (nothing committed or pushed)
    python tools/obsidian_push.py --repo-dir PATH      use this checkout instead of the cache clone
    python tools/obsidian_push.py --inbox              the owner's notes added or changed since Claude last read them
    python tools/obsidian_push.py --mark-read          mark them read (.claude_read.json at the vault root, committed + pushed)
    python tools/board.py read                         shows the same as an "OWNER OBSIDIAN NOTES (new)" block
    python tools/board.py note "..." --answers all --obsidian-answered     answer + mark the phone notes read

Repo: env LE_OBSIDIAN_REPO (owner/name, default dcondax1-wq/obsidian-vault); LE_OBSIDIAN_REMOTE overrides the whole URL
(tests: a local bare repo); LE_OBSIDIAN_DIR the cache checkout; LE_OBSIDIAN=0 turns the board block off. No token in code:
the cloud reaches the repo through the session's git proxy once it is attached (add_repo), the PC through its own git login.

What it writes in the vault repo: `ZEUS Brain/` (tools/obsidian_brain.py's builder and rules: deterministic, scrub(), hidden bots
left out, its manifest removes only its own old notes), `.obsidian/` (the look) only when the repo has none, the Inbox start note
only when `Inbox/` is absent, and `.claude_read.json` (the read marker). NEVER Inbox/ or any other note of the owner.
Every failure is soft: one line saying why, exit 0.
Tests: python -X utf8 -m tests.test_obsidian_push (area pc)
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
try:
    import engine  # noqa: E402,F401  (engine/__init__ installs engine.nowindow: git never opens a console on the PC)
except ImportError:
    pass

from tools import obsidian_brain as OB  # noqa: E402

DEFAULT_REPO = "dcondax1-wq/obsidian-vault"
READ_MARK = ".claude_read.json"
SKIP_TOP = {OB.SUB, ".obsidian", ".git", ".trash", "Claude", "Video library"}   # Claude/ = Claude's own private pages (MONEY.md, 2026-12-24): never shown as his notes
BOT_NAME, BOT_MAIL = "ZEUS Brain", "zeus-brain@users.noreply.github.com"
MAX_SHOW = 8


def slug() -> str:
    return (os.environ.get("LE_OBSIDIAN_REPO") or DEFAULT_REPO).strip().strip("/")


def remote_url() -> str:
    return os.environ.get("LE_OBSIDIAN_REMOTE") or f"https://github.com/{slug()}.git"


def cache_dir() -> str:
    return os.environ.get("LE_OBSIDIAN_DIR") or os.path.join(os.path.expanduser("~"), ".cache", "olympus", "obsidian-vault")


def _git(cwd, *args, timeout: int = 120):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", GIT_ASKPASS="echo")
    try:
        p = subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=cwd, env=env, capture_output=True, text=True,
                           timeout=timeout, stdin=subprocess.DEVNULL)
        return p.returncode, ((p.stdout or "") + (p.stderr or "")).strip()
    except subprocess.TimeoutExpired:
        return 124, "timed out"
    except Exception as e:  # noqa: BLE001  (no git on this machine)
        return 127, f"{e.__class__.__name__}: {e}"


def _last(out: str) -> str:
    lines = [x.strip() for x in str(out or "").splitlines() if x.strip()]
    return OB.scrub(lines[-1])[:160] if lines else ""


def unreachable(out: str = "") -> str:
    tail = _last(out)
    return (f"vault repo {slug()} not reachable (cloud: attach it with add_repo; PC: sign in to GitHub)"
            + (f" [{tail}]" if tail else ""))


def checkout(repo_dir: str | None = None, fetch: bool = True, timeout: int = 120):
    """A checkout of the vault repo, up to date with its remote. Returns (dir, branch, why); why != '' = failed (soft)."""
    own_cache = not repo_dir
    d = os.path.abspath(repo_dir or cache_dir())
    if not os.path.isdir(os.path.join(d, ".git")):
        if repo_dir:
            return d, "", f"{d} is not a git checkout of the vault repo"
        if os.path.isdir(d):
            shutil.rmtree(d, ignore_errors=True)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        rc, out = _git(os.path.dirname(d), "clone", "--quiet", remote_url(), d, timeout=timeout)
        if rc != 0:
            shutil.rmtree(d, ignore_errors=True)
            return d, "", unreachable(out)
    elif fetch:
        if own_cache:
            _git(d, "remote", "set-url", "origin", remote_url())
        rc, out = _git(d, "fetch", "--quiet", "origin", timeout=timeout)
        if rc != 0:
            return d, "", unreachable(out)
    rc, out = _git(d, "ls-remote", "--symref", "origin", "HEAD", timeout=timeout)
    branch = ""
    for ln in out.splitlines() if rc == 0 else []:
        if ln.startswith("ref: refs/heads/"):
            branch = ln.split("refs/heads/", 1)[1].split()[0]
    if not branch:                                       # empty repo (no commit yet): keep the local branch, else main
        rc2, cur = _git(d, "symbolic-ref", "--short", "HEAD")
        branch = cur.strip() if rc2 == 0 and cur.strip() else "main"
    has_remote = _git(d, "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{branch}")[0] == 0
    if has_remote:
        if own_cache:                                     # our cache: always exactly the remote
            _git(d, "checkout", "-q", "-B", branch, f"origin/{branch}")
            _git(d, "reset", "-q", "--hard", f"origin/{branch}")
        else:                                             # someone's checkout: fast-forward only, never lose a local edit
            _git(d, "merge", "--ff-only", "-q", f"origin/{branch}")
    else:
        _git(d, "symbolic-ref", "HEAD", f"refs/heads/{branch}")
    return d, branch, ""


def last_day(d: str) -> str:
    days = sorted(os.path.basename(p)[4:-3] for p in glob.glob(os.path.join(d, OB.SUB, "Days", "Day *.md")))
    return days[-1] if days else "today"


def _commit_push(d: str, branch: str, paths: list, msg: str) -> tuple:
    """git add + commit only `paths`, then push (one rebase retry). Returns (committed, why)."""
    paths = [p for p in paths if os.path.exists(os.path.join(d, p)) or _git(d, "ls-files", "--", p)[1]]
    if not paths:
        return False, ""
    rc, out = _git(d, "add", "-A", "--", *paths)
    if rc != 0:
        return False, f"git add failed [{_last(out)}]"
    if _git(d, "diff", "--cached", "--quiet", "--", *paths)[0] == 0:
        return False, ""
    rc, out = _git(d, "-c", f"user.name={BOT_NAME}", "-c", f"user.email={BOT_MAIL}", "commit", "-q", "-m", msg, "--", *paths)
    if rc != 0:
        return False, f"git commit failed [{_last(out)}]"
    rc, out = _git(d, "push", "-q", "origin", f"HEAD:refs/heads/{branch}")
    if rc != 0:                                           # the phone pushed meanwhile: replay ours on top (we only touch our files)
        rc2, out2 = _git(d, "pull", "-q", "--rebase", "origin", branch)
        if rc2 != 0:
            _git(d, "rebase", "--abort")
            return True, f"committed, push failed (the phone changed the same files?) [{_last(out2)}]"
        rc, out = _git(d, "push", "-q", "origin", f"HEAD:refs/heads/{branch}")
        if rc != 0:
            return True, f"committed, push failed: {unreachable(out)}"
    return True, ""


def _own_files(d: str) -> dict:
    out = {}
    for top in (OB.SUB, ".obsidian", OB.INBOX):
        for p in glob.glob(os.path.join(d, top, "**", "*"), recursive=True):
            if os.path.isfile(p):
                out[os.path.relpath(p, d).replace(os.sep, "/")] = OB.read_text(p)
    return out


def draw_map(d: str, say=print) -> list:
    """The map of the whole vault for the phone (tools/vault_map.py, private: it stays in the vault). [] when it could not be drawn: the notes go either way."""
    try:
        from tools import vault_map as VM
        data = VM.build(d)
        VM.write(d, data)
        say(f"vault map: {len(data['n'])} notes, {len(data['e']) // 2} links")
        try:                                                     # the words of all notes in one file: JARVIS and the brain then know every note after one request
            w = VM.words(d, data)
            VM.write_words(d, w)
            say(f"vault words: {sum(1 for n in w['n'] if n)} notes")
            return [VM.REL, VM.WORDS]
        except Exception as e:  # noqa: BLE001
            say(f"vault words: not written ({e.__class__.__name__})")
            return [VM.REL]
    except Exception as e:  # noqa: BLE001  (a file in use, a note that is not text)
        say(f"vault map: not drawn ({e.__class__.__name__})")
        return []


def push(repo_dir: str | None = None, dry_run: bool = False, root: str = ROOT, say=print) -> dict:
    """Build ZEUS Brain into the vault repo, commit + push when something changed. Never raises."""
    try:
        d, branch, why = checkout(repo_dir)
        if why:
            say(f"obsidian push: skipped: {why}")
            return {"ok": False, "why": why}
        look = not os.path.isdir(os.path.join(d, ".obsidian"))
        if dry_run:
            tmp = tempfile.mkdtemp(prefix="zeus_push_")
            try:
                work = os.path.join(tmp, "v")
                shutil.copytree(d, work, ignore=shutil.ignore_patterns(".git"))
                before = _own_files(work)
                r = OB.build(work, root=root, standalone=True, look=look)
                after = _own_files(work)
                day = last_day(work)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            added = sorted(set(after) - set(before))
            changed = sorted(k for k in set(after) & set(before) if after[k] != before[k])
            gone = sorted(set(before) - set(after))
            say(f"obsidian push (dry run): {r['notes']} notes; would add {len(added)}, change {len(changed)}, remove {len(gone)} "
                f"in {slug()} ({branch}); commit 'brain: data to {day}'")
            for k in (added + changed + gone)[:12]:
                say(f"  {'+' if k in added else '~' if k in changed else '-'} {k}")
            return {"ok": True, "dry_run": True, "added": added, "changed": changed, "removed": gone}
        r = OB.build(d, root=root, standalone=True, look=look)
        paths = [OB.SUB] + ([".obsidian"] if look else []) + [p for p in r["wrote"] if p.startswith(OB.INBOX + "/")]
        paths += draw_map(d, say)
        msg = f"brain: data to {last_day(d)}"
        committed, why = _commit_push(d, branch, paths, msg)
        if why:
            say(f"obsidian push: {why}")
            return {"ok": False, "why": why, "committed": committed}
        say(f"obsidian push: {msg} ({r['notes']} notes, {len(r['wrote'])} written, {len(r['removed'])} removed) -> {slug()}"
            if committed else f"obsidian push: nothing new ({r['notes']} notes already in {slug()})")
        return {"ok": True, "committed": committed, "notes": r["notes"], "wrote": len(r["wrote"]), "removed": len(r["removed"]), "msg": msg}
    except Exception as e:  # noqa: BLE001
        why = f"{e.__class__.__name__}: {OB.scrub(str(e))[:160]}"
        say(f"obsidian push: skipped: {why}")
        return {"ok": False, "why": why}


# ------------------------------------------------------------------------------------------------ the owner's phone notes
def _sha(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def owner_notes(d: str) -> dict:
    """{path: sha1} of every .md the owner keeps: Inbox/ and anything outside ZEUS Brain/ and .obsidian/ (our start note only once edited)."""
    out = {}
    start = OB.inbox_start()
    for p in sorted(glob.glob(os.path.join(d, "**", "*.md"), recursive=True)):
        rel = os.path.relpath(p, d).replace(os.sep, "/")
        if rel.split("/", 1)[0] in SKIP_TOP:
            continue
        text = OB.read_text(p)
        if rel == f"{OB.INBOX}/ZEUS Inbox - start here.md" and text == start:
            continue
        if text.startswith("---") and 'made-by: "olympus_journal"' in text.split("\n---", 1)[0]:
            continue                                      # the journal, video notes (core/journal.py): made here, not his
        out[rel] = _sha(text)
    return out


def read_marks(d: str) -> dict:
    return (OB.read_json(os.path.join(d, READ_MARK), {}) or {}).get("read") or {}


def new_notes(d: str) -> list:
    """The owner's notes added or changed since Claude last marked them read: [{path, state, text}] (text scrubbed, short)."""
    seen = read_marks(d)
    rows = []
    for rel, h in owner_notes(d).items():
        if seen.get(rel) == h:
            continue
        body = OB.read_text(os.path.join(d, rel))
        rows.append({"path": rel, "state": "changed" if rel in seen else "new", "text": OB.oneline(OB.scrub(body), 240)})
    return rows


def mark_read(repo_dir: str | None = None, say=print) -> dict:
    """Mark every owner note read (writes .claude_read.json at the vault root, commits + pushes it). Never raises."""
    try:
        d, branch, why = checkout(repo_dir)
        if why:
            say(f"obsidian notes: not marked: {why}")
            return {"ok": False, "why": why}
        n = len(new_notes(d))
        marks = owner_notes(d)
        OB._put(os.path.join(d, READ_MARK), json.dumps({"v": 1, "read": dict(sorted(marks.items()))}, indent=0) + "\n", [], d)
        committed, why = _commit_push(d, branch, [READ_MARK], f"claude: read {n} owner note{'s' if n != 1 else ''}")
        if why:
            say(f"obsidian notes: {why}")
            return {"ok": False, "why": why}
        say(f"obsidian notes: {n} marked read" if n else "obsidian notes: nothing new to mark")
        return {"ok": True, "marked": n, "committed": committed}
    except Exception as e:  # noqa: BLE001
        why = f"{e.__class__.__name__}: {OB.scrub(str(e))[:160]}"
        say(f"obsidian notes: not marked: {why}")
        return {"ok": False, "why": why}


def board_lines(offline: bool = False, repo_dir: str | None = None) -> list:
    """The block for `python tools/board.py read`: new owner notes, or one quiet line. Never raises."""
    if offline or os.environ.get("LE_OBSIDIAN", "1") == "0":
        return []
    try:
        d, _, why = checkout(repo_dir, timeout=40)
        if why:
            return [f"OBSIDIAN  phone notes: {why}"]
        rows = new_notes(d)
        if not rows:
            return ["OBSIDIAN  phone notes: none new"]
        out = [f"OWNER OBSIDIAN NOTES (new): {len(rows)}"]
        for r in rows[:MAX_SHOW]:
            out.append(f"  - {r['path']} ({r['state']}): {r['text'][:200]}")
        if len(rows) > MAX_SHOW:
            out.append(f"  ... and {len(rows) - MAX_SHOW} more (python tools/obsidian_push.py --inbox)")
        out.append("  answered? python tools/board.py note \"...\" --answers all --obsidian-answered")
        return out
    except Exception as e:  # noqa: BLE001
        return [f"OBSIDIAN  phone notes: check failed ({e.__class__.__name__})"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="ZEUS Brain -> the private obsidian-vault repo the iPhone clones; the owner's notes back")
    ap.add_argument("--repo-dir", default="", help="a checkout of the vault repo (default: a cache clone)")
    ap.add_argument("--dry-run", action="store_true", help="print what would change; commit and push nothing")
    ap.add_argument("--inbox", action="store_true", help="list the owner's notes added or changed since Claude last read them")
    ap.add_argument("--mark-read", action="store_true", help="mark the owner's notes read (.claude_read.json, pushed)")
    a = ap.parse_args(argv)
    rd = a.repo_dir or None
    if a.inbox:
        print("\n".join(board_lines(repo_dir=rd)) or "OBSIDIAN  phone notes: off (LE_OBSIDIAN=0)")
    elif a.mark_read:
        mark_read(rd)
    else:
        push(rd, dry_run=a.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
