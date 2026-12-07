"""HISTORY SCAN (ASC-124): tools/history_scan.py on a tiny temp repo with planted FAKE secrets (built at run time from pieces, so this
file holds no full-length key, e-mail or account id itself).

  a. a token added in a normal file and deleted later: found, kind / first / last commit right, 'in HEAD: no', marked LIVE? (rotate)
  b. the same shape under tests/ : a fixture, not LIVE?
  c. an e-mail, a firm account id and a key assignment still in HEAD: found, 'in HEAD: yes'; placeholders (noreply, example.com, a fake id) are not
  d. nothing printed or written holds a full value (report, stdout): masked only
  e. exit code 1 with a LIVE? hit, 0 on a clean repo; data files (.csv) are skipped

  python -X utf8 -m tests.test_history_scan
"""
from __future__ import annotations

import io
import contextlib
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import history_scan as H  # noqa: E402

RES: list = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({str(info)[:300]})" if info and not cond else ""), flush=True)


def git(d, *a):
    r = subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@users.noreply.github.com", *a], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def write(d, rel, text):
    p = os.path.join(d, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)


def main() -> int:
    d = tempfile.mkdtemp(prefix="hscan_")
    try:
        tok = "gh" + "p_" + "Qw7ErTy2UiOp9AsDfGh4JkLz6XcVb1NmQw7E"            # 40 chars, a GitHub token shape (fake)
        mail = "pat" + "ricia.rowe" + "@" + "mail" + "box.net"
        acct = "MF" + "FU" + "EVBLD" + "4829175"                                # firm prefix + a real-looking number
        key = "api" + "_key = '" + "Zq8" + "Lm2" + "Xv5" + "Bn7" + "Cy1" + "Wk4Tr'"
        git(d, "init", "-q", "-b", "main")
        write(d, "app/conf.py", f"TOKEN = '{tok}'\n")
        write(d, "tests/test_x.py", f"FAKE = '{tok}'\n")
        write(d, "data/bars.csv", f"contact {mail}, {tok}\n")
        write(d, "ok.py", "x = 'noreply@example.com'\ny = 'MFFU" + "EV000006016'\nz = 'ops@users.noreply.github.com'\n")
        git(d, "add", "-A")
        git(d, "commit", "-qm", "one")
        c1 = git(d, "rev-parse", "--short", "HEAD")
        write(d, "app/conf.py", f"TOKEN_B = '{tok}'\n")
        write(d, "app/who.py", f"OWNER = '{mail}'\nACCT = '{acct}'\n{key}\n")
        git(d, "add", "-A")
        git(d, "commit", "-qm", "two")
        c2 = git(d, "rev-parse", "--short", "HEAD")
        git(d, "rm", "-q", "app/conf.py")
        git(d, "commit", "-qm", "three")
        out = os.path.join(d, "report.md")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = H.main(["--repo", d, "--out", out])
        rep = open(out, encoding="utf-8").read()
        sc = H.run_scan(d)
        rows = H.collect(sc, d)
        tokrows = [r for r in rows if r["kind"] == "GitHub token"]
        live = [r for r in tokrows if r["cls"] == "LIVE?"]
        check("a. the deleted token is found in app/conf.py, marked LIVE?; the file is gone from HEAD but the same value is still in tests/ ('moved')",
              len(live) == 1 and live[0]["file"] == "app/conf.py" and live[0]["head"] == "moved", tokrows)
        check("a. first commit = the commit that added it, last commit = the newest that added it (a different line re-added it in commit two)",
              live and live[0]["first"].startswith(c1) and live[0]["last"].startswith(c2) and live[0]["n"] == 2, live)
        check("b. the same token under tests/ is a fixture (no rotation)", any(r["cls"] == "fixture" and r["file"] == "tests/test_x.py" for r in tokrows), tokrows)
        em = [r for r in rows if r["kind"] == "email"]
        ac = [r for r in rows if r["kind"] == "broker account id"]
        ky = [r for r in rows if r["kind"] == "key / password assignment"]
        check("c. the e-mail is found once, review class, still in HEAD", len(em) == 1 and em[0]["cls"] == "review" and em[0]["head"] == "yes", em)
        check("c. the real-looking account id is found, the fake one (000006016) and the noreply / example addresses are not",
              len(ac) == 1 and ac[0]["file"] == "app/who.py" and len(em) == 1, (ac, em))
        check("c. the key assignment is found and marked LIVE?", len(ky) == 1 and ky[0]["cls"] == "LIVE?", ky)
        check("d. the report and the output never hold a full secret, e-mail or account id",
              not any(v in rep or v in buf.getvalue() for v in (tok, mail, acct, key.split("'")[1], mail.split("@")[0])))
        check("d. values are masked (first 2, last 2, length)", "gh" + "*" in rep.replace(" ", "") or "gh**" in rep, rep[:200])
        check("e. a data file (.csv) is not scanned: its token / e-mail add no row", all(r["file"] != "data/bars.csv" for r in rows))
        check("e. exit code 1 when something looks live, report written", rc == 1 and "## Rotation list for the owner" in rep and "rotate" in rep)
        clean = tempfile.mkdtemp(prefix="hscan_clean_")
        try:
            git(clean, "init", "-q", "-b", "main")
            write(clean, "a.py", "print('hi')\n")
            git(clean, "add", "-A")
            git(clean, "commit", "-qm", "c")
            with contextlib.redirect_stdout(io.StringIO()):
                rc2 = H.main(["--repo", clean, "--out", os.path.join(clean, "r.md")])
            check("e. a clean repo: exit 0 and 'nothing to rotate'", rc2 == 0 and "nothing to rotate" in open(os.path.join(clean, "r.md"), encoding="utf-8").read())
        finally:
            shutil.rmtree(clean, ignore_errors=True)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    bad = RES.count(False)
    print(f"\n{len(RES) - bad}/{len(RES)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
