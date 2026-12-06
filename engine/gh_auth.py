"""GitHub token for the PRIVATE Olympus repo (day-privaterepo 2026-12-02, docs/GO_PRIVATE.md).

Why: the repo dcondax1-wq/olympus is public today and its history holds private details; the fix is to make it private.
The PC reads it with git (the hourly auto-update fetch of `pc`, the ~60 s fetch of the phone-control branch `control`) and
pushes to it (the nightly `data` / `pc-data` branches). Those already work through the PC's Git Credential Manager sign-in
(tools/bat/GITHUB_SIGNIN.bat), but a GCM sign-in can expire or never have happened on a fresh PC. This module adds a
second, headless way in: a fine-grained token the owner pastes ONCE (tools/bat/GITHUB_TOKEN.bat).

Where the token lives: ONE local file OUTSIDE the bot folder, never in the repo:
    Windows  %LOCALAPPDATA%\\Olympus\\github_token.txt          elsewhere  ~/.config/olympus/github_token
(OLYMPUS_GH_TOKEN_FILE overrides the path; OLYMPUS_GH_TOKEN can hold the value itself; OLYMPUS_GH_TOKEN_OFF=1 turns it off.)
A path inside the bot folder is refused (a zip / backup / commit could carry it).

How it is used: engine/heartbeat.run_cmd (the one door every PC git network call goes through) adds it to a git child's
ENVIRONMENT as `http.<url>.extraHeader` (GIT_CONFIG_COUNT/KEY/VALUE, git 2.31+), scoped to the Olympus repo's URLs only:
never on a command line (other processes could read it), never in .git/config, never sent to another repo or host.
No token = exactly the old behaviour (anonymous / GCM). A token that GitHub refuses (expired, revoked, read-only on a push)
= the same command runs again WITHOUT it, so a bad token can never stop an update or a control command that worked before.

Never printed: every git output that passes run_cmd goes through redact() (the token, its base64 form and any GitHub token
pattern become "[token]"), and status() only ever says set / not set.

    python -m engine.gh_auth --setup      ask for the token (hidden input), save it, run the self-test
    python -m engine.gh_auth --selftest   prove update (pc) + control + push access with the saved token; never prints it
    python -m engine.gh_auth --status     where the file is and whether a token is set (never the value)
    python -m engine.gh_auth --forget     delete the saved token (the PC goes back to the GCM sign-in)
"""
from __future__ import annotations

import base64
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "dcondax1-wq/olympus"                     # the one repo the token is for (compared lower-case)
FILE_ENV, VALUE_ENV, OFF_ENV = "OLYMPUS_GH_TOKEN_FILE", "OLYMPUS_GH_TOKEN", "OLYMPUS_GH_TOKEN_OFF"
MARK = "OLYMPUS_GH_AUTH_BASE"                    # set on a git child that carries the header: GIT_CONFIG_COUNT before we added
TOKEN_RE = re.compile(r"^(github_pat_[A-Za-z0-9_]{20,255}|gh[pousr]_[A-Za-z0-9]{20,255})$")
_ANY_TOKEN = re.compile(r"(github_pat_[A-Za-z0-9_]{20,255}|gh[pousr]_[A-Za-z0-9]{20,255})")
_BASIC = re.compile(r"(?i)(authorization:\s*(?:basic|bearer|token)\s+)[A-Za-z0-9+/=._-]{8,}")
# what git / GitHub say when a credential is refused (then the command runs again without the token)
AUTH_FAIL = re.compile(r"(?i)(\b401\b|\b403\b|authentication failed|could not read username|could not read password|"
                       r"invalid username or password|terminal prompts disabled|repository not found|permission to \S+ denied|"
                       r"write access to repository not granted|bad credentials|access denied|requested url returned error: 40[134])")


# ------------------------------------------------------------------------------------------------ where / load / save
def token_path(env=None) -> str:
    env = os.environ if env is None else env
    p = env.get(FILE_ENV)
    if p:
        return os.path.abspath(os.path.expanduser(p))
    if os.name == "nt" or env.get("LOCALAPPDATA"):
        base = env.get("LOCALAPPDATA") or ""
        if not os.path.isabs(base):                  # a relative value would land in the bot folder (cwd)
            base = os.path.join(os.path.expanduser("~"), "AppData", "Local")
        return os.path.join(base, "Olympus", "github_token.txt")
    return os.path.join(os.path.expanduser("~"), ".config", "olympus", "github_token")


