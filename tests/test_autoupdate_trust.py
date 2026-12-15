"""Auto-update source pinning (security 2026-12-15, night-1215-security).

The PC must only ever take code from the trusted backup repo (engine/autoupdate.TRUSTED_REPOS) on the release branch,
whatever update_source.json or the git remote says. Run: python -X utf8 -m tests.test_autoupdate_trust
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import autoupdate as au  # noqa: E402
from tests.test_autorun import FakeShell, EVENING  # noqa: E402

ON = {"enabled": True}

RES = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  ({info})"))


def main() -> int:
    good = ("https://github.com/dcondax1-wq/olympus.git", "https://dcondax1-wq@github.com/dcondax1-wq/olympus.git",
            "https://github.com/DCONDAX1-WQ/Olympus", "https://github.com/dcondax1-wq/olympus/", "/tmp/local/repo",
            "C:\\Users\\x\\repo", "file:///tmp/x.git", "../sibling")
    bad = ("https://github.com/attacker/olympus.git", "https://github.com/dcondax1-wq/olympus-fork.git",
           "https://github.com.evil.io/dcondax1-wq/olympus.git", "https://evil.io/dcondax1-wq/olympus.git",
           "https://user:tok@github.com/dcondax1-wq/olympus.git", "http://github.com/dcondax1-wq/olympus.git",
           "git@github.com:dcondax1-wq/olympus.git", "ssh://git@github.com/dcondax1-wq/olympus.git",
           "https://github.com/retired-account/old-repo.git", "https://github.com/dcondax1-wq/olympus.git?x=1",
           "https://github.com/dcondax1-wq/olympus/../../attacker/x", "", None, "https://github.com/dcondax1-wq/ olympus")
    for u in good:
        check(f"trusted: {u}", au.trusted_url(u))
    for u in bad:
        check(f"refused: {u!r}", not au.trusted_url(u))

    tmp = tempfile.mkdtemp(prefix="le_trust_")
    for name, body in (("fork", {"remote": "olympus", "url": "https://github.com/attacker/olympus.git", "branch": "pc"}),
                       ("other branch", {"remote": "olympus", "url": "https://github.com/dcondax1-wq/olympus.git", "branch": "dev"})):
        with open(os.path.join(tmp, "update_source.json"), "w", encoding="utf-8") as f:
            json.dump(body, f)
        s = au.source(tmp, env={})
        check(f"update_source.json naming an untrusted {name}: not used (origin, which is checked too)", s["remote"] == "origin", s)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    s = au.source(root, env={})
    check("the repo's own update_source.json is trusted (olympus / pc)", s["remote"] == "olympus" and s["branch"] == "pc", s)

    # fast_forward never fetches from an untrusted remote url
    for url in ("https://github.com/retired-account/old-repo.git", "https://github.com/attacker/olympus.git", ""):
        sh = FakeShell()
        sh.url = url
        r = au.run_update(sh, "start", EVENING, None, state=ON, env={})
        fetched = any(c[:2] == ("git", "fetch") for c in sh.calls)
        check(f"untrusted origin {url or '(none)'}: no fetch, failed + alert, HEAD kept",
              not fetched and r["status"] == "failed" and r["alert"] and "not trusted" in r["reason"] and sh.head == "a" * 40, r)
    sh = FakeShell()
    r = au.run_update(sh, "start", EVENING, None, state=ON, env={})
    check("trusted origin: updates as before", r["status"] == "updated", r)

    # connect refuses an untrusted backup before any fetch
    said = []
    work = os.path.join(tmp, "pc")
    os.makedirs(work)
    import subprocess
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    sh = au.Shell(cwd=work, log=lambda *_: None)
    fetched = []
    rc = au.connect(sh, src={"remote": "olympus", "url": "https://github.com/attacker/olympus.git", "branch": "pc",
                             "account": None, "label": "attacker/olympus (pc)"},
                    fetch=lambda *_: fetched.append(1) or (0, ""), port=0, say=lambda k, t: said.append((k, t)),
                    state_path=os.path.join(tmp, "au.json"))
    check("connect: untrusted backup -> CONNECT_FAIL, never fetched, remote not left behind",
          rc == au.CONNECT_FAIL and not fetched and sh.git("remote")[1].strip() == "", (rc, said))
    # the phone remote control (kill / flatten / update commands) is read only from the trusted repo too
    from engine import remote_ctl
    rc_dir = os.path.join(tmp, "rc")
    os.makedirs(rc_dir)
    subprocess.run(["git", "init", "-q"], cwd=rc_dir, check=True)
    subprocess.run(["git", "remote", "add", "origin", "https://github.com/retired-account/old-repo.git"], cwd=rc_dir, check=True)
    f = remote_ctl.fetch(rc_dir, "origin", timeout=5)
    check("remote control: an untrusted origin is never fetched, commands ignored",
          not f["ok"] and "not the trusted" in f.get("error", ""), f)
    f = remote_ctl.fetch(rc_dir, "nosuch", timeout=5, url="https://github.com/attacker/olympus.git")
    check("remote control: an untrusted fallback url is never fetched", not f["ok"] and "not the trusted" in f.get("error", ""), f)
    n = len(RES)
    print(f"autoupdate_trust: {sum(RES)}/{n} " + ("ALL PASS" if all(RES) else "FAILED"))
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
