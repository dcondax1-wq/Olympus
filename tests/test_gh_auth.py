"""The private-repo token (day-privaterepo 2026-12-02, engine/gh_auth.py, docs/GO_PRIVATE.md). Real git against a local
smart-HTTP server (git http-backend) that behaves like GitHub: PRIVATE (no token = 401), PUBLIC (anonymous ok, a bad token =
401), and a READ-ONLY token (push = 403). No network.

    python -X utf8 -m tests.test_gh_auth

a. no token saved = run_cmd passes the caller's env through untouched (the old behaviour, byte for byte)
b. a good token reads a PRIVATE repo: the auto-update fetch (autoupdate.fast_forward), the control fetch (remote_ctl.fetch)
c. the header goes ONLY to the Olympus URLs: another repo on the same host never sees it
d. a refused token (expired / wrong) falls back to the plain command: a PUBLIC repo still updates (no brick)
e. a read-only token on a push falls back to the PC's own sign-in path (the push is retried without the token)
f. a refused token on a PRIVATE repo = the update is SKIPPED, the checkout stays exactly where it was (HEAD, files)
g. the token never appears: in run_cmd output, on any command line, in autoupdate's log file and phone notices, in
   datapipe / heartbeat error lines, in the self-test and --setup output, in status()
h. storage: outside the bot folder only, owner-only file, malformed tokens refused, OLYMPUS_GH_TOKEN_OFF=1 turns it off
i. env hygiene: GIT_CONFIG_COUNT entries the caller already had survive both the token run and the fallback
j. the self-test: OK with a good token, says READ-ONLY on a read token, says PRIVATE / PUBLIC correctly
k. (red team 2026-12-02) a refused token never makes git ERASE the PC's saved sign-in (GCM): git asks the credential
   helper after a 401 and calls `erase` when the retry fails; the header overrides the helper's login, so an expired token
   used to wipe the working GCM sign-in and the "retry without the token" then failed too (private repo = no updates)
"""
from __future__ import annotations

import base64
import http.server
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import gh_auth, heartbeat  # noqa: E402

RESULTS = []
GOOD = "github_pat_" + "A1b2C3d4E5" * 6          # fake, shaped like a fine-grained token
READ = "github_pat_" + "R9r8R7r6R5" * 6          # fake read-only token
BAD = "github_pat_" + "Z0z0Z0z0Z0" * 6           # fake revoked token
OWN, NAME = "dcondax1-wq", "olympus"


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({str(info)[:300]})" if info and not cond else ""))


def git(cwd, *a, env=None):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True,
                          env={**os.environ, **(env or {})}).stdout.strip()


# ------------------------------------------------------------------------------------------------ a GitHub-like server
class Srv:
    mode = "private"                  # private | public
    seen = []                         # (path, authorization header or None)


def _tok_of(h):
    if not h or not h.lower().startswith("basic "):
        return None
    try:
        return base64.b64decode(h.split(None, 1)[1]).decode().split(":", 1)[1]
    except Exception:
        return "?"


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _go(self):
        path, _, qs = self.path.partition("?")
        auth = self.headers.get("Authorization")
        Srv.seen.append((path, auth))
        tok = _tok_of(auth)
        write = "git-receive-pack" in path or "service=git-receive-pack" in qs
        if tok is not None and tok not in (GOOD, READ):
            return self._deny(401)
        if tok is None and (Srv.mode == "private" or write):
            return self._deny(401)
        if write and tok == READ:
            return self._deny(403)
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n else b""
        env = {**os.environ, "GIT_PROJECT_ROOT": Srv.root, "GIT_HTTP_EXPORT_ALL": "1", "PATH_INFO": path,
               "QUERY_STRING": qs, "REQUEST_METHOD": self.command, "CONTENT_TYPE": self.headers.get("Content-Type", ""),
               "CONTENT_LENGTH": str(len(body)), "REMOTE_USER": "x" if tok else "", "REMOTE_ADDR": "127.0.0.1"}
        if self.headers.get("Content-Encoding"):
            env["HTTP_CONTENT_ENCODING"] = self.headers["Content-Encoding"]
        r = subprocess.run(["git", "http-backend"], input=body, capture_output=True, env=env)
        head, _, rest = r.stdout.partition(b"\r\n\r\n")
        status = 200
        hdrs = []
        for ln in head.decode("latin-1").split("\r\n"):
            if ":" in ln:
                k, v = ln.split(":", 1)
                if k.lower() == "status":
                    status = int(v.strip().split()[0])
                else:
                    hdrs.append((k, v.strip()))
        self.send_response(status)
        for k, v in hdrs:
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(rest)))
        self.end_headers()
        self.wfile.write(rest)

    def _deny(self, code):
        self.send_response(code)
        if code == 401:
            self.send_header("WWW-Authenticate", 'Basic realm="GitHub"')
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_GET = do_POST = _go