def inside_repo(path: str, root: str = ROOT) -> bool:
    try:
        a, r = os.path.realpath(path), os.path.realpath(root)
        return os.path.normcase(a) == os.path.normcase(r) or os.path.normcase(a).startswith(os.path.normcase(r) + os.sep)
    except Exception:
        return True


def valid(tok) -> bool:
    return isinstance(tok, str) and bool(TOKEN_RE.match(tok))


def load_token(env=None, root: str = ROOT) -> str | None:
    """The token, or None (none saved, turned off, malformed, or a file inside the bot folder). Never raises, never logs."""
    env = os.environ if env is None else env
    try:
        if env.get(OFF_ENV) == "1":
            return None
        v = (env.get(VALUE_ENV) or "").strip()
        if v:
            return v if valid(v) else None
        p = token_path(env)
        if inside_repo(p, root) or not os.path.isfile(p):
            return None
        with open(p, encoding="utf-8-sig") as f:
            v = f.read(512).strip()
        return v if valid(v) else None
    except Exception:
        return None


def save_token(tok: str, env=None, root: str = ROOT) -> tuple:
    """(ok, words). Writes the file outside the bot folder, owner-only where the OS allows. Never echoes the value."""
    tok = (tok or "").strip()
    if not valid(tok):
        return False, "that does not look like a GitHub token (it starts with github_pat_ ... ) - nothing saved"
    p = token_path(env)
    if inside_repo(p, root):
        return False, "the token file would be inside the bot folder - refused (set OLYMPUS_GH_TOKEN_FILE elsewhere)"
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = p + ".tmp"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(tok + "\n")
        try:
            from . import fsutil
        except ImportError:
            import fsutil  # run from inside engine/ (no package)
        fsutil.replace(tmp, p)
        try:
            os.chmod(p, 0o600)
        except Exception:
            pass
        return True, f"saved in {p}"
    except Exception as e:
        try:                                         # red team: never leave a half-written copy of the token behind
            os.remove(p + ".tmp")
        except Exception:
            pass
        return False, f"could not save the token file ({e.__class__.__name__})"


def forget(env=None) -> bool:
    try:
        os.remove(token_path(env))
        return True
    except FileNotFoundError:
        return True
    except Exception:
        return False


def status(env=None, root: str = ROOT) -> dict:
    """For the heartbeat / doctor / logs: never the value."""
    env = os.environ if env is None else env
    p = token_path(env)
    src = "off" if env.get(OFF_ENV) == "1" else ("env" if (env.get(VALUE_ENV) or "").strip() else
                                                ("file" if os.path.isfile(p) else "none"))
    return {"set": load_token(env, root) is not None, "source": src, "path": p, "fallbacks": _FALLBACKS[0]}


# ------------------------------------------------------------------------------------------------ git: the scoped header
def scope_urls(repo: str = REPO) -> list:
    """The URL prefixes git matches http.<url>.extraHeader against (no user part: it matches any user, e.g. the
    https://dcondax1-wq@github.com/... remote of update_source.json). Both spellings of the name, with and without .git."""
    owner, name = repo.split("/", 1)
    out = []
    for n in dict.fromkeys((name.lower(), name[:1].upper() + name[1:].lower(), name)):
        for ext in (".git", ""):
            out.append(f"https://github.com/{owner}/{n}{ext}")
    return out


def _header(tok: str) -> str:
    return "Authorization: Basic " + base64.b64encode(f"x-access-token:{tok}".encode()).decode()


def git_env(env=None, token: str | None = None, urls=None) -> dict | None:
    """A copy of env with the scoped header added (GIT_CONFIG_COUNT entries appended to any already there). None when
    there is no token, or env already carries ours, or GIT_CONFIG_COUNT is unreadable (then nothing is changed)."""
    base = dict(os.environ if env is None else env)
    tok = token if token is not None else load_token(base)
    if not tok or MARK in base:
        return None
    try:
        n = int(base.get("GIT_CONFIG_COUNT") or 0)
    except ValueError:
        return None
    base[MARK] = str(n)
    h = _header(tok)
    # red team 2026-12-02: for the same URLs, an EMPTY credential.<url>.helper (resets the helper list) so this run never asks
    # the PC's saved sign-in (GCM). Without it a refused token = git gets the GCM login after the 401, sends it with our
    # header still on top (the header wins), gets 401 again and calls `credential reject` -> GCM ERASES the working sign-in,
    # and the retry without the token then fails too (a private repo would stop updating). The retry (strip_env) keeps GCM.
    us = list(urls or scope_urls())
    pairs = [(f"http.{u}.extraHeader", h) for u in us] + [(f"credential.{u}.helper", "") for u in us]
    for i, (k, v) in enumerate(pairs, start=n):
        base[f"GIT_CONFIG_KEY_{i}"] = k
        base[f"GIT_CONFIG_VALUE_{i}"] = v
    base["GIT_CONFIG_COUNT"] = str(n + len(pairs))
    return base


