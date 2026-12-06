"""OF GIT PUSH (wave-ofgit 2026-12-02): the PC's order-flow summary year reaches the cloud by GIT, a second road next to ntfy.

Why: the ntfy LAST CALL (engine/ofbackfill) sent 0 pages on the night of 12-01: what ntfy leaves over before its reset is not
known in advance and is often nothing. Git has no daily message budget. So, once switched on, the PC itself commits its packed
order-flow summary days (engine/ofpack OFP2, the same day files engine/ofbackfill pages carry) to branch `of-store` of the Olympus
repo, in the SAME layout the cloud store already uses (tools/of_backfill.py: <YYYY-MM>.ofp, one file a month, + index.json), so
`python tools/of_backfill.py --restore-only` picks them up in any cloud session with no change on the cloud's side.

  When   the 5-minute ops hook (engine/datapipe.maybe_run) starts ONE detached low-priority child a night: from 17:02 ET to
         01:30 ET (never in the weekday session 01:50-16:00), only when EVERY account is flat (engine/autoupdate.files_flat_reason,
         fails closed; checked again right before the push), at most MAX_STARTS a night RETRY_GAP_S apart, one good push a night.
  What   the months on the branch are read first (a shallow fetch into a PRIVATE scratch git dir, the project's .git is never
         touched); only days the branch does not hold are added (a month file is merged: its days on the branch are kept as they
         are, the PC's missing days are added), newest month first, at most NIGHT_DAYS days / NIGHT_BYTES a night: RESUMABLE from
         the branch's own truth (a cut night loses nothing, the next night starts where the branch stops).
  Proof  every file inside a month carries its own sha256 (engine/ofpack); each month the PC writes gets a "pcsig" line in
         index.json = the PC's status_sign signature (tools/status_sign, the key that signs its ntfy posts) over {month, sha256,
         bytes, days}. The cloud's restore checks it against the pinned key (verify_month): a month whose signature or hash does
         not match is NOT used. A month the cloud itself rewrote has no pcsig (its index entry is replaced): checked as before.
  Never  trades, arms, routes, changes a setting; never forces a push; never deletes a file on the branch; never pushes pc/main.

OFF until switched on (the backup repo is PUBLIC and the first GitHub account was suspended for automated pushes from the PC;
order-flow summaries are public-kind market data only, no account, balance or trade row):
    python -X utf8 -m engine.ofgitpush --signin   # owner, once: the GitHub sign-in window (dcondax1-wq), first batch, switch ON
    python -X utf8 -m engine.ofgitpush --on | --off
    python -X utf8 -m engine.ofgitpush status     # days on the PC / on the branch, nights left, last run, last error
    python -X utf8 -m engine.ofgitpush run [--dry-run]
LE_OF_GITPUSH=0 forces it off, =1 forces it on (tests / a non-Windows box). Tests: python -X utf8 -m tests.test_of_gitpush.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "logs", "ofgitpush")                  # gitignored: state, child log, lock
SWITCH = os.path.join(ROOT, "data", "of_gitpush.json")          # gitignored: {"on": true}
SCRATCH_REL = os.path.join("data", "ofgitpush_pub.git")         # gitignored private bare repo (the push plumbing)
BRANCH = "of-store"
TIP_REF = "refs/ofgp/tip"
NIGHT_DAYS = 160               # days added a night at most (~0.045 MB a day packed: ~7 MB a push); the ~315-day year = 2 nights
NIGHT_BYTES = 12_000_000       # month files written a night at most (whole months only; the first month always goes)
WIN_START = 17 * 60 + 2        # 17:02 ET (after the daily close / the auto-update's own pause)
WIN_END = 90                   # ... to 01:30 ET (20 min before the session)
MAX_STARTS = 3                 # child starts a night at most (a failed push retries)
RETRY_GAP_S = 1800
STALE_LOCK_S = 3600
RUN_S = 2400                   # the child gives up building summaries / pushing after this
BUILD_S = 900                  # missing summaries built first at most (engine/tickrec.build_summaries)
SIG_KIND = "le-ofstore"
_MONTH = re.compile(r"^(\d{4}-\d{2})\.ofp$")
_AUTH = ("authentication failed", "could not read username", "terminal prompts disabled", "permission to", "403",
         "invalid username or password", "denied", "credential")
_MOVED = ("non-fast-forward", "fetch first", "rejected", "stale info")


def _read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, sort_keys=True, default=str)
    try:
        from . import fsutil
    except ImportError:
        import fsutil  # run from inside engine/ (no package)
    fsutil.replace(tmp, path)


def log(text: str, work: str | None = None) -> None:
    try:
        w = work or WORK
        os.makedirs(w, exist_ok=True)
        with open(os.path.join(w, "log.txt"), "a", encoding="utf-8") as fh:
            fh.write(time.strftime("%Y-%m-%d %H:%M:%S ") + str(text)[:400] + "\n")
    except OSError:
        pass


# ------------------------------------------------------------------------------------------------ switch + schedule
def enabled(env=None, switch: str | None = None) -> bool:
    e = os.environ if env is None else env
    sw = str(e.get("LE_OF_GITPUSH", "")).strip()
    if sw in ("0", "1"):
        return sw == "1"
    return bool((_read_json(switch or SWITCH, {}) or {}).get("on"))


def set_switch(on: bool, how: str, switch: str | None = None) -> None:
    _write_json(switch or SWITCH, {"on": bool(on), "t": int(time.time()), "how": how})


def _et(t):
    from zoneinfo import ZoneInfo
    return dt.datetime.fromtimestamp(int(t), ZoneInfo("America/New_York"))


def night_key(now) -> str:
    """The night a moment belongs to (flips at 09:00 ET, like engine/datafeed.of_night): 17:05 Tue .. 01:30 Wed = Tuesday."""
    return (_et(int(now)) - dt.timedelta(hours=9)).date().isoformat()


def in_window(now) -> bool:
    from . import datafeed as DF
    if DF.in_session(now):
        return False
    e = _et(now)
    m = e.hour * 60 + e.minute
    return m >= WIN_START or m < WIN_END


def flat_reason(root: str | None = None) -> str | None:
    from . import ofbackfill as BF
    return BF.flat_reason(root)


def due(st: dict, now, flat_fn=None) -> tuple:
    """(due, why) for the hook. Cheap checks first; the flat check (files) last."""
    now = int(now)
    if not in_window(now):
        return False, "not the 17:02-01:30 ET window"
    if st.get("needs_signin"):
        return False, "GitHub refused the push: needs the owner's one-time sign-in (--signin)"
    k = night_key(now)
    nt = (st.get("nights") or {}).get(k) or {}
    if nt.get("ok"):
        return False, "tonight's batch is pushed"
    if int(nt.get("starts") or 0) >= MAX_STARTS:
        return False, f"{MAX_STARTS} tries tonight"
    if now - int(nt.get("last_t") or 0) < RETRY_GAP_S:
        return False, "tried a few minutes ago"
    why = (flat_fn or flat_reason)()
    if why:
        return False, f"not flat: {str(why)[:60]}"
    return True, "ok"


def _pid_alive(pid) -> bool:
    try:
        from .datafeed import _pid_alive as a
        return a(pid)
    except Exception:  # noqa: BLE001
        return False


def spawn(work: str | None = None) -> int | None:
    """One detached, low-priority child with no window, never a sign-in prompt."""
    try:
        import subprocess
        w = work or WORK
        os.makedirs(w, exist_ok=True)
        lg = open(os.path.join(w, "child.log"), "a", encoding="utf-8")
        cmd = [sys.executable, "-X", "utf8", "-m", "engine.ofgitpush", "run", "--from-hook"]
        env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "PYTHONIOENCODING": "utf-8",
               "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}
        kw = {"cwd": ROOT, "stdout": lg, "stderr": lg, "stdin": subprocess.DEVNULL, "env": env}
        if os.name == "nt":
            base = 0x00004000 | 0x08000000 | 0x00000200          # BELOW_NORMAL | CREATE_NO_WINDOW | NEW_PROCESS_GROUP
            try:
                return subprocess.Popen(cmd, creationflags=base | 0x01000000, **kw).pid
            except OSError:
                return subprocess.Popen(cmd, creationflags=base, **kw).pid
        kw["start_new_session"] = True
        kw["preexec_fn"] = lambda: os.nice(10)
        return subprocess.Popen(cmd, **kw).pid
    except Exception:  # noqa: BLE001
        return None


def maybe_run(now=None, env=None, say=print, work: str | None = None, spawn_fn=None, flat_fn=None, switch: str | None = None):
    """The 5-minute hook (engine/datapipe.maybe_run). Starts the child once a night when due. Never raises. -> pid or None."""
    try:
        e = os.environ if env is None else env
        if not enabled(e, switch):
            return None
        if os.name != "nt" and str(e.get("LE_OF_GITPUSH", "")).strip() != "1":
            return None
        now = int(now if now is not None else time.time())
        w = work or WORK
        st = _read_json(os.path.join(w, "state.json"), {}) or {}
        ok, why = due(st, now, flat_fn)
        if not ok:
            return None
        lk = _read_json(os.path.join(w, "running.json"), None)
        if isinstance(lk, dict) and now - int(lk.get("t") or 0) < STALE_LOCK_S and _pid_alive(lk.get("pid")):
            return None
        pid = (spawn_fn or spawn)(w)
        k = night_key(now)
        nights = {kk: v for kk, v in (st.get("nights") or {}).items() if kk >= (dt.date.fromisoformat(k) - dt.timedelta(days=14)).isoformat()}
        nt = nights.get(k) or {}
        nt.update(starts=int(nt.get("starts") or 0) + 1, last_t=now)
        nights[k] = nt
        st["nights"] = nights
        _write_json(os.path.join(w, "state.json"), st)
        if pid:
            _write_json(os.path.join(w, "running.json"), {"pid": pid, "t": now})
            log(f"night {k}: child started (pid {pid})", w)
            say(f"  [OK]  order-flow year -> git branch {BRANCH}: tonight's batch started (pid {pid})")
        return pid
    except Exception as ex:  # noqa: BLE001
        try:
            say(f"  [..] order-flow git push skipped: {ex.__class__.__name__}: {str(ex)[:120]}")
        except Exception:  # noqa: BLE001
            pass
        return None


# ------------------------------------------------------------------------------------------------ months: plan, merge, sign
def month_sig(files: dict) -> str:
    """The same content signature tools/of_backfill.save() keeps per month (so the cloud does not rewrite a month it got)."""
    return hashlib.sha256(json.dumps({p: hashlib.sha256(b).hexdigest() for p, b in files.items() if not p.endswith("manifest.json")},
                                     sort_keys=True).encode()).hexdigest()


def days_of(files: dict) -> set:
    return {p.split("/")[1] for p in files if p.startswith("days/") and p.count("/") >= 3}


def plan(pc_days, branch_days: dict, night_days: int = NIGHT_DAYS) -> list:
    """[(month, [missing days])] newest month first, whole months, until night_days new days (the first month always)."""
    want = {}
    for d in pc_days:
        if d not in branch_days.get(d[:7], set()):
            want.setdefault(d[:7], []).append(d)
    out, n = [], 0
    for mo in sorted(want, reverse=True):
        if out and n + len(want[mo]) > night_days:
            break
        out.append((mo, sorted(want[mo])))
        n += len(want[mo])
    return out


def missing_total(pc_days, branch_days: dict) -> int:
    return sum(1 for d in pc_days if d not in branch_days.get(d[:7], set()))


def nights_left(missing: int, night_days: int = NIGHT_DAYS) -> int:
    return -(-int(missing) // max(1, int(night_days))) if missing > 0 else 0


def sign_entry(mo: str, blob: bytes, ndays: int, now: int, key=None) -> str | None:
    """The PC's signature over this month file (tools/status_sign). None without a key / cryptography."""
    try:
        from tools import status_sign as SS
        k = key if key is not None else SS.load_key()
        if not k:
            return None
        return SS.sign_text({"kind": SIG_KIND, "v": 1, "mo": mo, "sha256": hashlib.sha256(blob).hexdigest(), "bytes": len(blob),
                             "days": int(ndays), "t": int(now)}, k)
    except Exception:  # noqa: BLE001
        return None


