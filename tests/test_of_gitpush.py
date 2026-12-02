"""wave-ofgit 2026-12-02: the PC's order-flow summary year to branch of-store by git (engine/ofgitpush) + the cloud's restore
(tools/of_backfill.py) checking the PC's per-month signature. A fake remote (a local bare repo), synthetic ticks, a throwaway
signing key: no network, nothing in data/ or logs/.
    python -X utf8 -m tests.test_of_gitpush
"""
from __future__ import annotations

import ast
import datetime as dt
import gzip
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
RES: list = []
BANNED = ("engine.ninjatrader", "engine.live", "engine.tradovate", "engine.lit_live", "engine.account_b", "server")


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:400]}"), flush=True)


def ts(y, mo, d, hh, mm=0):
    from zoneinfo import ZoneInfo
    return int(dt.datetime(y, mo, d, hh, mm, tzinfo=ZoneInfo("America/New_York")).timestamp())


def make_days(dp, days, n=4000):
    from engine import ofsum
    for i, d in enumerate(days):
        ofsum.write_day(d, os.path.join(dp, "days"), x=ofsum.synth_day(d, n=n, seed=300 + i))


def raw_of(day_dir):
    out = {}
    for f in sorted(os.listdir(os.path.join(day_dir, "of"))):
        if f == "manifest.json":
            continue
        b = open(os.path.join(day_dir, "of", f), "rb").read()
        out[f] = gzip.decompress(b) if f.endswith(".gz") else b
    return out


def git(*a, cwd=None):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)


def branch_files(remote):
    r = git("--git-dir", remote, "ls-tree", "--name-only", "refs/heads/of-store")
    return sorted(r.stdout.split()) if r.returncode == 0 else []


def schedule_checks():
    from engine import ofgitpush as GP
    flat = lambda: None                                                          # noqa: E731
    check("a. off by default (no switch file, no env)", not GP.enabled({}, switch="/nonexistent/x.json"))
    check("a. LE_OF_GITPUSH=0 wins over the switch", not GP.enabled({"LE_OF_GITPUSH": "0"}))
    check("a. not in the weekday session (Wed 03:00 ET)", not GP.due({}, ts(2026, 12, 2, 3, 0), flat)[0])
    check("a. not before 17:02 ET (Wed 16:30)", not GP.due({}, ts(2026, 12, 2, 16, 30), flat)[0])
    check("a. due Wed 17:05 ET when flat", GP.due({}, ts(2026, 12, 2, 17, 5), flat)[0])
    check("a. due Thu 01:00 ET (same night)", GP.due({}, ts(2026, 12, 3, 1, 0), flat)[0]
          and GP.night_key(ts(2026, 12, 3, 1, 0)) == GP.night_key(ts(2026, 12, 2, 17, 5)) == "2026-12-02")
    check("a. not at 01:40 ET (20 min before the session)", not GP.due({}, ts(2026, 12, 3, 1, 40), flat)[0])
    check("a. not when an account is open", not GP.due({}, ts(2026, 12, 2, 17, 5), lambda: "ATLAS 1 open")[0])
    import engine.autoupdate as AU
    keep = AU.files_flat_reason
    AU.files_flat_reason = lambda root: 1 / 0
    try:
        check("a. a broken flat check = not flat (fails closed)", GP.flat_reason() is not None)
    finally:
        AU.files_flat_reason = keep
    st = {"nights": {"2026-12-02": {"ok": True}}}
    check("a. one good push a night", not GP.due(st, ts(2026, 12, 2, 20, 0), flat)[0] and GP.due(st, ts(2026, 12, 3, 17, 5), flat)[0])
    st = {"nights": {"2026-12-02": {"starts": GP.MAX_STARTS}}}
    check("a. at most MAX_STARTS tries a night", not GP.due(st, ts(2026, 12, 2, 23, 0), flat)[0])
    st = {"nights": {"2026-12-02": {"starts": 1, "last_t": ts(2026, 12, 2, 17, 5)}}}
    check("a. a retry waits RETRY_GAP_S", not GP.due(st, ts(2026, 12, 2, 17, 20), flat)[0] and GP.due(st, ts(2026, 12, 2, 17, 40), flat)[0])
    check("a. a refused sign-in stops the nightly tries", not GP.due({"needs_signin": True}, ts(2026, 12, 2, 17, 5), flat)[0])
    check("a. ~315 days at 160 a night = 2 nights", GP.nights_left(315) == 2 and GP.nights_left(0) == 0)
    pc = ["2026-09-01", "2026-09-02", "2026-10-01", "2026-10-02", "2026-10-05", "2026-11-03"]
    p = GP.plan(pc, {"2026-10": {"2026-10-01"}}, night_days=3)
    check("a. plan: newest month first, whole months, only missing days, capped",
          p == [("2026-11", ["2026-11-03"]), ("2026-10", ["2026-10-02", "2026-10-05"])], p)
    check("a. plan: the first month always goes (even over the cap)", GP.plan(pc, {}, night_days=1) == [("2026-11", ["2026-11-03"])])


