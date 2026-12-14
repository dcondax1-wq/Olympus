"""Ship in one command (owner 2026-11-15, "save usage"): checks, then push to the ONE home, dcondax1-wq/Olympus branch pc.

    python tools/ship.py              smoke check + model list check, then push (refuses on a red check or a dirty tree)
    python tools/ship.py --zip DIR    also build the PC code zip (OLYMPUS_BACKUP_<date>_<sha>.zip + .sha256.txt) into DIR
    python tools/ship.py --no-tests   push without the smoke check (only right after you ran the area's own tests)
    python tools/ship.py --no-push    every check (+ the site-data commit), no push: a cloud job then pushes its own branch
Pushes HEAD to dcondax1-wq/Olympus refs/heads/pc only (owner 2026-11-20: "Olympus branch pc is now the main home"): the remote whose
URL is that repo, whatever its name (origin in a fresh clone, olympus on older checkouts). The old demetrades2000-coder/nq-liquidity-engine
repo is never pushed to any more, even when a remote still points at it (docs/AUTO_UPDATE.md)."""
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
import hashlib
import json
import os
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME_REPO, BRANCH = "dcondax1-wq/olympus", "pc"     # the only push target (compared lower-case)
OLD_REPO = "demetrades2000-coder/nq-liquidity-engine"   # retired 2026-11-20: never pushed
ZIP_EXCLUDE = ("research", "data", "docs/shots", "cache")


