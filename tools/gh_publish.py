"""Publish the phone site to GitHub Pages (dcondax1-wq.github.io) from the cloud (owner 2026-11-18: "get it off Netlify, do it
through GitHub, keep a backup"). Netlify stays up as the backup host.

    python tools/gh_publish.py            build (pc_publish folder provider = privacy pass + lite set), copy, commit, push
    python tools/gh_publish.py --dry-run  build and copy only, no commit / push

What goes out: exactly pc_publish's privacy-checked folder output, minus runs/ (2,300 backtest files, 233 MB; the Netlify site
never had them), plus the 3D Data City (privacy-checked file by file), plus .nojekyll. A cloud build has no NinjaTrader, so every
"connected": false in home.json / data.json becomes null (unknown): the live PC feed (ntfy) is the only source of connection state,
never a cloud build. No daily maximum (owner 2026-12-30: "get rid of that max update thing"); nothing is pushed when nothing changed.
Never touches the trading bot, live_model*.json or any order."""
from __future__ import annotations
try:  # no black console flashes from its git children on Windows (engine/nowindow.py, night-noflash 2026-12-05)
    import os as _nw_os, sys as _nw_sys
    _nw_d = _nw_os.path.dirname(_nw_os.path.abspath(__file__))
    while not _nw_os.path.isfile(_nw_os.path.join(_nw_d, "engine", "nowindow.py")) and _nw_os.path.dirname(_nw_d) != _nw_d:
        _nw_d = _nw_os.path.dirname(_nw_d)
    if _nw_d not in _nw_sys.path:
        _nw_sys.path.append(_nw_d)
    import engine.nowindow  # noqa: F401
except Exception:  # noqa: BLE001
    pass

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
REPO = os.environ.get("LE_GH_SITE_DIR", "/home/user/dcondax1-wq.github.io")
WORK = os.environ.get("LE_GH_SITE_WORK", os.path.join(ROOT, "data", "gh_publish"))
# No daily maximum since 2026-12-30 (was 4, 6, then 10 a day; owner: "get rid of that max update thing"). GitHub Pages itself builds
# about 10 times an HOUR, so put changes together instead of sending many small ones.
SKIP = ("runs/",)
NAME, EMAIL = "dcondax1-wq", "dcondax1-wq@users.noreply.github.com"


def unknown_connection(obj):
    """Every "connected": False -> None, recursively (a cloud build cannot know). Returns how many were changed."""
    n = 0
    if isinstance(obj, dict):
        for k, v in list(obj.items()):
            if k == "connected" and v is False:
                obj[k] = None
                n += 1
            else:
                n += unknown_connection(v)
    elif isinstance(obj, list):
        for v in obj:
            n += unknown_connection(v)
    return n


def run(*cmd, cwd=None, check=True):
    return subprocess.run(cmd, cwd=cwd, check=check, text=True, capture_output=True)


def _git_dir_busy(repo) -> bool:
    """A rebase / merge left half-done in the Pages clone (12-21: one hung the clone and the next publish pushed nothing)."""
    g = os.path.join(repo, ".git")
    return any(os.path.exists(os.path.join(g, x)) for x in ("rebase-merge", "rebase-apply", "MERGE_HEAD"))


def clean_clone(repo) -> None:
    """Abort a rebase / merge an earlier run left in the Pages clone, so this publish starts from a branch, not a detached HEAD."""
    if os.path.exists(os.path.join(repo, ".git", "rebase-merge")) or os.path.exists(os.path.join(repo, ".git", "rebase-apply")):
        run("git", "rebase", "--abort", cwd=repo, check=False)
    if os.path.exists(os.path.join(repo, ".git", "MERGE_HEAD")):
        run("git", "merge", "--abort", cwd=repo, check=False)