def hook_checks(td):
    from engine import ofgitpush as GP
    w = os.path.join(td, "hookw")
    sw = os.path.join(td, "sw.json")
    now = ts(2026, 12, 2, 17, 10)
    started = []
    sp = lambda w_: started.append(w_) or 4242                                    # noqa: E731
    check("b. hook: off = nothing started", GP.maybe_run(now, env={}, say=lambda *_: None, work=w, spawn_fn=sp, flat_fn=lambda: None,
                                                         switch=sw) is None and not started)
    GP.set_switch(True, "test", switch=sw)
    env = {"LE_OF_GITPUSH": "1"}
    pid = GP.maybe_run(now, env=env, say=lambda *_: None, work=w, spawn_fn=sp, flat_fn=lambda: None)
    check("b. hook: on + due = one child", pid == 4242 and len(started) == 1)
    st = json.load(open(os.path.join(w, "state.json")))
    check("b. hook: the start is counted for the night", st["nights"]["2026-12-02"]["starts"] == 1)
    pid2 = GP.maybe_run(now + 300, env=env, say=lambda *_: None, work=w, spawn_fn=sp, flat_fn=lambda: None)
    check("b. hook: not again 5 min later", pid2 is None and len(started) == 1)
    check("b. hook: never raises (a spawn that blows up)", GP.maybe_run(now + 4000, env=env, say=lambda *_: None, work=w,
                                                                       spawn_fn=lambda w_: 1 / 0, flat_fn=lambda: None) is None)