def verify_month(name: str, blob: bytes, entry, vk) -> tuple:
    """The cloud's check of one month file of the branch. -> (ok, why). An entry with a "pcsig" must carry a valid signature
    by vk (the pinned PC key; vk None = not pinned: the hash is still checked) naming this month and this file's sha256."""
    if not isinstance(entry, dict) or not entry.get("pcsig"):
        return True, "no PC signature (a cloud-written month: the per-file sha256 inside still decides)"
    m = _MONTH.match(name)
    try:
        from tools import status_sign as SS
        sp = SS.split(entry["pcsig"])
        body = json.loads(sp[0]) if sp else {}
    except Exception:  # noqa: BLE001
        return False, "the PC signature is not readable"
    if body.get("kind") != SIG_KIND or not m or body.get("mo") != m.group(1):
        return False, "the PC signature names another month"
    if body.get("sha256") != hashlib.sha256(blob).hexdigest() or int(body.get("bytes") or -1) != len(blob):
        return False, "the file is not the one the PC signed (sha256 / size)"
    if vk:
        from tools import status_sign as SS
        if not SS.verify_text(entry["pcsig"], vk):
            return False, "the PC signature does not verify against the pinned key"
    return True, "signed by the PC"


# ------------------------------------------------------------------------------------------------ git (private scratch dir)
def _git_mod():
    from . import datapipe as DP
    return DP