def push_site(repo) -> tuple:
    """Push the new site commit to main -> (ok, why). The site moves on between our build and our push (the watch's
    nq/updates.json, the Kalshi cloud run's kalshi/cloud_paper.json, another chat's publish): rebase onto it; where both
    changed a file our commit wins (it is the newer full build), files only the remote has are kept. 2026-12-21: a clash on
    .olympus_manifest.json left the rebase half-done, HEAD detached on the remote's commit, and the retry pushed THAT commit
    ("Everything up-to-date") while printing "published": now the push only counts when origin/main holds our commit."""
    mine = run("git", "rev-parse", "HEAD", cwd=repo).stdout.strip()
    p = run("git", "-c", "push.negotiate=true", "push", "origin", "HEAD:main", cwd=repo, check=False)
    if p.returncode:
        r = run("git", "pull", "--rebase", "-q", "origin", "main", cwd=repo, check=False)
        if r.returncode and _git_dir_busy(repo):
            for _ in range(50):                       # one site commit = one rebase step; guard anyway
                unmerged = run("git", "diff", "--name-only", "--diff-filter=U", cwd=repo).stdout.split()
                if unmerged:                          # during a rebase "theirs" = the commit being replayed = our build
                    run("git", "checkout", "--theirs", "--", *unmerged, cwd=repo, check=False)
                run("git", "add", "-A", cwd=repo, check=False)
                c = subprocess.run(["git", "rebase", "--continue"], cwd=repo, text=True, capture_output=True,
                                   env={**os.environ, "GIT_EDITOR": "true"})
                if c.returncode == 0 or not _git_dir_busy(repo):
                    break
        if _git_dir_busy(repo):
            why = run("git", "status", cwd=repo, check=False).stdout
            clean_clone(repo)
            return False, "the rebase onto the newer site could not finish (clone reset to its branch):\n" + why
        mine = run("git", "rev-parse", "HEAD", cwd=repo).stdout.strip()
        p = run("git", "-c", "push.negotiate=true", "push", "origin", "HEAD:main", cwd=repo, check=False)
        if p.returncode:
            return False, p.stderr
    run("git", "fetch", "-q", "origin", "main", cwd=repo, check=False)
    if run("git", "merge-base", "--is-ancestor", mine, "origin/main", cwd=repo, check=False).returncode:
        return False, "origin/main does not hold the new site commit " + mine[:9]
    return True, ""


def mirror(out, repo, skip=SKIP):
    """out -> repo (keep .git, never runs/): copy only files whose bytes differ, delete only files that are gone. Before
    (2026-11-20) the whole Pages copy was deleted and every file copied again: git then re-hashed ~280 MB of new mtimes on every
    publish. -> (copied, removed)."""
    import filecmp
    want = set()
    copied = removed = 0
    for base, dirs, files in os.walk(out):
        rel_base = os.path.relpath(base, out).replace(os.sep, "/")
        rel_base = "" if rel_base == "." else rel_base + "/"
        dirs[:] = [d for d in dirs if not (rel_base + d + "/").startswith(skip)]
        for f in files:
            rel = rel_base + f
            want.add(rel)
            src, dst = os.path.join(base, f), os.path.join(repo, *rel.split("/"))
            if os.path.isfile(dst) and os.path.getsize(dst) == os.path.getsize(src) and filecmp.cmp(src, dst, shallow=False):
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            copied += 1
    for base, dirs, files in os.walk(repo, topdown=False):
        rel_base = os.path.relpath(base, repo).replace(os.sep, "/")
        if rel_base == ".git" or rel_base.startswith(".git/"):
            continue
        rel_base = "" if rel_base == "." else rel_base + "/"
        for f in files:
            if rel_base + f not in want and rel_base + f != ".nojekyll":
                os.remove(os.path.join(base, f))
                removed += 1
        if rel_base and not os.listdir(base):
            os.rmdir(base)
    return copied, removed


KEEP_NEWER = ("nq/updates.json",    # w8-watch rt 2026-12-03: tools/claude_watch.py --push refreshes it in the Pages copy between publishes
              "cronos/status.json")  # night-prometheus 2026-12-10: a publish that cannot read the cronos branch wrote "No job log yet" over
                                     # the CRONOS nightly's real run log (the site said "no job log" while the nightly ran); the newer "t" wins


def keep_newer(out, repo, rels=KEEP_NEWER):
    """A file the Pages copy holds a NEWER version of (its JSON "t") than this build is kept: without this every publish put the
    repo's snapshot of the Updates spot back over Claude's fresher check (hours old lines on the phone). -> how many kept."""
    kept = 0
    for rel in rels:
        src, dst = os.path.join(repo, *rel.split("/")), os.path.join(out, *rel.split("/"))
        try:
            with open(src, encoding="utf-8") as fh:
                live = json.load(fh)
            with open(dst, encoding="utf-8") as fh:
                built = json.load(fh)
            if float(live.get("t") or 0) > float(built.get("t") or 0):
                shutil.copy2(src, dst)
                kept += 1
        except (OSError, ValueError, TypeError, AttributeError):
            continue
    return kept