def _test_no_erase(tmp):
    """k. stateful fake credential manager: `erase` deletes the saved login for good (as GCM does)."""
    if os.name == "nt":
        check("k. no GCM erase on a refused token (posix-only check, skipped on Windows)", True)
        return
    good = base64.b64encode(b"owner:gcm-good-secret").decode()

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            if (self.headers.get("Authorization") or "") == "Basic " + good:
                self.send_response(200)
                self.send_header("Content-Type", "application/x-git-upload-pack-advertisement")
                body = b"001e# service=git-upload-pack\n0000" + b"0000"
            else:
                self.send_response(401)
                self.send_header("WWW-Authenticate", 'Basic realm="GitHub"')
                body = b""
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        url = f"http://owner@127.0.0.1:{srv.server_port}/dcondax1-wq/olympus.git"
        saved, log = os.path.join(tmp, "gcm_saved"), os.path.join(tmp, "gcm.log")
        open(saved, "w").write("1")
        helper = os.path.join(tmp, "gcm.sh")
        with open(helper, "w") as f:
            f.write(f'#!/bin/sh\necho "$1" >> "{log}"\ncat > /dev/null\n'
                    f'if [ "$1" = erase ]; then rm -f "{saved}"; fi\n'
                    f'if [ "$1" = get ] && [ -f "{saved}" ]; then echo username=owner; echo password=gcm-good-secret; fi\n')
        os.chmod(helper, 0o755)
        gconf = os.path.join(tmp, "gcm.gitconfig")
        with open(gconf, "w") as f:
            f.write(f"[credential]\n\thelper = {helper}\n")
        orig = gh_auth.scope_urls
        gh_auth.scope_urls = lambda repo=gh_auth.REPO: [f"http://127.0.0.1:{srv.server_port}/dcondax1-wq/olympus.git"]
        try:
            env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never", "GIT_CONFIG_GLOBAL": gconf,
                   "GIT_CONFIG_NOSYSTEM": "1", gh_auth.VALUE_ENV: GOOD}
            env.pop(gh_auth.OFF_ENV, None)
            r = heartbeat.run_cmd(["git", "ls-remote", url], cwd=tmp, timeout=60, env=env)
        finally:
            gh_auth.scope_urls = orig
        calls = open(log).read().split() if os.path.exists(log) else []
        check("k. a refused token never erases the saved sign-in (GCM)", "erase" not in calls and os.path.exists(saved),
              f"helper calls {calls}")
        check("k. ... and the retry without the token still works with that sign-in", r.returncode == 0,
              f"rc {r.returncode} {r.err[-200:]}")
        r2 = heartbeat.run_cmd(["git", "ls-remote", url], cwd=tmp, timeout=60,
                               env={**env, gh_auth.OFF_ENV: "1"})
        check("k. the sign-in still works afterwards (no token)", r2.returncode == 0, f"rc {r2.returncode} {r2.err[-200:]}")
    finally:
        srv.shutdown()