def backup_url(root: str = ROOT) -> str | None:
    """The Olympus repo by URL (update_source.json via engine/datapipe.backup_url), never a remote name."""
    try:
        return _git_mod().backup_url(root)
    except Exception:  # noqa: BLE001
        return None


def read_branch(g, url: str, interactive: bool = False) -> dict:
    """{"tip", "months": {mo: {"files", "blob"}}, "index"} of branch of-store, or {"error"}."""
    DP = _git_mod()
    from . import ofpack
    tip, err = DP.remote_tip(g, url, BRANCH, interactive)
    if tip is None:
        return {"error": f"repo not reachable: {err}"}
    if not tip:
        return {"tip": "", "months": {}, "index": {}}
    c, _o, e = g.run([*DP._net(interactive), "fetch", "-q", "--depth", "1", "--no-tags", url, f"+refs/heads/{BRANCH}:{TIP_REF}"],
                     env=DP._git_env(interactive), timeout=DP.PUSH_TIMEOUT_S)
    if c:
        return {"error": DP._redact(e) or "fetch failed"}
    tree = DP.tree_of(g, tip)
    months = {}
    for name in tree:
        m = _MONTH.match(name)
        if not m:
            continue
        b = DP.show(g, tip, name)
        try:
            months[m.group(1)] = {"files": ofpack.unpack(b or b""), "blob": b}
        except ValueError as ex:
            months[m.group(1)] = {"files": {}, "blob": b, "bad": str(ex)[:120]}
    try:
        idx = json.loads((DP.show(g, tip, "index.json") or b"{}").decode("utf-8"))
    except ValueError:
        idx = {}
    return {"tip": tip, "months": months, "index": idx if isinstance(idx, dict) else {}, "tree": tree}