def pushes_today(log_path, today):
    try:
        with open(log_path, encoding="utf-8") as fh:
            return sum(1 for line in fh if line.startswith(today))
    except OSError:
        return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--owner-asked", action="store_true",
                    help="kept so older commands still work: there is no daily maximum any more (12-30)")
    a = ap.parse_args(argv)
    if not os.path.isdir(os.path.join(REPO, ".git")):
        print(f"[FIX] no clone at {REPO}: add_repo dcondax1-wq/dcondax1-wq.github.io, then clone it there")
        return 1
    log_path = os.path.join(WORK, "pushes.log")
    out = os.path.join(WORK, "out")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out, exist_ok=True)
    try:                                              # the live chart's levels for the next session (15 s, no network); a failure keeps the last good file
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "livechart_today.py")], cwd=ROOT, capture_output=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        pass
    env = dict(os.environ, LE_DASH_BUILD="1")   # the cloud build refreshes business/dash.json (never on the PC: tools/build_web_dashboard.py)
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "pc_publish.py"), "--work", WORK, "--provider", "folder",
                        "--folder", out, "--force", "--strict"], cwd=ROOT, text=True, capture_output=True, env=env)
    if r.returncode:
        print("[FIX] build failed:\n" + r.stdout[-800:] + r.stderr[-800:])
        return 1
    from tools import site_privacy
    site = os.path.join(WORK, "site")
    from agency.nightly import hold      # drafts made for a real shop stay off the site until the owner's yes to that shop
    held = hold.strip(site)
    if held:
        print(f"[hold] {len(held)} shop drafts kept off the site")
    dc = os.path.join(site, "datacity")
    for base, _, files in os.walk(dc):
        for f in files:
            full = os.path.join(base, f)
            rel = os.path.relpath(full, site).replace(os.sep, "/")
            raw = open(full, "rb").read() if f.endswith(".json") else None
            if site_privacy.private_file(rel, raw):
                continue
            dst = os.path.join(out, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(full, dst)
    from tools import motion_tag           # owner 2027-01-01 "Move every page": a page a builder wrote again gets the motion script back
    motion_tag.main(["--apply", out])
    from tools import alive_tag            # and the page that stood still by itself gets its quiet scene back (renaissance/alive.js)
    alive_tag.main(["--apply", out])
    changed = 0
    for name in ("home.json", "data.json"):
        p = os.path.join(out, name)
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as fh:
                d = json.load(fh)
            n = unknown_connection(d)
            if n:
                with open(p, "w", encoding="utf-8") as fh:
                    json.dump(d, fh, separators=(",", ":"))
                changed += n
    clean_clone(REPO)                                 # a half-done rebase from an earlier run (12-21) would pin HEAD
    keep_newer(out, REPO)
    copied, removed = mirror(out, REPO)
    open(os.path.join(REPO, ".nojekyll"), "a").close()
    print(f"[OK] mirror: {copied} file(s) copied, {removed} removed (unchanged files untouched)")
    print(f"[OK] site copied ({changed} cloud 'not connected' flags set to unknown)")
    if a.dry_run:
        return 0
    run("git", "add", "-A", cwd=REPO)
    if not run("git", "status", "--porcelain", cwd=REPO).stdout.strip():
        print("[OK] nothing changed: nothing pushed")
        return 0
    sha = run("git", "rev-parse", "--short", "HEAD", cwd=ROOT).stdout.strip()
    run("git", "-c", f"user.name={NAME}", "-c", f"user.email={EMAIL}", "commit", "-qm", f"Olympus phone site ({sha})", cwd=REPO)
    ok, why = push_site(REPO)
    if not ok:
        print("[FIX] push failed:\n" + why[-600:])
        return 1
    os.makedirs(WORK, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(f"{dt.datetime.now(dt.timezone.utc).isoformat()} {sha}\n")
    print("[OK] published: https://dcondax1-wq.github.io/jarvis/ (live in about a minute)")
    return 0


def turn(argv=None) -> int:
    """main() in turn with the owner's other Claude (tools/two_claudes.py, 2027-01-02): one publish at a time, and never from a checkout that
    misses what the live site was built from (that would take the other one's pages off again)."""
    argv = sys.argv[1:] if argv is None else list(argv)
    if not set(argv) <= {"--owner-asked"}:
        return main(argv)
    from tools import ship, two_claudes
    with two_claudes.turn("publish"):
        sha = run("git", "rev-parse", "HEAD", cwd=ROOT).stdout.strip()
        why = two_claudes.behind(ROOT, pc=ship.home_remote() or "", live=live_commit()) if two_claudes.enabled() else ""
        if why:
            print(f"[STOP] {why}")
            return 1
        rc = main(argv)
        if rc == 0 and two_claudes.enabled():
            two_claudes.published(sha)
            if run("git", "rev-parse", "HEAD", cwd=ROOT).stdout.strip() != sha:
                print("[..] a commit was made here while the site was being published: it is not live yet, publish again")
        return rc


def live_commit() -> str:
    """The pc commit named by the newest 'Olympus phone site (<sha>)' of the site repository; '' when it cannot be read."""
    try:
        run("git", "fetch", "-q", "origin", cwd=REPO, check=False)
        for ref in ("origin/HEAD", "origin/main", "HEAD"):
            r = run("git", "log", "-1", "--format=%s", "--grep=^Olympus phone site (", ref, cwd=REPO, check=False)
            m = re.search(r"\(([0-9a-f]{7,40})\)", r.stdout) if r.returncode == 0 else None
            if m:
                return m[1]
    except (OSError, subprocess.SubprocessError):
        pass
    return ""


if __name__ == "__main__":
    sys.exit(turn())