def main():
    tmp = tempfile.mkdtemp(prefix="ghauth-")
    tokfile = os.path.join(tmp, "home", "Olympus", "github_token.txt")
    saved_env = {k: os.environ.get(k) for k in (gh_auth.FILE_ENV, gh_auth.VALUE_ENV, gh_auth.OFF_ENV, "GIT_CONFIG_COUNT",
                                                 "GIT_CONFIG_NOSYSTEM", "HOME", "XDG_CONFIG_HOME")}
    os.environ[gh_auth.FILE_ENV] = tokfile
    for k in (gh_auth.VALUE_ENV, gh_auth.OFF_ENV, "GIT_CONFIG_COUNT"):
        os.environ.pop(k, None)
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
    os.environ["HOME"] = os.path.join(tmp, "githome")          # no credential helper / saved login from this machine
    os.environ["XDG_CONFIG_HOME"] = os.path.join(tmp, "githome", ".config")
    os.makedirs(os.environ["HOME"], exist_ok=True)
    orig_scope = gh_auth.scope_urls
    srv = None
    try:
        # the "GitHub": <tmp>/srv/dcondax1-wq/olympus.git (branches pc + control) and <tmp>/srv/other/site.git
        Srv.root = os.path.join(tmp, "srv")
        seed = os.path.join(tmp, "seed")
        os.makedirs(seed)
        git(seed, "init", "-q", "-b", "main")
        git(seed, "config", "user.email", "t@t")
        git(seed, "config", "user.name", "t")
        with open(os.path.join(seed, "a.txt"), "w") as f:
            f.write("v1\n")
        git(seed, "add", "-A")
        git(seed, "commit", "-qm", "v1")
        bare = os.path.join(Srv.root, OWN, NAME + ".git")
        other = os.path.join(Srv.root, "other", "site.git")
        for b in (bare, other):
            os.makedirs(os.path.dirname(b), exist_ok=True)
            git(tmp, "clone", "-q", "--bare", seed, b)
        git(seed, "push", "-q", bare, "main:pc")
        git(seed, "checkout", "-q", "-b", "control")
        os.makedirs(os.path.join(seed, "control"))
        with open(os.path.join(seed, "control", "command.json"), "w") as f:
            f.write('{"id": "t-1", "ts": 1, "cmd": "status"}\n')
        git(seed, "add", "-A")
        git(seed, "commit", "-qm", "control")
        git(seed, "push", "-q", bare, "control:control")
        git(seed, "checkout", "-q", "main")

        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        url = f"{base}/{OWN}/{NAME}.git"
        other_url = f"{base}/other/site.git"
        gh_auth.scope_urls = lambda repo=gh_auth.REPO: [f"{base}/{OWN}/{NAME}.git", f"{base}/{OWN}/{NAME}"]
        # botland 12-15: autoupdate / remote_ctl now take code only from the trusted GitHub repo (tests.test_autoupdate_trust);
        # this suite's fake GitHub is a local http server, so it is trusted here, and ONLY its own Olympus repo URL
        from engine import autoupdate as _au
        _orig_trusted = _au.trusted_url
        _au.trusted_url = lambda u, _o=_orig_trusted: _o(u) or str(u or "").rstrip("/") in (f"{base}/{OWN}/{NAME}.git", f"{base}/{OWN}/{NAME}")

        def ls(u, env=None):
            r = heartbeat.run_cmd(["git", "ls-remote", u, "refs/heads/pc"], cwd=tmp, timeout=60,
                                  env={**os.environ, "GIT_TERMINAL_PROMPT": "0", **(env or {})})
            return r

        # ---------------------------------------------------------------- a. no token = old behaviour
        Srv.mode = "public"
        captured = []
        real = heartbeat._run_cmd

        def spy(cmd, cwd=None, inp=None, timeout=60, env=None):
            captured.append((list(cmd), env))
            return real(cmd, cwd, inp, timeout, env)

        heartbeat._run_cmd = spy
        try:
            e0 = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
            heartbeat.run_cmd(["git", "ls-remote", url], cwd=tmp, env=e0)
            check("a. no token: the env reaches git unchanged (same object)", captured and captured[-1][1] is e0)
            r = ls(url)
            check("a. no token: a PUBLIC repo still reads anonymously", r.returncode == 0 and "refs/heads/pc" in r.out, r.err)
            Srv.mode = "private"
            r = ls(url)
            check("a. no token: a PRIVATE repo is refused (what going private does without the token)", r.returncode != 0)

            # ------------------------------------------------------------ b. a good token reads a private repo
            ok, words = gh_auth.save_token(GOOD)
            check("h. save_token writes the file outside the bot folder", ok and os.path.isfile(tokfile), words)
            check("g. save_token's words never hold the token", GOOD not in words)
            if os.name != "nt":
                check("h. the token file is owner-only (0600)", (os.stat(tokfile).st_mode & 0o777) == 0o600,
                      oct(os.stat(tokfile).st_mode))
            Srv.seen.clear()
            captured.clear()
            r = ls(url)
            check("b. a good token reads the PRIVATE repo (ls-remote pc)", r.returncode == 0 and "refs/heads/pc" in r.out, r.err)
            check("g. the token is on no command line", all(GOOD not in " ".join(c) and
                                                             base64.b64encode(f"x-access-token:{GOOD}".encode()).decode()
                                                             not in " ".join(c) for c, _e in captured))
            check("b. the server saw the token in the Authorization header", any(_tok_of(a) == GOOD for _p, a in Srv.seen))

            # ------------------------------------------------------------ c. scoped: other repos never see it
            Srv.seen.clear()
            Srv.mode = "public"
            r = ls(other_url)
            check("c. another repo on the same host gets NO Authorization header",
                  r.returncode == 0 and Srv.seen and all(a is None for _p, a in Srv.seen), Srv.seen[:3])
            Srv.mode = "private"

            # ------------------------------------------------------------ b. the control fetch (engine/remote_ctl)
            from engine import remote_ctl
            ck = os.path.join(tmp, "pcbot")
            git(tmp, "clone", "-q", "-b", "main", seed, ck)
            git(ck, "remote", "add", "olympus", url)
            f = remote_ctl.fetch(ck, "olympus", "control", url=url)
            check("b. remote_ctl.fetch reads control/command.json from the PRIVATE repo with the token",
                  f.get("ok") and '"cmd": "status"' in (f.get("text") or ""), f)

            # ------------------------------------------------------------ b. the auto-update (engine/autoupdate)
            from engine import autoupdate as au
            git(ck, "checkout", "-q", "-b", au.BRANCH) if au.BRANCH != "main" else None
            with open(os.path.join(seed, "a.txt"), "w") as fh:
                fh.write("v2\n")
            git(seed, "commit", "-qam", "v2")
            git(seed, "push", "-q", bare, "main:pc")
            new_sha = git(seed, "rev-parse", "HEAD")
            logs = []
            sh = au.Shell(cwd=ck, log=logs.append)
            src = {"remote": "olympus", "url": url, "branch": "pc", "account": OWN, "label": "olympus (pc)"}

            # f. first: a REFUSED token on the PRIVATE repo -> skipped, nothing moved
            gh_auth.save_token(BAD)
            old_head = git(ck, "rev-parse", "HEAD")
            res = au.fast_forward(sh, branch=au.BRANCH, src=src)
            check("f. refused token + PRIVATE repo: the update is skipped (not failed, no alert)",
                  res["status"] == "skipped" and "fetch failed" in res["reason"] and not res["alert"], res)
            check("f. ... and the checkout did not move (HEAD + file the same)", git(ck, "rev-parse", "HEAD") == old_head
                  and open(os.path.join(ck, "a.txt")).read() == "v1\n")
            check("g. the skip reason holds no token", BAD not in json.dumps(res))

            gh_auth.save_token(GOOD)
            res = au.fast_forward(sh, branch=au.BRANCH, src=src)
            check("b. autoupdate.fast_forward updates from the PRIVATE repo with the token",
                  res["status"] == "updated" and git(ck, "rev-parse", "HEAD") == new_sha, res)

            c, _w = au.fetch_interactive(sh, src, timeout=60)
            check("b. the one-time sign-in (GITHUB_SIGNIN / --connect) answers with the token, no window", c == 0, _w)

            # ------------------------------------------------------------ d. refused token on a PUBLIC repo = fallback
            gh_auth.save_token(BAD)
            Srv.mode = "public"
            n0 = gh_auth.status()["fallbacks"]
            r = ls(url)
            check("d. a refused token on the PUBLIC repo falls back and still reads", r.returncode == 0 and "refs/heads/pc" in r.out,
                  r.err)
            check("d. the fallback is counted (status, never the value)", gh_auth.status()["fallbacks"] == n0 + 1)
            with open(os.path.join(seed, "a.txt"), "w") as fh:
                fh.write("v3\n")
            git(seed, "commit", "-qam", "v3")
            git(seed, "push", "-q", bare, "main:pc")
            res = au.fast_forward(sh, branch=au.BRANCH, src=src)
            check("d. ... and the auto-update still updates (a bad token never bricks the PC while public)",
                  res["status"] == "updated" and open(os.path.join(ck, "a.txt")).read() == "v3\n", res)

            # ------------------------------------------------------------ e. read-only token + push = retried without it
            gh_auth.save_token(READ)
            Srv.seen.clear()
            r = heartbeat.run_cmd(["git", "push", "-q", url, "HEAD:refs/heads/data"], cwd=ck, timeout=60,
                                  env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
            auths = [_tok_of(a) for _p, a in Srv.seen]
            check("e. read-only token on a push: GitHub says 403, the push is retried WITHOUT the token",
                  READ in auths and auths[-1] is None and r.returncode != 0, (auths, r.err[-200:]))
            check("g. the push error holds no token", READ not in r.err and READ not in r.out)

            # ------------------------------------------------------------ i. env hygiene
            pre = {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.askPass", "GIT_CONFIG_VALUE_0": ""}
            ae = gh_auth.git_env({**os.environ, **pre}, token=GOOD)
            check("i. git_env appends after the caller's GIT_CONFIG entries",
                  ae["GIT_CONFIG_KEY_0"] == "core.askPass" and int(ae["GIT_CONFIG_COUNT"]) == 1 + 2 * len(gh_auth.scope_urls()))  # header + helper reset
            st = gh_auth.strip_env(ae)
            check("i. strip_env gives the caller's entries back exactly",
                  {k: st.get(k) for k in pre} == pre and gh_auth.MARK not in st and "GIT_CONFIG_KEY_1" not in st)
            check("i. git_env never doubles (an env that already carries the token is left alone)",
                  gh_auth.git_env(ae, token=GOOD) is None)
            check("i. a non-git command is never touched", not gh_auth.is_git(["python", "-c", "1"])
                  and gh_auth.is_git([r"C:\Program Files\Git\cmd\git.exe", "fetch"]))
            check("i. only network git commands are retried", gh_auth.is_net(["git", "-c", "a=b", "fetch", "o"])
                  and not gh_auth.is_net(["git", "status"]))
        finally:
            heartbeat._run_cmd = real

        # ---------------------------------------------------------------- g. logs, posts, status lines
        gh_auth.save_token(GOOD)
        from engine import autoupdate as au, datapipe
        logd = os.path.join(tmp, "logs")
        old_logdir = au.LOG_DIR
        au.LOG_DIR = logd
        try:
            buf = io.StringIO()
            with redirect_stdout(buf):
                au.file_log(f"fatal: https://x-access-token:{GOOD}@github.com/... Authorization: Basic "
                            + base64.b64encode(f"x-access-token:{GOOD}".encode()).decode())
            txt = "".join(open(os.path.join(logd, n)).read() for n in os.listdir(logd)) + buf.getvalue()
            check("g. autoupdate.file_log: neither the token nor its base64 reach the log file or console",
                  GOOD not in txt and base64.b64encode(f"x-access-token:{GOOD}".encode()).decode() not in txt, txt[-200:])
        finally:
            au.LOG_DIR = old_logdir
        sent = []
        import engine.alert_bus as AB
        old_send = AB.send_critical
        AB.send_critical = lambda d, wait=False: (sent.append(d), "sent")[1]
        try:
            au.notify("Update failed", f"git said {GOOD}", key="t")
        finally:
            AB.send_critical = old_send
        check("g. autoupdate.notify: the phone post holds no token", sent and GOOD not in json.dumps(sent), sent)
        check("g. datapipe._redact / heartbeat._redact drop the token", GOOD not in datapipe._redact(f"err {GOOD}")
              and GOOD not in heartbeat._redact(f"err {GOOD}") and "ghp_" + "x" * 36 not in heartbeat._redact("ghp_" + "x" * 36))
        blob = bytes(range(256)) * 64 + b"\xff\xfe\x00binary"
        check("g. redact keeps binary git output byte for byte (git show of a .gz blob)", gh_auth.redact(blob, GOOD) == blob)
        check("g. redact on bytes still drops the token", GOOD.encode() not in gh_auth.redact(b"x" + GOOD.encode() + b"\xff", GOOD))
        import gzip
        gz = gzip.compress(b'{"a": 1}\n' * 500)
        ckp = os.path.join(tmp, "pcbot")
        fake = ("a fake for a test: ghp_" + "q" * 36 + "\n").encode()
        fsha = heartbeat.run_cmd(["git", "hash-object", "-w", "--stdin"], cwd=ckp, inp=fake, timeout=60).out
        check("g. a repo file holding a fake token pattern comes back unchanged through run_cmd (stdout = exact token only)",
              heartbeat.run_cmd(["git", "cat-file", "blob", fsha], cwd=ckp, timeout=60).stdout == fake)
        r = heartbeat.run_cmd(["git", "cat-file", "blob", "nope-" + GOOD], cwd=ckp, timeout=60)
        check("g. stderr naming the token is redacted", r.returncode != 0 and GOOD not in r.err, r.err)
        sha = heartbeat.run_cmd(["git", "hash-object", "-w", "--stdin"], cwd=ckp, inp=gz, timeout=60).out
        r = heartbeat.run_cmd(["git", "cat-file", "blob", sha], cwd=ckp, timeout=60)
        check("g. with a token saved, git cat-file of a .gz blob through run_cmd comes back byte for byte",
              r.returncode == 0 and r.stdout == gz, (r.returncode, len(r.stdout or b""), len(gz)))
        st = gh_auth.status()
        check("g. status() says set, never the value", st["set"] and GOOD not in json.dumps(st))
        check("g. autoupdate.status()['gh_token'] says set, never the value",
              au._token_state().startswith("set") and GOOD not in au._token_state())

        # ---------------------------------------------------------------- j. the self-test
        Srv.mode = "private"
        out = []
        rc = gh_auth.selftest(root=os.path.join(tmp, "pcbot"), say=out.append, url=url)
        joined = "\n".join(out)
        check("j. self-test with a good write token: 0, update + control OK, can push, says PRIVATE",
              rc == 0 and "update (branch pc): reads" in joined and "control" in joined and "can push" in joined
              and "PRIVATE" in joined, joined)
        check("g. the self-test output holds no token", GOOD not in joined)
        gh_auth.save_token(READ)
        out = []
        rc = gh_auth.selftest(root=os.path.join(tmp, "pcbot"), say=out.append, url=url)
        joined = "\n".join(out)
        check("j. self-test with a read-only token: 0 and says READ-ONLY", rc == 0 and "READ-ONLY" in joined, joined)
        gh_auth.save_token(BAD)
        out = []
        rc = gh_auth.selftest(root=os.path.join(tmp, "pcbot"), say=out.append, url=url)
        check("j. self-test with a refused token on a PRIVATE repo: 1 (the owner sees FIX)", rc == 1 and BAD not in "\n".join(out))
        Srv.mode = "public"
        gh_auth.forget()
        out = []
        gh_auth.selftest(root=os.path.join(tmp, "pcbot"), say=out.append, url=url)
        check("j. no token + public repo: says PUBLIC and that the sign-in is used", "PUBLIC" in "\n".join(out)
              and "No token saved" in "\n".join(out), out)

        # ---------------------------------------------------------------- h. storage rules
        check("h. a malformed token is refused", not gh_auth.save_token("hello")[0] and not os.path.exists(tokfile))
        inside = os.path.join(ROOT, "data", "github_token.txt")
        check("h. a token file inside the bot folder is refused (save)",
              not gh_auth.save_token(GOOD, env={gh_auth.FILE_ENV: inside})[0] and not os.path.exists(inside))
        check("h. ... and never loaded", gh_auth.load_token({gh_auth.FILE_ENV: os.path.join(ROOT, "README.md")}) is None)
        gh_auth.save_token(GOOD)
        check("h. OLYMPUS_GH_TOKEN_OFF=1 turns it off", gh_auth.load_token({**os.environ, gh_auth.OFF_ENV: "1"}) is None
              and gh_auth.load_token() == GOOD)
        check("h. the default path is outside the repo (Windows: %LOCALAPPDATA%\\Olympus)",
              gh_auth.token_path({"LOCALAPPDATA": os.path.join(tmp, "Local")}) == os.path.join(tmp, "Local", "Olympus", "github_token.txt")
              and not gh_auth.inside_repo(gh_auth.token_path({"LOCALAPPDATA": "relative"})))
        check("h. real scope = only the Olympus repo on github.com", all(u.lower().startswith("https://github.com/dcondax1-wq/olympus")
                                                                       for u in orig_scope()) and len(orig_scope()) >= 2)

        # ---------------------------------------------------------------- g. --setup CLI: token from stdin, never echoed
        gh_auth.forget()
        p = subprocess.run([sys.executable, "-X", "utf8", "-m", "engine.gh_auth", "--setup", "--stdin"], cwd=ROOT,
                           input=GOOD + "\n", capture_output=True, text=True, timeout=120,
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        check("g. --setup saves the token and prints it nowhere", os.path.isfile(tokfile) and GOOD not in p.stdout + p.stderr,
              (p.stdout + p.stderr)[-300:])
        p = subprocess.run([sys.executable, "-m", "engine.gh_auth", "--status"], cwd=ROOT, capture_output=True, text=True,
                           timeout=60)
        check("g. --status prints set, never the value", '"set": true' in p.stdout and GOOD not in p.stdout, p.stdout)
        check("h. the bat runs the hidden-input setup", "-m engine.gh_auth --setup" in
              open(os.path.join(ROOT, "tools", "bat", "GITHUB_TOKEN.bat")).read())
        with open(os.path.join(ROOT, "tools", "bat", "GITHUB_TOKEN.bat"), "rb") as fh:
            check("h. the bat has CRLF line ends", b"\r\n" in fh.read())
    finally:
        gh_auth.scope_urls = orig_scope
        try:
            _au.trusted_url = _orig_trusted
        except NameError:
            pass
        if srv:
            srv.shutdown()
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)
    t2 = tempfile.mkdtemp()
    try:
        _test_no_erase(t2)
    finally:
        shutil.rmtree(t2, ignore_errors=True)
    n = len(RESULTS)
    print(f"\n{sum(RESULTS)}/{n} passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