def commit_push(g, url: str, tip: str, blobs: dict, interactive: bool = False, message: str = "of-store") -> dict:
    """{name: bytes} on top of tip (its other files kept), commit, plain push (never forced). -> {"ok", "commit" | "error"}."""
    DP = _git_mod()
    idx = os.path.join(g.git_dir, "ofgp_index")
    ienv = DP._git_env(False, {"GIT_INDEX_FILE": idx})
    try:
        os.remove(idx)
    except OSError:
        pass
    c, _o, e = g.run(["read-tree", tip] if tip else ["read-tree", "--empty"], env=ienv)
    if c:
        return {"ok": False, "error": "read-tree failed: " + DP._redact(e)}
    for name, data in sorted(blobs.items()):
        c, blob, e = g.run(["hash-object", "-w", "--stdin"], inp=bytes(data))
        if c or len(blob) < 40:
            return {"ok": False, "error": "hash-object failed: " + DP._redact(e)}
        c, _o, e = g.run(["update-index", "--add", "--cacheinfo", f"100644,{blob},{name}"], env=ienv)
        if c:
            return {"ok": False, "error": "update-index failed: " + DP._redact(e)}
    c, tree, e = g.run(["write-tree"], env=ienv)
    if c or not tree:
        return {"ok": False, "error": "write-tree failed: " + DP._redact(e)}
    if tip:
        c, ttree, _e = g.run(["rev-parse", f"{tip}^{{tree}}"])
        if c == 0 and ttree == tree:
            return {"ok": True, "unchanged": True, "commit": tip[:10]}
    c, commit, e = g.run(["-c", "commit.gpgsign=false", "commit-tree", tree, *(["-p", tip] if tip else []), "-m", message],
                         env=DP._git_env(False, DP._COMMIT_ENV))
    if c or not commit:
        return {"ok": False, "error": "commit-tree failed: " + DP._redact(e)}
    c, _o, e = g.run([*DP._net(interactive), "push", "-q", url, f"{commit}:refs/heads/{BRANCH}"], env=DP._git_env(interactive),
                     timeout=900 if interactive else DP.PUSH_TIMEOUT_S)
    if c == 0:
        return {"ok": True, "commit": commit[:10]}
    return {"ok": False, "error": DP._redact(e) or "push failed", "moved": any(m in (e or "") for m in _MOVED)}