def sh(*a, check=True):
    r = subprocess.run(list(a), cwd=ROOT, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise SystemExit(f"[STOP] {' '.join(a)}: {(r.stdout + r.stderr).strip()[-400:]}")
    return r.stdout.strip()


def push(remote, ref):
    for i in range(4):
        r = subprocess.run(["git", "push", "-q", remote, f"HEAD:{ref}"], cwd=ROOT, capture_output=True, text=True)
        if r.returncode == 0:
            return True
        print(f"  push {remote} retry {i + 1}: {r.stderr.strip()[-160:]}")
    return False


def _repo_of(url: str) -> str:
    u = (url or "").strip().lower().rstrip("/")
    u = u[:-4] if u.endswith(".git") else u
    u = u.split("github.com", 1)[-1].lstrip(":/")
    return "/".join(u.split("/")[-2:])


def home_remote() -> str | None:
    """The git remote that points at dcondax1-wq/Olympus (None = none; then nothing is pushed)."""
    for name in sh("git", "remote").split():
        if _repo_of(sh("git", "remote", "get-url", "--push", name, check=False)) == HOME_REPO:
            return name
    return None


def build_zip(out):
    os.makedirs(out, exist_ok=True)
    sha = sh("git", "rev-parse", "--short=7", "HEAD")
    day = dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    z = os.path.join(out, f"OLYMPUS_BACKUP_{day}_{sha}.zip")
    sh("git", "archive", "--format=zip", "-9", "-o", z, "HEAD", "--", ".", *[f":(exclude){x}" for x in ZIP_EXCLUDE])
    h = hashlib.sha256(open(z, "rb").read()).hexdigest()
    with open(z[:-4] + ".sha256.txt", "w", encoding="utf-8") as f:
        f.write(f"{h}  {os.path.basename(z)}  {os.path.getsize(z) / 1048576:.1f} MB\n")
    return z


def vault_sync() -> bool:
    """night-reds2 2026-11-23: vault/ is GENERATED from the repo (tools/obsidian_brain.py: STATE.md, docs, research write-ups,
    the app map). A landing that changed those left it stale until the nightly rebuild, and tests.test_obsidian_brain g went
    red on every branch cut from it. Rebuilt here (1-2 s, deterministic) and committed as its own commit before the push.
    True = a rebuild commit was made. A failing build never blocks a ship (the test then says so)."""
    r = subprocess.run([sys.executable, "-X", "utf8", "tools/obsidian_brain.py", "--check"], cwd=ROOT, capture_output=True, text=True)
    if r.returncode == 0:
        return False
    b = subprocess.run([sys.executable, "-X", "utf8", "tools/obsidian_brain.py"], cwd=ROOT, capture_output=True, text=True)
    if b.returncode != 0:
        print(f"  [..] vault rebuild failed: {(b.stdout + b.stderr).strip()[-200:]}")
        return False
    if not sh("git", "status", "--porcelain", "--", "vault", check=False):
        return False
    sh("git", "add", "-A", "--", "vault")
    sh("git", "commit", "-q", "-m", "vault: rebuilt for this landing (tools/obsidian_brain.py)")
    print("  [OK] vault/ was stale: rebuilt and committed")
    return True


# LEAD_CHECKLIST A3 (2026-11-23): the Research Brain / Hub / Lab / Pillars data follow LEDGER, write-ups and decisions; a stale file
# turns tests.test_brain_hub / test_research_hub2 red on the phone site. Order matters: the hub reads brain-data.json.
BUILDERS = (("tools/build_brain_hub.py", "tools/web_public/cities/brain-data.json"),
            ("tools/build_research_hub.py", "tools/web_public/cities/hub-data.json"),
            ("tools/build_strategy_lab.py", "tools/web_public/cities/lab-data.json"),
            ("tools/build_pillars.py", "tools/web_public/pillars/pillars-data.json"),
            ("tools/kgraph_build.py", "tools/web_public/renaissance/kgraph.json"),        # Knowledge Graph (from vault/, after vault_sync)
            ("tools/data_brain_build.py", "tools/web_public/renaissance/databrain.json"),  # the Data tab's source counts
            # Data Port (day-dp 2026-12-14, docs/DATAPORT.md). Order matters: learn + oracle read kgraph.json; market + evidence read
            # genome.json; timeline reads git + vault/ (after vault_sync); compute reads every other builder's output, so it runs last.
            ("tools/dp/learn.py", "tools/web_public/renaissance/dp/data/streams.json"),     # the learning pipeline (+ ledger, see EXTRAS)
            ("tools/dp/genome_build.py", "tools/web_public/renaissance/dp/data/genome.json"),
            ("tools/dp/matrix_build.py", "tools/web_public/renaissance/dp/data/matrix.json"),
            ("tools/dp/market_build.py", "tools/web_public/renaissance/dp/data/market.json"),
            ("tools/dp/evidence_build.py", "tools/web_public/renaissance/dp/data/evidence.json"),
            ("tools/dp/capital_build.py", "tools/web_public/renaissance/dp/data/capital.json"),
            ("tools/dp/opportunity_build.py", "tools/web_public/renaissance/dp/data/opportunity.json"),
            ("tools/dp/decision_build.py", "tools/web_public/renaissance/dp/data/decision.json"),
            ("tools/dp/timeline_build.py", "tools/web_public/renaissance/dp/data/timeline.json"),
            ("tools/dp/oracle_build.py", "tools/web_public/renaissance/dp/data/oracle_index.json"),
            ("tools/dp/bridge_build.py", "tools/web_public/renaissance/dp/data/bridge.json"),
            ("tools/dp/compute_build.py", "tools/web_public/renaissance/dp/data/compute.json"))
# Other files a builder writes besides its main output: committed with it (its own --check covers them). learn.py keeps the
# permanent learning history in research/dataport/ (ledger, state, daily reports); genome_build keeps the permanent rejection ledger.
BUILDER_EXTRAS = {"tools/dp/learn.py": ("research/dataport", "tools/web_public/renaissance/dp/data/sources.json",
                                        "tools/web_public/renaissance/dp/data/journal.json"),
                  "tools/dp/genome_build.py": ("research/dataport/genome_seen.json", "tools/web_public/renaissance/dp/data/genome_detail.json"),
                  "tools/dp/oracle_build.py": ("tools/web_public/renaissance/dp/data/briefing.json",)}
SITE_REL = "tools/web_public"
FIXTURE_RX = re.compile(r"(^|/)[\w-]*fixture\.json$")


def _owned():
    """rel -> True for the builder-owned archives and page examples that may keep a hidden bot IN THE REPO because the public
    build's privacy pass (tools/site_privacy.scrub) takes it out of the published copy: the list the owner-approved guard
    tests/test_no_blitz_public.py keeps (PUBLISH_SCRUBBED + *fixture.json, fix-blitzpublic 2026-12-03). If that list can't be
    read, nothing is owned: every file is then cleaned in the repo too (stricter, never looser)."""
    try:
        if ROOT not in sys.path:
            sys.path.insert(0, ROOT)
        from tests import test_no_blitz_public as NB
        names = frozenset(NB.PUBLISH_SCRUBBED)
    except Exception:  # noqa: BLE001
        names = frozenset()
    return lambda rel: rel in names or bool(FIXTURE_RX.search(rel))


def _privacy_mods():
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from engine import hidden_bots as HB
    from tools import hide_public as HP
    from tools import site_privacy as SP
    return HB, HP, SP


def privacy_check(site, hide=None, owned=None):
    """The hidden-bot gate, judged on the HIDDEN form (what the public site gets). Uses hide_public / site_privacy unchanged.
    -> (fix, unsafe). unsafe: data files whose published copy (site_privacy.hide_bots_doc, the public build's pass) would still
    name a hidden bot: never shipped. fix: files outside the builder-owned archives / page examples that name one in the repo
    (hide_public.clean_file takes it out, as the old `hide_public --check` step did)."""
    HB, HP, SP = _privacy_mods()
    hide = HB.hidden() if hide is None else tuple(hide)
    owned = owned or _owned()
    fix, unsafe = [], []
    for rel in HP.leaks(site, hide):
        try:
            with open(os.path.join(site, *rel.split("/")), encoding="utf-8") as fh:
                doc = json.load(fh)
        except (OSError, ValueError):
            unsafe.append(rel)
            continue
        if HP._names(SP.hide_bots_doc(rel, doc, hide), hide):
            unsafe.append(rel)
        elif not owned(rel):
            fix.append(rel)
    return fix, unsafe


def _public_doc(path, rel, hide):
    _, _, SP = _privacy_mods()
    with open(path, encoding="utf-8") as fh:
        return SP.hide_bots_doc(rel, json.load(fh), hide)


def _fresh_in_public_form(root, tool, out, hide) -> bool:
    """the builder's own --check is red: is the committed file still what the public site would get from a rebuild? (a file
    that hide_public cleaned differs from its raw rebuild only by the hidden bot: fresh). The committed bytes are put back."""
    p = os.path.join(root, *out.split("/"))
    rel = out[len(SITE_REL) + 1:]
    try:
        with open(p, "rb") as fh:
            old = fh.read()
    except OSError:
        return False
    try:
        before = _public_doc(p, rel, hide)
        if subprocess.run([sys.executable, tool], cwd=root, capture_output=True, text=True).returncode != 0:
            return False
        return _public_doc(p, rel, hide) == before
    except (OSError, ValueError):
        return False
    finally:
        with open(p, "wb") as fh:
            fh.write(old)


def site_data_sync(root=ROOT, builders=BUILDERS, hide=None, owned=None) -> list:
    """night-shipfix 2026-12-10: REBUILD -> HIDE -> CHECK ONCE. The old order (each builder's --check, then `hide_public --check`
    on all of tools/web_public) deadlocked: the builders write BLITZ into their archives (scrubbed at publish since 2026-12-03),
    hide_public stripped it, the builder's --check then called the stripped file stale, and so on: nothing shipped since 12-03.
      1 REBUILD every stale builder output (its own --check), in order.
      2 HIDE: no published copy may name a hidden bot (else STOP, nothing pushed); data files outside the builder-owned
        archives / page examples lose it in the repo too (hide_public.clean_file), exactly as before.
      3 commit what 1-2 changed (one commit, like vault_sync), then CHECK ONCE, in the hidden form: a builder output is fresh
        when the public site would get the same file from a rebuild. Never rebuilds in a loop.
    -> the repo paths committed ([] = all fresh)."""
    HB, HP, _ = _privacy_mods()
    hide = HB.hidden() if hide is None else tuple(hide)
    owned = owned or _owned()
    site = os.path.join(root, *SITE_REL.split("/"))

    def git(*a):
        r = subprocess.run(["git", *a], cwd=root, capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit(f"[STOP] git {' '.join(a[:3])}: {(r.stdout + r.stderr).strip()[-300:]}")
        return r.stdout

    for tool, _out in builders:                                                    # 1 rebuild
        if subprocess.run([sys.executable, tool, "--check"], cwd=root, capture_output=True, text=True).returncode != 0:
            b = subprocess.run([sys.executable, tool], cwd=root, capture_output=True, text=True)
            if b.returncode != 0:
                raise SystemExit(f"[STOP] {tool} failed to rebuild: {(b.stdout + b.stderr).strip()[-300:]}. Nothing pushed")
            print(f"  [..] {tool} was stale: rebuilt")
    fix, unsafe = privacy_check(site, hide, owned)                                 # 2 hide
    if unsafe:
        raise SystemExit("[STOP] the public build would still show a hidden bot (BLITZ) in: " + ", ".join(unsafe[:8])
                         + ". Nothing pushed (fix the builder or tools/site_privacy with the owner's OK)")
    for rel in fix:
        HP.clean_file(os.path.join(site, *rel.split("/")), rel, hide)
        print(f"  [..] hidden bot taken out of {rel}")
    paths = ([out for _t, out in builders] + [x for t, _o in builders for x in BUILDER_EXTRAS.get(t, ())
                                               if os.path.exists(os.path.join(root, *x.split("/")))]
             + [f"{SITE_REL}/{rel}" for rel in fix])
    done = []
    if git("status", "--porcelain", "--", *paths).strip():                        # 3 commit, then check once
        git("add", "--", *paths)
        done = [ln for ln in git("diff", "--cached", "--name-only").splitlines() if ln.strip()]
        if done:
            git("commit", "-q", "-m", "site data: rebuilt for this ship, hidden bots out of the public copies (tools/ship.py)")
            print(f"  [OK] site data rebuilt / hidden and committed: {', '.join(done)}")
    stale = [tool for tool, out in builders
             if subprocess.run([sys.executable, tool, "--check"], cwd=root, capture_output=True, text=True).returncode != 0
             and not _fresh_in_public_form(root, tool, out, hide)]
    fix, unsafe = privacy_check(site, hide, owned)
    if stale or fix or unsafe:
        raise SystemExit(f"[STOP] site data still not right after one rebuild: stale {stale}, repo {fix}, public {unsafe}. Nothing pushed")
    return done


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip")
    ap.add_argument("--no-tests", action="store_true")
    ap.add_argument("--no-push", action="store_true", help="every check and the data commit, no push (a cloud job then pushes its own branch)")
    a = ap.parse_args(argv)
    dirty = [ln for ln in sh("git", "status", "--porcelain").splitlines() if not ln.startswith("??")]
    if dirty:
        raise SystemExit("[STOP] uncommitted changes: commit first\n  " + "\n  ".join(dirty[:10]))
    try:                                       # day-hygiene: a test-written result file (battery_results / blitz_rehearsal) never ships by accident
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import results_guard
        rp = results_guard.problem("origin/pc")
    except Exception:  # noqa: BLE001
        rp = None
    if rp:
        raise SystemExit(rp)
    sh(sys.executable, "tools/model_versions.py", "--check")
    vault_sync()
    if subprocess.run([sys.executable, "tools/win_paths.py"], cwd=ROOT).returncode != 0:   # even with --no-tests: a bad name
        raise SystemExit("[STOP] a file name Windows refuses: the PC update would roll back. Nothing pushed")  # blocks every PC update
    site_data_sync()   # rebuild -> hide the hidden bots -> check once in the hidden form (night-shipfix 2026-12-10: no more loop)
    if not a.no_tests and subprocess.run([sys.executable, "tests/smoke.py"], cwd=ROOT).returncode != 0:
        raise SystemExit("[STOP] smoke check red: nothing pushed")
    if a.no_push:
        print(f"[OK] all ship checks green at {sh('git', 'rev-parse', '--short', 'HEAD')}: not pushed (--no-push)")
        return 0
    rem = home_remote()
    if rem is None:
        raise SystemExit(f"[STOP] no git remote points at {HOME_REPO}: git remote add olympus https://github.com/dcondax1-wq/Olympus")
    ok = push(rem, f"refs/heads/{BRANCH}")
    print(f"[{'OK' if ok else 'FIX'}] Olympus pc ({rem})   at {sh('git', 'rev-parse', '--short', 'HEAD')}   (old repo: not pushed)")
    if a.zip:
        print(f"[OK] zip {build_zip(a.zip)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