def flow_checks(td):
    import importlib
    from engine import ofgitpush as GP, ofpack, datapipe as DP
    from tools import status_sign as SS
    OB = importlib.import_module("tools.of_backfill")
    priv, vk = SS.keygen()
    _p2, vk_other = SS.keygen()
    dp = os.path.join(td, "dp")
    pc_days = ["2026-08-04", "2026-08-05", "2026-09-01", "2026-09-02", "2026-09-03", "2026-10-01", "2026-10-02", "2026-11-02"]
    make_days(dp, pc_days)
    remote = os.path.join(td, "remote.git")
    git("init", "-q", "--bare", remote)
    w = os.path.join(td, "w")
    g = DP.Git(os.path.join(td, "scratch.git"), cwd=td)
    kw = dict(work=w, dp_work=dp, url=remote, g=g, build=lambda: {}, sign_key=priv, flat_fn=lambda: None, say=lambda *_: None)

    r0 = GP.run(ts(2026, 12, 2, 17, 10), dry=True, **kw)
    check("c. dry run: nothing pushed", r0.get("dry") and branch_files(remote) == [], r0)
    r0b = GP.run(ts(2026, 12, 2, 17, 10), may_push=lambda: False, **kw)
    check("c. not the owner's PC (pc_identity): nothing pushed", r0b.get("dry") and branch_files(remote) == [], r0b)
    r0c = GP.run(ts(2026, 12, 2, 17, 10), **{**kw, "flat_fn": lambda: "LIT open"})
    check("c. not flat right before the push: nothing pushed", not r0c["ok"] and branch_files(remote) == [] and "flat" in r0c["why"], r0c)
    r0d = GP.run(ts(2026, 12, 2, 17, 10), still_ok=lambda: False, **kw)
    check("rt. the window / time limit is asked again right before the push (child late = nothing pushed)",
          not r0d["ok"] and branch_files(remote) == [] and "window" in r0d["why"], r0d)
    stp = os.path.join(w, "state.json")

    def hook_writes():                                   # the hook counts a start AFTER the child read its state
        st0 = json.load(open(stp))
        st0["nights"]["2026-12-02"].update(starts=2, last_t=ts(2026, 12, 2, 17, 9))
        json.dump(st0, open(stp, "w"))
        return {}
    GP.run(ts(2026, 12, 2, 17, 10), dry=True, **{**kw, "build": hook_writes})
    st1 = json.load(open(stp))
    check("rt. the child keeps the hook's start count / retry time (state read again at its end)",
          st1["nights"]["2026-12-02"].get("starts") == 2 and st1["nights"]["2026-12-02"].get("last_t") == ts(2026, 12, 2, 17, 9), st1)
    os.remove(stp)

    r1 = GP.run(ts(2026, 12, 2, 17, 12), night_days=3, **kw)
    check("c. night 1: newest months first, capped (11 + 10 = 3 days)", r1["ok"] and r1["months"] == ["2026-11", "2026-10"]
          and r1["added"] == 3 and r1["missing"] == 5, r1)
    check("c. night 1: branch holds 2 month files + index.json", branch_files(remote) == ["2026-10.ofp", "2026-11.ofp", "index.json"],
          branch_files(remote))
    idx = json.loads(git("--git-dir", remote, "show", "refs/heads/of-store:index.json").stdout)
    check("c. each month the PC wrote is signed (pcsig verifies with the PC key)",
          all(SS.verify_text(idx[m]["pcsig"], vk) for m in ("2026-10", "2026-11")) and idx["_total"]["days"] == 3, idx.get("_total"))
    st = json.load(open(os.path.join(w, "state.json")))
    check("c. state: night ok, 5 to go, ~1 night", st["nights"]["2026-12-02"]["ok"] and st["last"]["missing"] == 5
          and "5 to go" in GP.status_line(st), GP.status_line(st))

    # the cloud: a fresh session restores what the PC pushed, byte for byte, with the signature checked
    repo2 = os.path.join(td, "repo2")
    git("init", "-q", repo2)
    fresh = os.path.join(td, "fresh")
    n = OB.restore(fresh, os.path.join(td, "store2"), remote=remote, repo=repo2, vk=vk)
    same = n == 3 and all(raw_of(os.path.join(fresh, d)) == raw_of(os.path.join(dp, "days", d)) for d in OB.of_days(fresh))
    check("d. cloud --restore-only: the PC's 3 days, byte for byte", same, (n, OB.of_days(fresh)))

    # the cloud pushes a month the PC does not have (a seeded day), then the PC's night 2 keeps it
    cloud_out = os.path.join(td, "cloud_out")
    make_days(os.path.join(td, "cdp"), ["2026-09-04"])
    os.makedirs(os.path.join(cloud_out), exist_ok=True)
    import shutil
    shutil.copytree(os.path.join(td, "cdp", "days", "2026-09-04"), os.path.join(cloud_out, "2026-09-04"))
    repo3 = os.path.join(td, "repo3")
    git("init", "-q", repo3)
    store3 = os.path.join(td, "store3")
    OB.save(cloud_out, store3)                                                   # the cloud holds ONLY 2026-09 (1 day)
    ok, why = OB.push(store3, remote=remote, repo=repo3, sleep=lambda s: None)
    files = branch_files(remote)
    check("e. a cloud push keeps the PC's months it does not hold", ok and files == ["2026-09.ofp", "2026-10.ofp", "2026-11.ofp", "index.json"],
          (ok, why, files))
    idx = json.loads(git("--git-dir", remote, "show", "refs/heads/of-store:index.json").stdout)
    check("e. ... and their index entries (pcsig kept)", idx.get("2026-11", {}).get("pcsig") and idx["_total"]["days"] == 4, idx.get("_total"))

    r2 = GP.run(ts(2026, 12, 3, 17, 10), night_days=3, **kw)
    check("f. night 2: resumes where the branch stops (2026-09 merged, 08 next night)", r2["ok"] and r2["months"] == ["2026-09"]
          and r2["added"] == 3 and r2["missing"] == 2, r2)
    sep = ofpack.unpack(subprocess.run(["git", "--git-dir", remote, "show", "refs/heads/of-store:2026-09.ofp"],
                                       capture_output=True).stdout)
    check("f. merge: the cloud's own day 2026-09-04 is still in the month", GP.days_of(sep) == {"2026-09-01", "2026-09-02", "2026-09-03",
                                                                                              "2026-09-04"}, sorted(GP.days_of(sep)))
    r3 = GP.run(ts(2026, 12, 4, 17, 10), night_days=3, **kw)
    check("f. night 3: the rest (2026-08), nothing missing", r3["ok"] and r3["months"] == ["2026-08"] and r3["missing"] == 0, r3)
    tip = git("--git-dir", remote, "rev-parse", "refs/heads/of-store").stdout.strip()
    r4 = GP.run(ts(2026, 12, 5, 17, 10), **kw)
    check("f. night 4: nothing new = no commit", r4["ok"] and r4["added"] == 0 and
          git("--git-dir", remote, "rev-parse", "refs/heads/of-store").stdout.strip() == tip, r4)
    log = git("--git-dir", remote, "log", "--format=%P", "refs/heads/of-store").stdout.split("\n")
    check("f. history only grows (every commit has a parent but the first; never forced)", sum(1 for x in log if x.strip()) == 3, log)

    fresh2 = os.path.join(td, "fresh2")
    n2 = OB.restore(fresh2, os.path.join(td, "store4"), remote=remote, repo=repo2, vk=vk)
    check("g. cloud restore after 3 nights: all 9 days (8 PC + 1 cloud)", n2 == 9 and len(OB.of_days(fresh2)) == 9, n2)
    rw = OB.save(fresh2, os.path.join(td, "store4"))
    check("g. ... and the cloud's save() does not rewrite the PC's months (same content signature)", rw == [], rw)

    # hostile: a month swapped on the branch under the PC's signature / a wrong pinned key
    repo5 = os.path.join(td, "repo5")
    git("init", "-q", repo5)
    bad = ofpack.pack({"days/2026-11-02/of/NQ_meta.json": b'{"x":1}', "days/2026-11-02/of/manifest.json": b'{"day":"2026-11-02"}'})
    blob = subprocess.run(["git", "--git-dir", remote, "hash-object", "-w", "--stdin"], input=bad, capture_output=True).stdout.decode().strip()
    tmp_idx = os.path.join(td, "tidx")
    env = {**os.environ, "GIT_INDEX_FILE": tmp_idx, "GIT_AUTHOR_NAME": "x", "GIT_AUTHOR_EMAIL": "x@x", "GIT_COMMITTER_NAME": "x",
           "GIT_COMMITTER_EMAIL": "x@x"}
    subprocess.run(["git", "--git-dir", remote, "read-tree", tip], env=env, check=True)
    subprocess.run(["git", "--git-dir", remote, "update-index", "--add", "--cacheinfo", f"100644,{blob},2026-11.ofp"], env=env, check=True)
    tree = subprocess.run(["git", "--git-dir", remote, "write-tree"], env=env, capture_output=True, text=True).stdout.strip()
    head = git("--git-dir", remote, "rev-parse", "refs/heads/of-store").stdout.strip()
    c = subprocess.run(["git", "--git-dir", remote, "commit-tree", tree, "-p", head, "-m", "evil"], env=env, capture_output=True,
                       text=True).stdout.strip()
    git("--git-dir", remote, "update-ref", "refs/heads/of-store", c)
    fresh3 = os.path.join(td, "fresh3")
    n3 = OB.restore(fresh3, os.path.join(td, "store5"), remote=remote, repo=repo5, vk=vk)
    check("h. a month swapped under the PC's signature is NOT used", "2026-11-02" not in OB.of_days(fresh3) and n3 == 8, (n3, OB.of_days(fresh3)))
    git("--git-dir", remote, "update-ref", "refs/heads/of-store", head)
    fresh4 = os.path.join(td, "fresh4")
    n4 = OB.restore(fresh4, os.path.join(td, "store6"), remote=remote, repo=repo5, vk=vk_other)
    check("h. a pinned key that is not the PC's: its signed months are NOT used (the cloud-only month still is)",
          OB.of_days(fresh4) == ["2026-09-04"] or (n4 == 0 and not OB.of_days(fresh4)), OB.of_days(fresh4))
    ok_u, _w = GP.verify_month("2026-09.ofp", b"x", {"days": 1}, vk)
    check("h. a month with no pcsig (cloud-written) is checked as before", ok_u)
    return remote