def is_auth_error(why: str) -> bool:
    w = str(why or "").lower()
    return any(a in w for a in _AUTH)


# ------------------------------------------------------------------------------------------------ the nightly run (child)
def run(now=None, work: str | None = None, dp_work: str | None = None, url: str | None = None, g=None, interactive: bool = False,
        build=None, sign_key=None, flat_fn=None, night_days: int = NIGHT_DAYS, night_bytes: int = NIGHT_BYTES, dry: bool = False,
        may_push=None, say=print, still_ok=None) -> dict:
    """Read the branch, add the PC's missing summary days (newest months first, capped), sign, push. Never raises.
    still_ok() (the hook's child: still the 17:02-01:30 ET window and inside RUN_S) is asked again right before the push."""
    DP = _git_mod()
    now = int(now if now is not None else time.time())
    w = work or WORK
    st = _read_json(os.path.join(w, "state.json"), {}) or {}
    k = night_key(now)
    res = {"t": now, "night": k, "ok": False, "added": 0, "months": []}
    try:
        from . import ofbackfill as BF, ofpack
        if build is None:
            try:
                from . import tickrec as T
                build = lambda: T.build_summaries(BUILD_S)                   # noqa: E731
            except Exception:  # noqa: BLE001
                build = None
        if build:
            try:
                build()
            except Exception:  # noqa: BLE001
                pass
        pc_days = sorted(BF.candidates(dp_work, "0000-00-00", set(), set()))
        res["pc_days"] = len(pc_days)
        url = url or backup_url()
        if not url:
            raise RuntimeError("no backup repo (update_source.json)")
        g = g or DP.Git(os.path.join(ROOT, SCRATCH_REL))
        err = DP.ensure_scratch(g)
        if err:
            raise RuntimeError(err)
        for attempt in (1, 2):
            br = read_branch(g, url, interactive)
            if br.get("error"):
                raise RuntimeError(br["error"])
            bdays = {mo: days_of(x["files"]) for mo, x in br["months"].items()}
            bad = sorted(mo for mo, x in br["months"].items() if x.get("bad"))
            if bad:                                     # wave-ofgit-rt: a month this PC cannot read is never rewritten (its days kept)
                res["skipped_bad"] = bad
            todo = plan([d for d in pc_days if d[:7] not in bad], bdays, night_days)
            res["missing_before"] = missing_total(pc_days, bdays)
            idx = dict(br["index"])
            blobs, n_new, nbytes = {}, 0, 0
            for mo, add in todo:
                files = dict(br["months"].get(mo, {}).get("files") or {})          # the branch's days stay as they are
                for d in add:
                    files.update(BF.day_files(dp_work, d, now))
                blob = ofpack.pack(files)
                rt = ofpack.unpack(blob)                                            # sha256 per file, round trip
                if blobs and nbytes + len(blob) > night_bytes:
                    break
                ds = sorted(days_of(files))
                ent = {"sig": month_sig(rt), "days": len(ds), "first": ds[0], "last": ds[-1], "bytes": len(blob), "by": "pc",
                       "t": now}
                sg = sign_entry(mo, blob, len(ds), now, sign_key)
                if sg:
                    ent["pcsig"] = sg
                idx[mo] = ent
                blobs[f"{mo}.ofp"] = blob
                nbytes += len(blob)
                n_new += len(add)
                res["months"].append(mo)
            months_after = {**bdays, **{n[:7]: days_of(ofpack.unpack(b)) for n, b in blobs.items()}}
            idx["_total"] = {"days": sum(len(v) for v in months_after.values()), "t": now, "by": "pc"}
            res.update(added=n_new, bytes=nbytes, branch_days=idx["_total"]["days"], missing=missing_total(pc_days, months_after))
            if not blobs:
                res.update(ok=True, why="the branch already holds every summary day of this PC")
                break
            fr = (flat_fn or flat_reason)() if flat_fn is not False else None
            if fr:
                raise RuntimeError(f"not flat any more: {str(fr)[:60]}")
            if still_ok is not None and not still_ok():
                raise RuntimeError("out of the 17:02-01:30 ET window / time limit before the push: next night")
            if dry or (may_push is not None and not may_push()):
                res.update(ok=False, dry=True, why="dry run: nothing pushed")
                break
            blobs["index.json"] = json.dumps(idx, indent=1, sort_keys=True).encode("utf-8")
            msg = (f"of-store: +{n_new} order-flow summary days from the PC ({', '.join(res['months'])}); "
                   f"{res['branch_days']} on the branch (engine/ofgitpush)")
            cp = commit_push(g, url, br["tip"], blobs, interactive, msg)
            if cp.get("ok"):
                res.update(ok=True, commit=cp.get("commit"), why="pushed")
                break
            res["why"] = cp.get("error")
            if not cp.get("moved") or attempt == 2:
                raise RuntimeError(cp.get("error"))
    except Exception as ex:  # noqa: BLE001
        res["ok"] = False
        res["why"] = f"{ex}"[:300]
    # state (wave-ofgit-rt: read again now, so the hook's start count / retry time written after this child began are kept)
    st = _read_json(os.path.join(w, "state.json"), {}) or {}
    nights = st.get("nights") or {}
    nt = nights.get(k) or {}
    nt.update({kk: res.get(kk) for kk in ("ok", "added", "months", "commit", "why", "missing", "branch_days", "pc_days") if kk in res})
    nt["run_t"] = now
    nights[k] = nt
    st["nights"] = nights
    st["last"] = {kk: res.get(kk) for kk in ("t", "ok", "added", "months", "commit", "why", "missing", "branch_days", "pc_days", "dry")}
    if res.get("ok") and not res.get("dry"):
        st["needs_signin"] = False
        st["fails"] = 0
        if res.get("missing") == 0:
            st["complete_t"] = now
    elif not res.get("dry"):
        st["fails"] = int(st.get("fails") or 0) + 1
        if is_auth_error(res.get("why")) and not interactive:
            st["needs_signin"] = True
    _write_json(os.path.join(w, "state.json"), st)
    log(f"night {k}: {'OK' if res.get('ok') else 'NOT pushed'} +{res.get('added')} days {res.get('months')} "
        f"(branch {res.get('branch_days')}, missing {res.get('missing')}): {res.get('why')}", w)
    try:
        lk = os.path.join(w, "running.json")
        if os.path.exists(lk):
            os.remove(lk)
    except OSError:
        pass
    return res