def strip_env(env: dict) -> dict:
    """env without what git_env added (the anonymous / GCM retry)."""
    e = dict(env)
    if MARK not in e:
        return e
    n = int(e.pop(MARK) or 0)
    try:
        top = int(e.get("GIT_CONFIG_COUNT") or 0)
    except ValueError:
        top = n
    for i in range(n, top):
        e.pop(f"GIT_CONFIG_KEY_{i}", None)
        e.pop(f"GIT_CONFIG_VALUE_{i}", None)
    if n:
        e["GIT_CONFIG_COUNT"] = str(n)
    else:
        e.pop("GIT_CONFIG_COUNT", None)
    return e


def is_git(cmd) -> bool:
    try:
        b = re.split(r"[\\/]", str(cmd[0]))[-1].lower()
        return b in ("git", "git.exe")
    except Exception:
        return False


NET_VERBS = ("fetch", "ls-remote", "push", "pull", "clone")


def is_net(cmd) -> bool:
    """A git command that talks to a remote (the only ones retried without the token)."""
    try:
        return any(str(a) in NET_VERBS for a in list(cmd)[1:])
    except Exception:
        return False


def auth_failed(text: str) -> bool:
    return bool(AUTH_FAIL.search(text or ""))


_FALLBACKS = [0]          # how many times a refused token fell back to the plain command (status(), never the value)


def note_fallback():
    _FALLBACKS[0] += 1


# ------------------------------------------------------------------------------------------------ redaction
def redact(text, token: str | None = None):
    """str or bytes -> the same with the token (raw and base64), any GitHub token pattern and any Authorization value
    replaced. Never raises."""
    if text is None:
        return text
    if isinstance(text, (bytes, bytearray)):
        return _redact_bytes(bytes(text), token)
    was_bytes = False
    try:
        s = str(text)
        tok = token if token is not None else load_token()
        if tok:
            s = s.replace(tok, "[token]")
            s = s.replace(base64.b64encode(f"x-access-token:{tok}".encode()).decode(), "[token]")
        s = _ANY_TOKEN.sub("[token]", s)
        s = _BASIC.sub(r"\1[token]", s)
        s = re.sub(r"(https?://)[^@\s/]+:[^@\s/]+@", r"\1", s)
        return s.encode("utf-8") if was_bytes else s
    except Exception:
        return b"" if was_bytes else ""


_ANY_TOKEN_B = re.compile(_ANY_TOKEN.pattern.encode())
_BASIC_B = re.compile(_BASIC.pattern.encode(), re.I)


def redact_exact(b: bytes, token: str | None) -> bytes:
    """Only the token's own bytes (raw / base64): for git STDOUT, which can be a repo file's content (git show / cat-file)
    that must come back unchanged, even a test file holding a fake ghp_ string. The token itself is never in a repo file."""
    try:
        if token:
            b = b.replace(token.encode(), b"[token]")
            b = b.replace(base64.b64encode(f"x-access-token:{token}".encode()), b"[token]")
        return b
    except Exception:
        return b


def _redact_bytes(b: bytes, token: str | None = None) -> bytes:
    """Byte-level, never decodes: git output can be binary (git show / cat-file of a .gz blob) and must come back byte for
    byte. Only the token's own bytes (raw / base64) and token / Authorization patterns are replaced. Never raises."""
    try:
        tok = token if token is not None else load_token()
        if tok:
            b = b.replace(tok.encode(), b"[token]")
            b = b.replace(base64.b64encode(f"x-access-token:{tok}".encode()), b"[token]")
        b = _ANY_TOKEN_B.sub(b"[token]", b)
        return _BASIC_B.sub(rb"\1[token]", b)
    except Exception:
        return b


# ------------------------------------------------------------------------------------------------ the self-test
def _src_url(root: str = ROOT) -> str:
    try:
        with open(os.path.join(root, "update_source.json"), encoding="utf-8") as f:
            u = str(json.load(f).get("url") or "")
        if u.startswith("https://"):
            return re.sub(r"^https://[^@/]+@", "https://", u)
    except Exception:
        pass
    return f"https://github.com/{REPO}.git"