def auth_checks(td):
    from engine import ofgitpush as GP, datapipe as DP
    dp = os.path.join(td, "dpa")
    make_days(dp, ["2026-10-06"])
    remote = os.path.join(td, "deny.git")
    git("init", "-q", "--bare", remote)
    hook = os.path.join(remote, "hooks", "pre-receive")
    with open(hook, "w") as fh:
        fh.write("#!/bin/sh\necho 'Permission to dcondax1-wq/Olympus.git denied to someone.' >&2\nexit 1\n")
    os.chmod(hook, 0o755)
    w = os.path.join(td, "wa")
    r = GP.run(ts(2026, 12, 2, 17, 10), work=w, dp_work=dp, url=remote, g=DP.Git(os.path.join(td, "scratch_a.git"), cwd=td),
               build=lambda: {}, sign_key=None, flat_fn=lambda: None, say=lambda *_: None)
    st = json.load(open(os.path.join(w, "state.json")))
    check("i. GitHub refuses the push: not ok, needs the owner's one-time sign-in, nightly tries stop",
          not r["ok"] and st.get("needs_signin") and not GP.due(st, ts(2026, 12, 3, 17, 10), lambda: None)[0]
          and "--signin" in GP.status_line(st), (r, st))
    r2 = GP.run(ts(2026, 12, 2, 17, 10), work=os.path.join(td, "wb"), dp_work=dp, url=os.path.join(td, "nope.git"),
                g=DP.Git(os.path.join(td, "scratch_b.git"), cwd=td), build=lambda: {}, flat_fn=lambda: None, say=lambda *_: None)
    check("i. an unreachable repo: not ok, never raises", not r2["ok"] and r2.get("why"), r2)
    # wave-ofgit-rt: a month file on the branch this PC cannot read (a newer format, damage) is never rewritten
    remote = os.path.join(td, "badm.git")
    git("init", "-q", "--bare", remote)
    seed = os.path.join(td, "seed")
    git("init", "-q", seed)
    with open(os.path.join(seed, "2026-10.ofp"), "wb") as fh:
        fh.write(b"NOT-AN-OFP-FILE")
    git("-C", seed, "add", "-A")
    git("-C", seed, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "seed")
    git("-C", seed, "push", "-q", remote, "HEAD:refs/heads/of-store")
    r3 = GP.run(ts(2026, 12, 2, 17, 10), work=os.path.join(td, "wc"), dp_work=dp, url=remote,
                g=DP.Git(os.path.join(td, "scratch_c.git"), cwd=td), build=lambda: {}, flat_fn=lambda: None, say=lambda *_: None)
    kept = subprocess.run(["git", "--git-dir", remote, "show", "of-store:2026-10.ofp"], capture_output=True).stdout
    check("rt. an unreadable month on the branch is left as it is (not overwritten by the PC)",
          r3["ok"] and kept == b"NOT-AN-OFP-FILE" and r3.get("added") == 0, (r3, kept[:20]))