def status(work: str | None = None) -> dict:
    w = work or WORK
    st = _read_json(os.path.join(w, "state.json"), {}) or {}
    last = st.get("last") or {}
    miss = last.get("missing")
    return {"on": enabled(), "needs_signin": bool(st.get("needs_signin")), "last": last, "fails": st.get("fails", 0),
            "nights_left": nights_left(miss) if isinstance(miss, int) else None,
            "line": status_line(st)}


def status_line(st: dict) -> str:
    """One plain line for the board / phone."""
    last = st.get("last") or {}
    if st.get("needs_signin"):
        return "Order-flow year to the cloud by git: GitHub refused the PC's push. Owner, once: python -X utf8 -m engine.ofgitpush --signin"
    if not last:
        return "Order-flow year to the cloud by git: not run yet"
    if last.get("ok") and last.get("missing") == 0:
        return f"Order-flow year to the cloud by git: all {last.get('branch_days')} days are in the cloud"
    if last.get("ok"):
        return (f"Order-flow year to the cloud by git: +{last.get('added')} days last night, {last.get('branch_days')} in the cloud, "
                f"{last.get('missing')} to go (~{nights_left(last.get('missing') or 0)} more night(s))")
    return f"Order-flow year to the cloud by git: last try not pushed ({str(last.get('why'))[:100]})"


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python -m engine.ofgitpush", description="PC order-flow summaries -> git branch of-store")
    ap.add_argument("cmd", choices=("run", "status"), nargs="?", default="status")
    ap.add_argument("--signin", action="store_true", help="owner, once: allow the GitHub sign-in window, push, switch on")
    ap.add_argument("--on", action="store_true")
    ap.add_argument("--off", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--from-hook", action="store_true")
    a = ap.parse_args(argv)
    if a.on or a.off:
        set_switch(a.on and not a.off, "owner --on" if a.on else "owner --off")
        print(f"  order-flow git push is {'ON' if a.on and not a.off else 'OFF'} ({SWITCH})")
        return 0
    if a.cmd == "status" and not a.signin:
        print(json.dumps(status(), indent=1, default=str))
        return 0
    try:
        from .learn_loop import lower_priority
        lower_priority()
    except Exception:  # noqa: BLE001
        pass

    def may_push():
        from . import pc_identity
        return pc_identity.may_post("order-flow git push", env=None)

    t0 = time.time()
    still_ok = (lambda: in_window(time.time()) and time.time() - t0 < RUN_S) if a.from_hook else None
    r = run(interactive=a.signin, dry=a.dry_run, may_push=may_push, flat_fn=None, still_ok=still_ok)
    if a.signin and r.get("ok") and not r.get("dry"):
        set_switch(True, "owner --signin")
        st = _read_json(os.path.join(WORK, "state.json"), {}) or {}
        st["needs_signin"] = False
        _write_json(os.path.join(WORK, "state.json"), st)
    print(f"  {'[OK]' if r.get('ok') else '[..]'} +{r.get('added')} days {r.get('months')} -> branch {BRANCH} "
          f"({r.get('branch_days')} there, {r.get('missing')} to go, ~{nights_left(r.get('missing') or 0)} night(s)); {r.get('why')} "
          f"[{int(time.time() - t0)} s]")
    if a.signin:
        print("  order-flow git push is " + ("ON: one batch a night after 17:02 ET when flat" if r.get("ok") and not r.get("dry")
                                             else "still OFF (the push did not go through; nothing changed)"))
    return 0 if r.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