def selftest(root: str = ROOT, env=None, run=None, say=print, url: str | None = None) -> int:
    """Proves, with the saved token ONLY (no credential manager, no prompt), that the PC can read branch pc (the
    auto-update), read branch control (the phone remote) and push (the data / pc-data branches: a --dry-run push, nothing is
    written). Also says whether the repo still answers anonymously (public) or not (private). 0 = update + control work with
    the token. Never prints the token."""
    env = dict(os.environ if env is None else env)
    tok = load_token(env, root)
    if run is None:
        from .heartbeat import run_cmd as run
    url = url or _src_url(root)
    try:
        from .generated_files import git_exe
        git = git_exe()
    except Exception:
        git = "git"
    clean = {k: v for k, v in env.items() if k not in (VALUE_ENV,)}
    clean.update({"GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never", "GIT_ASKPASS": "", "SSH_ASKPASS": ""})
    bare = ["-c", "credential.helper=", "-c", "credential.interactive=never"]     # the token alone: no saved sign-in helps

    def go(args, with_token=True, timeout=60):
        e = git_env({**clean, OFF_ENV: ""}, token=tok) if (with_token and tok) else None
        r = run([git, *bare, *args], cwd=root, timeout=timeout, env=e or {**strip_env(clean), OFF_ENV: "1"})
        out = redact((r.stdout or b"") + b"\n" + (r.stderr or b""), tok)
        return r.returncode, out.decode("utf-8", "replace").strip()

    rows, code = [], 0
    if not tok:
        say(f"  [..]   No token saved ({token_path(env)}): the PC uses its GitHub sign-in (GCM) as before.")
    for label, ref in (("update (branch pc)", "refs/heads/pc"), ("phone control (branch control)", "refs/heads/control")):
        if not tok:
            break
        c, out = go(["ls-remote", url, ref])
        ok = c == 0 and ref in out
        rows.append((label, ok))
        say(f"  [{'OK' if ok else 'FIX'}]  {label}: " + ("reads with the token" if ok else
            ("the branch is not there yet" if c == 0 else f"refused ({out.splitlines()[-1][:120] if out else c})")))
        if not ok and "pc" in ref:
            code = 1
        if not ok and "control" in ref and c != 0:
            code = 1
    if tok:
        c, out = go(["push", "--dry-run", "--no-verify", url, "HEAD:refs/heads/token-selftest-dry-run"])
        ok = c == 0
        say(f"  [{'OK' if ok else '..'}]  data / pc-data pushes: " + ("the token can push (dry run, nothing written)" if ok else
            "the token is READ-ONLY: pushes keep using the GitHub sign-in (fine; or make the token Contents: Read and write)"))
    c, _out = go(["ls-remote", url, "refs/heads/pc"], with_token=False, timeout=30)
    say("  [..]   Without a token the repo " + ("still answers: it is PUBLIC." if c == 0 else
                                                  "does not answer: it is PRIVATE (the token is what the PC uses)."))
    return code


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python -m engine.gh_auth", description="GitHub token for the private Olympus repo")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--setup", action="store_true", help="paste the token (hidden), save it outside the bot folder, self-test")
    g.add_argument("--selftest", action="store_true")
    g.add_argument("--status", action="store_true")
    g.add_argument("--forget", action="store_true")
    ap.add_argument("--stdin", action="store_true", help="--setup: read the token from stdin (no prompt)")
    a = ap.parse_args(argv)
    if a.setup:
        if a.stdin:
            tok = sys.stdin.readline()
        else:
            import getpass
            had = load_token() is not None
            print("  Paste the GitHub token (it stays hidden while you paste), then press Enter."
                  + ("\n  A token is already saved: just press Enter to keep it and run the test only." if had else ""))
            tok = getpass.getpass("  token: ")
            if had and not tok.strip():
                return selftest()
        ok, words = save_token(tok)
        print(f"  [{'OK' if ok else 'FIX'}]  {redact(words)}")
        if not ok:
            return 1
        return selftest()
    if a.selftest:
        return selftest()
    if a.forget:
        ok = forget()
        print("  [OK]   Token deleted: the PC uses its GitHub sign-in again." if ok else "  [FIX]  Could not delete the token file.")
        return 0 if ok else 1
    print(json.dumps(status(), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