def safety_checks():
    src = open(os.path.join(ROOT, "engine", "ofgitpush.py"), encoding="utf-8").read()
    t = ast.parse(src)
    imp = set()
    for n in ast.walk(t):
        if isinstance(n, ast.Import):
            imp |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            imp |= {("engine." if n.level else "") + (n.module or "")}
    check("j. engine/ofgitpush imports nothing that can trade", not any(i.startswith(b) for i in imp for b in BANNED), imp)
    check("j. it only ever writes branch of-store (no force push, no pc/main)", "--force" not in src and '"+' not in src.split("def commit_push")[1]
          and 'BRANCH = "of-store"' in src and "refs/heads/pc" not in src and "refs/heads/main" not in src)
    users = subprocess.run(["git", "grep", "-l", "ofgitpush", "--", "engine/live.py", "engine/lit_live.py", "server.py",
                            "engine/ninjatrader.py", "engine/account_b.py"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    check("j. no live-loop file imports it", users == "", users)
    ig = subprocess.run(["git", "check-ignore", "data/of_gitpush.json", "data/ofgitpush_pub.git/x", "logs/ofgitpush/state.json"],
                        cwd=ROOT, capture_output=True, text=True).stdout.split()
    check("j. its switch, scratch git dir and state are gitignored", len(ig) == 3, ig)


def main():
    with tempfile.TemporaryDirectory() as td:
        schedule_checks()
        hook_checks(td)
        flow_checks(td)
        auth_checks(td)
        safety_checks()
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
