"""MAKE ROOM: free a LOT of disk on the bot's drive by moving big folders to the owner's other disk (day-makeroom 2026-12-02).

The owner's trading PC ran down to 1.5 GB free (Nov 30); he has another disk and wants "a ton of room". This file is the
logic of tools/bat/MAKE_ROOM.bat -> scripts/make_room.ps1 (the .ps1 is the window: tables + Y/N questions; this file decides
and does the moves, so the rules are tested on Linux in tests/test_make_room.py). Standard library only.

  python tools/make_room.py pick --drives drives.json [--bot ROOT]   the other disk (largest free fixed NTFS, not USB / network)
  python tools/make_room.py biggest --drive C:\\ [--top 15]           the biggest folders on a drive (capped walk, read only)
  python tools/make_room.py candidates [--bot ROOT] [--nt DIR]         the folders that may move, with their size
  python tools/make_room.py guard [--bot ROOT] [--kind bot|nt]         may a move run now? (clock, bot flat / stopped, NinjaTrader)
  python tools/make_room.py move --src DIR --dest-root D:\\LE_STORAGE [--dry-run]
        copy -> verify size + count -> rename the old folder -> junction at the old path -> check -> delete the old copy;
        any error before the junction works = everything back as it was (never half a move).

Rules (never relaxed by a flag):
  - only the folders in MOVABLE move, whole, and only when no never-file is inside (live_model*.json, NinjaTrader.sqlite ...);
    NinjaTrader's db\\NinjaTrader.sqlite, workspaces, templates, bin, the bot's .git, its data/*.json state files never move
  - bot-folder moves only with the bot STOPPED (it writes ticks / depth / logs every minute); a running bot also must be flat
    (engine/autoupdate.files_flat_reason, the same check the auto-update uses) for research / backups; NinjaTrader folders only
    with NinjaTrader closed; never on a weekday 01:50-16:05 ET
  - the target is another drive: fixed, NTFS, not the bot's drive, not USB, not network; never inside the folder being moved
  - a folder that already is a junction / link is "already moved" and skipped (no junction loops)
Docs: docs/PC_PERFORMANCE.md "Make LOTS of room".
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
GB = 1024 ** 3
MIN_MOVE = 200 * 1024 ** 2          # smaller folders are not worth a junction
MIN_FREE_GB = 20.0                  # the other disk must have at least this much free
KEEP_FREE = 5 * GB                  # and keep this much free after the move
STORE = "LE_STORAGE"
OLD_SUFFIX = ".le_old"

# key -> (base "bot" | "nt", relative path (globs allowed), needs: "bot_stopped" | "bot_flat" | "nt_closed")
MOVABLE = (
    ("ticks", "bot", "data/ticks", "bot_stopped"),
    ("depth", "bot", "data/depth", "bot_stopped"),
    ("of", "bot", "data/of*", "bot_stopped"),
    # research/runs itself NEVER: git tracks ~2,300 files there (a junction would break the auto-update); only its ignored _cache
    ("runs_cache", "bot", "research/runs/_cache", "bot_flat"),
    ("logs", "bot", "logs", "bot_stopped"),
    ("logs_old", "bot", "logs/*", "bot_flat"),       # a logs sub-folder untouched 7+ days, not this month's (logs whole: bot stopped)
    ("backups", "bot", "backups", "bot_flat"),
    ("nt_tick", "nt", "db/tick", "nt_closed"),
    ("nt_minute", "nt", "db/minute", "nt_closed"),
    ("nt_backup", "nt", "backup", "nt_closed"),
)
# file names that must never leave their place; a folder holding one never moves
NEVER_FILES = ("live_model*.json", "ninjatrader.sqlite*", ".env*", "live_state*.json", "ninjatrader_state*.json", "guards_state*",
               "accounts*.json", "*.kdbx", "id_rsa*", "id_ed25519*")
# folders that never move and never sit inside a moved folder (relative to their base)
NEVER_DIRS = {"bot": (".git", "data", "engine", "ninjatrader", "tools", "scripts", "research", ".venv", "venv", "logs/self_heal",
                     "logs/connect-*"),
              "nt": ("db", "workspaces", "templates", "bin", "settings", "outgoing", "incoming", "le_feed", "trace", "log")}


def say(s):
    print(s, flush=True)


# ------------------------------------------------------------------------------------------------ the clock and the guard
def _et_all(now: float) -> list:
    """The ET clock; without a tz database (a bare Windows Python) BOTH EST and EDT, so the guard is never an hour short."""
    try:
        from zoneinfo import ZoneInfo
        return [dt.datetime.fromtimestamp(float(now), ZoneInfo("America/New_York"))]
    except Exception:
        return [dt.datetime.fromtimestamp(float(now), dt.timezone(dt.timedelta(hours=h))) for h in (-5, -4)]


def in_session(now: float) -> bool:
    """Weekday 01:50-16:05 ET: the trading day (LIT trades 02:00-15:55, the auto-update blackout + 5 minutes)."""
    return any(e.weekday() < 5 and 110 <= e.hour * 60 + e.minute < 965 for e in _et_all(now))


def guard(needs: str, now: float, bot_running: bool, flat_why: str | None, nt_running: bool) -> str | None:
    """None = this kind of move may run now, else the plain reason it may not."""
    if in_session(now):
        return "it is the trading day (01:50-16:05 ET, Monday-Friday): run MAKE ROOM after 16:05 or at the weekend"
    if needs == "nt_closed":
        return "NinjaTrader is open: close NinjaTrader first (File > Exit), then run MAKE ROOM again" if nt_running else None
    if needs == "bot_stopped" and bot_running:
        return "the bot is running and writes here every minute: stop the bot first (TRADE HOME 6), then run MAKE ROOM again"
    if bot_running and flat_why:
        return f"the bot is not flat ({flat_why}): wait until it is flat"
    if needs not in ("bot_stopped", "bot_flat", "nt_closed"):
        return "unknown step"
    return None


def live_facts(bot: str, bot_running_hint: bool = False) -> dict:
    """What the guard reads on the PC: bot running (port answers / supervisor alive / the .ps1's own check), flat, NinjaTrader."""
    running = bool(bot_running_hint)
    try:
        from engine import self_heal as SH
        running = running or SH.ping_server(tries=1, timeout=3)
        names = [n for _p, n in SH.proc_names()]
    except Exception:
        names = []
    try:
        pf = os.path.join(bot, "logs", "supervisor.pid")
        if os.path.isfile(pf):
            pid = int(open(pf, encoding="utf-8").read().split()[0])
            running = running or any(p == pid for p, _n in _procs_safe())
    except Exception:
        pass
    try:
        from engine import autoupdate as AU
        flat = AU.files_flat_reason(bot)
    except Exception as e:                               # unreadable = NOT flat (fails closed)
        flat = f"the flat check could not run ({type(e).__name__})"
    nt = any(n.startswith("ninjatrader") for n in names)
    return {"bot_running": running, "flat_why": flat, "nt_running": nt}


def _procs_safe():
    try:
        from engine import self_heal as SH
        return SH.proc_names()
    except Exception:
        return []


# ------------------------------------------------------------------------------------------------ the other disk
def pick_drive(drives: list, bot_drive: str) -> dict | None:
    """drives: [{letter "D:", label, fs "NTFS", type 3 (fixed) | 2 (removable) | 4 (network), bus "SATA"/"NVMe"/"USB", size, free}].
    The fixed NTFS drive with the most free space that is not the bot's drive, not USB / removable / network, >= 20 GB free."""
    bd = (bot_drive or "")[:2].upper()
    best = None
    for d in drives or []:
        try:
            letter = str(d.get("letter") or "")[:2].upper()
            if len(letter) != 2 or letter[1] != ":" or letter == bd:
                continue
            if int(d.get("type") or 0) != 3 or str(d.get("fs") or "").upper() != "NTFS":
                continue
            if str(d.get("bus") or "").upper() in ("USB", "SD", "MMC", "1394", "ISCSI", "FILEBACKEDVIRTUAL", "VIRTUAL"):
                continue
            if float(d.get("free") or 0) < MIN_FREE_GB * GB:
                continue
            if best is None or float(d["free"]) > float(best["free"]):
                best = dict(d, letter=letter)
        except Exception:
            continue
    return best


# ------------------------------------------------------------------------------------------------ sizes
def is_link(p: str) -> bool:
    try:
        if os.path.islink(p):
            return True
        if hasattr(os.path, "isjunction") and os.path.isjunction(p):
            return True
        st = os.lstat(p)
        return bool(getattr(st, "st_file_attributes", 0) & 0x400)      # FILE_ATTRIBUTE_REPARSE_POINT
    except OSError:
        return False


def measure(path: str, budget_s: float = 0.0) -> dict:
    """{bytes, files, links, never, complete} of a tree, never following links / junctions."""
    out = {"bytes": 0, "files": 0, "links": 0, "never": [], "complete": True, "newest": 0.0}
    t0 = time.time()
    stack = [path]
    while stack:
        d = stack.pop()
        try:
            it = os.scandir(d)
        except OSError:
            out["complete"] = False
            continue
        with it:
            for e in it:
                try:
                    if is_link(e.path):
                        out["links"] += 1
                        continue
                    if e.is_dir(follow_symlinks=False):
                        stack.append(e.path)
                        continue
                    st = e.stat(follow_symlinks=False)
                    out["files"] += 1
                    out["bytes"] += st.st_size
                    out["newest"] = max(out["newest"], st.st_mtime)
                    if any(fnmatch.fnmatch(e.name.lower(), pat) for pat in NEVER_FILES):
                        out["never"].append(e.path)
                except OSError:
                    out["complete"] = False
        if budget_s and time.time() - t0 > budget_s:
            out["complete"] = False
            break
    return out


def biggest(drive: str, top: int = 15, budget_s: float = 60.0, depth: int = 2) -> list:
    """[(path, bytes, who)] of the biggest folders on a drive (depth 2, and depth 3 under Users\\<name>), read only.
    who = 'bot' (MAKE ROOM can move parts) / 'yours' (your files: you decide, never touched) / 'windows' (leave it)."""
    rows = []
    t0 = time.time()
    try:
        tops = [e.path for e in os.scandir(drive) if e.is_dir(follow_symlinks=False) and not is_link(e.path)]
    except OSError:
        return []
    level = []
    for t in tops:
        name = os.path.basename(t).lower()
        try:
            subs = [e.path for e in os.scandir(t) if e.is_dir(follow_symlinks=False) and not is_link(e.path)]
        except OSError:
            continue
        if name == "users":
            for u in subs:
                try:
                    level += [e.path for e in os.scandir(u) if e.is_dir(follow_symlinks=False) and not is_link(e.path)]
                except OSError:
                    continue
        else:
            level += subs
    for p in level:
        left = budget_s - (time.time() - t0)
        if left <= 0:
            break
        m = measure(p, budget_s=min(left, budget_s / 4))
        rows.append((p, m["bytes"], _who(p)))
    rows.sort(key=lambda r: -r[1])
    return rows[:top]


def _who(p: str) -> str:
    low = p.replace("/", "\\").lower()
    if "\\users\\" in low or low.startswith("users\\"):
        return "bot" if ("ninjatrader 8" in low or "olympus" in low or "liquidity" in low) else "yours"
    if "\\windows\\" in low or "\\program files" in low or "\\programdata\\" in low:
        return "windows"
    return "bot" if ("olympus" in low or "liquidity" in low) else "yours"


# ------------------------------------------------------------------------------------------------ what may move
def _norm(p: str) -> str:
    return os.path.normcase(os.path.abspath(p)).rstrip("\\/")


def _inside(child: str, parent: str) -> bool:
    c, p = _norm(child), _norm(parent)
    return c == p or c.startswith(p + os.sep)


RECENT_S = 7 * 24 * 3600          # red team 2026-12-02: a logs sub-folder moves only when untouched 7+ days AND not this month's


def this_month(name: str, newest: float) -> bool:
    """True when a logs sub-folder belongs to the current month (its newest file, or a YYYY-MM / YYYYMM / YYYY_MM in its name)."""
    t = time.localtime()
    ym = (t.tm_year, t.tm_mon)
    if newest and time.localtime(newest)[:2] == ym:
        return True
    tag = f"{ym[0]}{ym[1]:02d}"
    return tag in name.replace("-", "").replace("_", "")


def candidates(bot: str, nt: str | None, min_bytes: int = MIN_MOVE, keys=None, now=None) -> list:
    """[{key, base, src, dest_rel, needs, bytes, files, skip}] of the movable folders that exist. skip = why it will not move.
    keys: only these MOVABLE keys (the hands-free run: AUTO_KEYS)."""
    out = []
    seen = []
    now = time.time() if now is None else now
    for key, base, rel, needs in MOVABLE:
        if keys is not None and key not in keys:
            continue
        root = bot if base == "bot" else nt
        if not root or not os.path.isdir(root):
            continue
        for src in sorted(glob.glob(os.path.join(root, *rel.split("/")))):
            if not os.path.isdir(src) and not is_link(src):
                continue
            r = os.path.relpath(src, root).replace("\\", "/")
            item = {"key": key, "base": base, "src": src, "dest_rel": base + "/" + r, "needs": needs, "bytes": 0, "files": 0,
                    "skip": None}
            if is_link(src):
                item["skip"] = "already moved (a link to the other disk)"
            elif any(_inside(src, s) for s in seen):
                continue                                  # a sub-folder of a folder already listed: once
            else:
                m = measure(src)
                item["bytes"], item["files"] = m["bytes"], m["files"]
                why = check_src(src, base, root, m)
                if why:
                    item["skip"] = why
                elif m["bytes"] < min_bytes:
                    item["skip"] = "small (under 200 MB): not worth it"
                elif key == "logs_old" and (time.time() - m["newest"] < RECENT_S or this_month(os.path.basename(src), m["newest"])):
                    item["skip"] = "written in the last 7 days or this month (the bot may write there): stays"   # real clock
            out.append(item)
            if not item["skip"]:
                seen.append(src)
    return out


def git_tracked(root: str, rel: str):
    """True when git tracks a file under root/rel, False when none, None when it cannot tell (no git, an error)."""
    if not os.path.exists(os.path.join(root, ".git")):
        return False                                     # NinjaTrader's folder / a bot folder without git: nothing tracked
    try:
        r = subprocess.run(["git", "-C", root, "ls-files", "-z", "--", rel], capture_output=True, timeout=60,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception:
        return None
    if r.returncode != 0:
        return None
    return bool(r.stdout.strip(b"\0"))


GIT_TRACKED = git_tracked          # the tests swap it


def check_src(src: str, base: str, root: str, m: dict | None = None) -> str | None:
    """None = this folder may move (listed, real, no never-file, no link inside, nothing git tracks: the auto-update writes there)."""
    rel = os.path.relpath(src, root).replace("\\", "/")
    if rel.startswith("..") or os.path.isabs(rel):
        return "not inside the bot / NinjaTrader folder"
    if not any(b == base and fnmatch.fnmatch(rel.lower(), pat.lower()) for _k, b, pat, _n in MOVABLE):
        return "not on the movable list"
    if any(fnmatch.fnmatch(rel.lower(), pat) for pat in NEVER_DIRS.get(base, ())):
        return "never moves"
    if is_link(src):
        return "already moved (a link to the other disk)"
    m = m or measure(src)
    if m["never"]:
        return "holds a file that must stay (" + os.path.basename(m["never"][0]) + ")"
    if m["links"]:
        return "holds links / junctions inside: left alone"
    if not m["complete"]:
        return "some files could not be read: left alone"
    t = GIT_TRACKED(root, rel)
    if t is None:
        return "could not ask git whether it tracks files here: left alone"
    if t:
        return "git tracks files here (the auto-update needs them in place): never moves"
    return None


def dest_for(item: dict, dest_root: str) -> str:
    return os.path.join(dest_root, *item["dest_rel"].split("/"))


def check_dest(src: str, dest_root: str, bot: str) -> str | None:
    d, s = _norm(dest_root), _norm(src)
    if _inside(d, s) or _inside(s, d):
        return "the target is inside the folder itself (a loop)"
    if os.name == "nt":
        if os.path.splitdrive(d)[0].upper() == os.path.splitdrive(_norm(bot))[0].upper():
            return "the target is on the same drive: nothing would be freed"
        if os.path.splitdrive(d)[0].upper() == os.path.splitdrive(s)[0].upper():
            return "the target is on the same drive as the folder"
    if os.path.basename(d).upper() != STORE:
        return f"the target folder must be <drive>\\{STORE}"
    return None


# ------------------------------------------------------------------------------------------------ the move
def make_junction(link: str, target: str) -> None:
    """An NTFS junction (mklink /J) on Windows (no admin needed); a symlink elsewhere (the Linux tests)."""
    if os.name == "nt":
        r = subprocess.run(["cmd", "/c", "mklink", "/J", link, target], capture_output=True, text=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode != 0 or not is_link(link):
            raise OSError("mklink /J failed: " + (r.stdout + r.stderr).strip()[:200])
    else:
        os.symlink(target, link, target_is_directory=True)


def remove_link(link: str) -> None:
    """Remove ONLY the junction / link itself, never what it points to."""
    if not is_link(link):
        raise OSError("not a link: " + link)
    if os.name == "nt":
        os.rmdir(link)              # rmdir of a junction removes the link, the target stays
    else:
        os.unlink(link)


def plan_steps(src: str, dest: str) -> list:
    old = src + OLD_SUFFIX
    return [f"copy {src} -> {dest}",
            "check the copy: same number of files and same size, else delete the copy and stop (nothing changed)",
            f"rename {src} -> {old} (fails if a program has a file open there: then delete the copy and stop)",
            f"junction {src} -> {dest} (every program keeps using the old path)",
            f"check the junction shows the same files, else remove the junction, rename {old} back, delete the copy",
            f"copy any file written meanwhile, then delete {old}"]


def move(src: str, dest_root: str, bot: str, base: str, root: str, dry_run: bool = False, link_fn=None,
         copy_fn=None, free_fn=None, stage=None) -> dict:
    """One folder -> dest_root, junction left behind. {ok, moved, say, steps}. Never leaves half a move: on any failure before
    the junction is checked, the original folder is back at its path and the copy is gone."""
    link_fn = link_fn or make_junction
    copy_fn = copy_fn or (lambda a, b: shutil.copytree(a, b, copy_function=shutil.copy2, symlinks=True))
    free_fn = free_fn or (lambda p: shutil.disk_usage(p).free)
    item = {"src": src, "dest_rel": base + "/" + os.path.relpath(src, root).replace("\\", "/")}
    dest = dest_for(item, dest_root)
    res = {"ok": False, "moved": 0, "src": src, "dest": dest, "steps": plan_steps(src, dest), "say": ""}
    why = check_src(src, base, root) or check_dest(src, dest_root, bot)
    if why:
        res["say"] = f"{os.path.basename(src)}: not moved: {why}"
        return res
    m = measure(src)
    snap = _stat_map(src) or {}             # {rel: (size, mtime_ns)} before the copy: the 'late' step knows what changed after it
    if os.path.exists(dest) and os.listdir(dest):
        dest = dest + "-" + time.strftime("%Y%m%d-%H%M%S")
        res["dest"] = dest
        res["steps"] = plan_steps(src, dest)
    try:
        os.makedirs(dest_root, exist_ok=True)
        if free_fn(dest_root) < m["bytes"] + KEEP_FREE:
            res["say"] = f"{os.path.basename(src)}: not moved: the other disk has too little free space"
            return res
    except OSError as e:
        res["say"] = f"{os.path.basename(src)}: not moved: the other disk is not writable ({e})"
        return res
    if dry_run:
        res.update(ok=True, say=f"{os.path.basename(src)}: would move {m['bytes'] / GB:.1f} GB to {dest} (dry run: nothing changed)")
        return res
    old = src + OLD_SUFFIX
    if os.path.exists(old):
        res["say"] = f"{os.path.basename(src)}: not moved: {old} is left from an earlier try (delete it by hand first)"
        return res
    stage = stage or (lambda s: None)
    renamed = linked = False
    try:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        stage("copy")
        copy_fn(src, dest)
        c = measure(dest)
        if (c["files"], c["bytes"]) != (m["files"], m["bytes"]):
            raise OSError(f"the copy differs ({c['files']} files / {c['bytes']} bytes vs {m['files']} / {m['bytes']})")
        stage("rename")
        os.rename(src, old)
        renamed = True
        stage("link")
        link_fn(src, dest)
        linked = True
        stage("check")
        if not is_link(src) or _norm(os.path.realpath(src)) != _norm(os.path.realpath(dest)):
            raise OSError("the junction does not point at the copy")
        if sorted(os.listdir(src)) != sorted(os.listdir(dest)):
            raise OSError("the junction does not show the copied files")
    except BaseException as e:   # a Ctrl+C / SystemExit rolls back too, then goes on up
        # roll back: the junction off, the original folder back, the copy deleted (only the copy, only under dest_root)
        back = []
        try:
            if linked or is_link(src):
                remove_link(src)
            if renamed and os.path.isdir(src) and not is_link(src):
                # a program made a new folder at the path in the moment between rename and junction: keep it aside, never lose it
                aside = src + ".le_new-" + time.strftime("%Y%m%d-%H%M%S")
                os.rename(src, aside)
                back.append(f"files written during the move are kept in {aside}")
            if renamed and not os.path.exists(src):
                os.rename(old, src)
            back.append("ok")
        except Exception as e2:
            back.append(f"ROLLBACK PROBLEM: {e2}")
        try:
            if os.path.isdir(dest) and not is_link(dest) and _inside(dest, dest_root) and _norm(dest) != _norm(dest_root):
                shutil.rmtree(dest)
        except Exception:
            back.append(f"the partial copy {dest} could not be deleted (safe to delete by hand)")
        restored = os.path.isdir(src) and not is_link(src)
        res["say"] = (f"{os.path.basename(src)}: not moved ({e}); "
                      + ("everything is back as it was" + "".join("; " + x for x in back if x != "ok") if restored
                         else "CHECK: " + "; ".join(back) + f" (original at {old})"))
        res["rolled_back"] = restored
        if not isinstance(e, Exception):
            raise
        return res
    # the junction works: copy anything written to the old folder meanwhile, then delete the old folder
    try:
        stage("late")
        conflict = []
        for dp, _dn, fns in os.walk(old):
            for fn in fns:
                a = os.path.join(dp, fn)
                rel = os.path.relpath(a, old).replace("\\", "/")
                b = os.path.join(dest, os.path.relpath(a, old))
                sa, orig = _st(a), snap.get(rel)
                if sa is not None and sa == orig:
                    continue                                  # unchanged since the copy: the new place has it
                sb = _st(b) if os.path.lexists(b) else None
                if sb is None or (orig is not None and sb == orig) or sb == sa:
                    if sb != sa:                              # the new place is untouched since the copy: the old side's change wins
                        os.makedirs(os.path.dirname(b), exist_ok=True)
                        shutil.copy2(a, b)
                else:
                    conflict.append(rel)                      # changed on BOTH sides: never overwrite, never delete the old side
        if conflict:
            res.update(ok=True, moved=0, say=f"{os.path.basename(src)}: moved and working; {len(conflict)} file(s) changed on both sides "
                                             f"({conflict[0]}): the old copy {old} {KEPT}")
            return res
        stage("delete")
        if is_link(old):
            raise OSError("the old folder is a link")
        shutil.rmtree(old)
        res.update(ok=True, moved=m["bytes"], say=f"{os.path.basename(src)}: moved {m['bytes'] / GB:.1f} GB to {dest} (junction left)")
    except BaseException as e:   # noqa: BLE001  the old copy stays (the next run's recover compares it file by file)
        res.update(ok=True, moved=0, say=f"{os.path.basename(src)}: moved and working, but the old copy {old} could not be "
                                         f"deleted ({e}): {KEPT}")
        if not isinstance(e, Exception):
            raise
    return res


# ------------------------------------------------------------------------------------------------ undo: a link over git-tracked files
# day-autoroom (lead 2026-12-02): MAKE ROOM before f3c16671 could move research\runs (git tracks ~2,300 files there). A junction over
# tracked files can stop the auto-update (or have it write onto the other disk). engine/self_heal.fix_tracked_links finds such a link
# and puts the real folder back: copy back -> check count + size -> remove the link -> rename into place -> check; any error = the link
# is back exactly as it was. The copy on the other disk is deleted only when it sits under <disk>\LE_STORAGE.
LINK_SCAN_DEPTH = 3


def find_tracked_links(bot: str, budget_s: float = 8.0, tracked=None) -> list:
    """[rel] of links / junctions inside the bot folder (depth <= 3, never inside .git) that hold git-tracked files."""
    tracked = tracked or GIT_TRACKED
    out, t0 = [], time.time()
    for dp, dn, _fn in os.walk(bot):
        depth = 0 if dp == bot else os.path.relpath(dp, bot).count(os.sep) + 1
        keep = []
        for d in dn:
            p = os.path.join(dp, d)
            if d == ".git" or d.endswith(".git"):
                continue
            if is_link(p):
                rel = os.path.relpath(p, bot).replace("\\", "/")
                if tracked(bot, rel):
                    out.append(rel)
                continue                                   # never walk through a link
            if depth < LINK_SCAN_DEPTH - 1:
                keep.append(d)
        dn[:] = keep
        if time.time() - t0 > budget_s:
            break
    return sorted(out)


def unmove(link: str, free_fn=None, stage=None, copy_fn=None, deadline: float | None = None) -> dict:
    """Put the real folder back at `link` (a junction / link). {ok, say, bytes}. deadline: the copy stops there (rolled back)."""
    free_fn = free_fn or (lambda p: shutil.disk_usage(p).free)
    copy_fn = copy_fn or (copy_until(deadline) if deadline else
                          (lambda a, b: shutil.copytree(a, b, copy_function=shutil.copy2, symlinks=True)))
    stage = stage or (lambda s: None)
    name = os.path.basename(link)
    res = {"ok": False, "say": "", "bytes": 0}
    if not is_link(link):
        res["say"] = f"{name}: not a link: nothing to put back"
        return res
    target = os.path.realpath(link)
    if not os.path.isdir(target):
        res["say"] = f"{name}: the link points at a folder that is missing ({target}): the other disk may be off"
        return res
    m = measure(target)
    if m["links"] or not m["complete"]:
        res["say"] = f"{name}: the moved copy holds links or unreadable files: left alone"
        return res
    back = link + ".le_back"
    if os.path.exists(back):
        res["say"] = f"{name}: {back} is left from an earlier try: left alone"
        return res
    try:
        if free_fn(os.path.dirname(link)) < m["bytes"] + KEEP_FREE:
            res["say"] = f"{name}: too little room on the bot's drive to put back {m['bytes'] / GB:.1f} GB"
            return res
    except OSError:
        pass
    unlinked = False
    try:
        stage("copy")
        copy_fn(target, back)
        c = measure(back)
        if (c["files"], c["bytes"]) != (m["files"], m["bytes"]):
            raise OSError(f"the copy differs ({c['files']} files / {c['bytes']} bytes vs {m['files']} / {m['bytes']})")
        stage("unlink")
        remove_link(link)
        unlinked = True
        stage("rename")
        os.rename(back, link)
        stage("check")
        if is_link(link) or (measure(link)["files"], measure(link)["bytes"]) != (m["files"], m["bytes"]):
            raise OSError("the folder back in place does not match")
    except Exception as e:  # noqa: BLE001
        why = []
        try:
            if os.path.isdir(link) and not is_link(link) and unlinked:
                os.rename(link, back)                       # the half-restored folder aside, then the link again
            if unlinked and not os.path.lexists(link):
                make_junction(link, target) if os.name == "nt" else os.symlink(target, link, target_is_directory=True)
        except Exception as e2:  # noqa: BLE001
            why.append(f"ROLLBACK PROBLEM: {e2}")
        try:
            if os.path.isdir(back) and not is_link(back):
                shutil.rmtree(back)
        except Exception:  # noqa: BLE001
            why.append(f"the partial copy {back} could not be deleted")
        ok_back = is_link(link) and _norm(os.path.realpath(link)) == _norm(target)
        res["say"] = f"{name}: not put back ({e}); " + ("the link is back as it was" if ok_back else "CHECK: " + "; ".join(why))
        if not isinstance(e, Exception):
            raise
        return res
    # the real folder is back: the moved copy goes only when it sits in <disk>\LE_STORAGE
    res.update(ok=True, bytes=m["bytes"], say=f"{name}: the real folder is back ({m['bytes'] / GB:.1f} GB)")
    try:
        if any(part.upper() == STORE for part in _norm(target).replace("\\", "/").split("/")):
            shutil.rmtree(target)
    except Exception:  # noqa: BLE001
        res["say"] += f"; the old copy {target} stays (delete it by hand)"
    return res


# ------------------------------------------------------------------------------------------------ recovery after a killed run
# red team 2026-12-02: a move / put-back killed between its steps (a reboot, Task Scheduler ending the child, a BaseException that skips
# the except-Exception rollback) can leave: <src>.le_old with no <src> (killed between rename and junction), <link>.le_back (killed in
# a put-back), or a half copy in <disk>\LE_STORAGE. recover() puts each right, at the start of every hands-free run.
def _scan_dirs(root: str, depth: int = LINK_SCAN_DEPTH, budget_s: float = 8.0):
    """(path, name) of every folder under root to `depth` levels, never inside .git, never through a link (links are yielded)."""
    t0 = time.time()
    if not root or not os.path.isdir(root):
        return
    for dp, dn, fns in os.walk(root):
        lvl = 0 if dp == root else os.path.relpath(dp, root).count(os.sep) + 1
        for f in fns:                                   # a link whose target is gone is listed as a file by os.walk
            if is_link(os.path.join(dp, f)):
                yield os.path.join(dp, f), f
        keep = []
        for d in dn:
            if d == ".git" or d.endswith(".git"):
                continue
            p = os.path.join(dp, d)
            yield p, d
            if not is_link(p) and lvl < depth - 1:
                keep.append(d)
        dn[:] = keep
        if time.time() - t0 > budget_s:
            return


def leftovers(bot: str, nt: str | None) -> list:
    """[path] of .le_old / .le_back folders a killed run left."""
    return sorted(p for root in (bot, nt) for p, d in _scan_dirs(root) if d.endswith(OLD_SUFFIX) or d.endswith(".le_back"))


def dangling(bot: str, nt: str | None) -> list:
    """[(base, rel, target)] of links / junctions whose target is gone (the other disk off, locked by BitLocker, unplugged)."""
    out = []
    for base, root in (("bot", bot), ("nt", nt)):
        for p, _d in _scan_dirs(root):
            if is_link(p) and not os.path.isdir(p):
                try:
                    tgt = os.readlink(p)
                except OSError:
                    tgt = "?"
                out.append((base, os.path.relpath(p, root).replace("\\", "/"), str(tgt)))
    return out


def _st(p: str):
    """(size, mtime_ns) of a file, None when it cannot be read."""
    try:
        st = os.lstat(p)
        return (st.st_size, st.st_mtime_ns)
    except OSError:
        return None


def _stat_map(root: str) -> dict | None:
    """{relative path: (size, mtime_ns)} of every file under root; None when it holds a link or cannot be read whole."""
    out = {}
    for dp, dn, fns in os.walk(root):
        for d in dn:
            if is_link(os.path.join(dp, d)):
                return None
        for f in fns:
            p = os.path.join(dp, f)
            if is_link(p):
                return None
            st = _st(p)
            if st is None:
                return None
            out[os.path.relpath(p, root).replace("\\", "/")] = st
    return out


def _files(root: str) -> dict | None:
    """{relative path: size} of every file under root; None when it holds a link or cannot be read whole (then: never provable)."""
    out = {}
    for dp, dn, fns in os.walk(root):
        for d in dn:
            if is_link(os.path.join(dp, d)):
                return None
        for f in fns:
            p = os.path.join(dp, f)
            try:
                if is_link(p):
                    return None
                out[os.path.relpath(p, root).replace("\\", "/")] = os.lstat(p).st_size
            except OSError:
                return None
    return out


def identical(a: str, b: str) -> bool:
    """True only when EVERY file of a exists in b at the same relative path with the same size AND the same modified time
    (copy2 keeps the time: a file appended to or rewritten on either side after the copy differs)."""
    fa, fb = _stat_map(a), _stat_map(b)
    if fa is None or fb is None:
        return False
    return all(fb.get(rel) == st for rel, st in fa.items())


def covered(a: str, b: str, how: str = ">=") -> bool:
    """True only when EVERY file of a exists in b at the same relative path with a size  b >= a  (how ">=": b grew) /
    b == a ("==") / b >= a for a partial copy of b ("partial": the same test). Anything unreadable = not proven."""
    fa, fb = _files(a), _files(b)
    if fa is None or fb is None:
        return False
    for rel, n in fa.items():
        if rel not in fb:
            return False
        if how == "==" and fb[rel] != n:
            return False
        if how in (">=", "partial") and fb[rel] < n:
            return False
    return True


KEPT = "kept: check"            # a recover() line with this = a NEEDS YOU item in engine/self_heal (never deleted when in doubt)


def recover(bot: str, nt: str | None, dest_root: str | None = None) -> list:
    """Put right what a killed move / put-back left. [line]. Deletes ONLY what is provably a duplicate (every file by relative
    path + size, compared file by file); in doubt keeps both and says KEPT (a NEEDS YOU item). Renames never delete anything."""
    lines = []
    for p in leftovers(bot, nt):
        try:
            if p.endswith(OLD_SUFFIX):
                src = p[: -len(OLD_SUFFIX)]
                if not os.path.lexists(src):
                    os.rename(p, src)                                         # killed between rename and junction
                    lines.append(f"{os.path.basename(src)}: an interrupted move: the folder is back in place")
                elif is_link(src) and os.path.isdir(src) and identical(p, src):
                    shutil.rmtree(p)                                          # every old file identical in the moved folder
                    lines.append(f"{os.path.basename(src)}: the old copy of a finished move deleted (every file identical in the moved folder)")
                else:
                    lines.append(f"{os.path.basename(src)}: {p} holds files the folder in use lacks (or cannot be compared): {KEPT}")
            else:
                link = p[: -len(".le_back")]
                if not os.path.lexists(link):
                    os.rename(p, link)                                        # killed after the link was off: the copy was checked
                    lines.append(f"{os.path.basename(link)}: an interrupted put-back finished (the real folder is in place)")
                elif is_link(link) and os.path.isdir(link) and covered(p, link, "partial"):
                    shutil.rmtree(p)                                          # a partial copy of what the link holds: it runs again
                    lines.append(f"{os.path.basename(link)}: a half put-back copy deleted (it runs again)")
                else:
                    lines.append(f"{os.path.basename(link)}: {p} holds files the folder in use lacks (or cannot be compared): {KEPT}")
        except Exception as e:  # noqa: BLE001
            lines.append(f"{os.path.basename(p)}: could not put right ({type(e).__name__}): {KEPT}")
    if dest_root and os.path.isdir(dest_root):
        # every folder a link / junction points at: never deleted, nor anything inside one, nor a folder holding one
        targets = [_norm(os.path.realpath(p)) for root in (bot, nt) for p, _d in _scan_dirs(root) if is_link(p)]
        for base, root in (("bot", bot), ("nt", nt)):
            top = os.path.join(dest_root, base)
            if not root or not os.path.isdir(top):
                continue
            for d, _n in list(_scan_dirs(top, depth=4)):
                if is_link(d) or not os.path.isdir(d):
                    continue
                rel = os.path.relpath(d, top).replace("\\", "/")
                rel0 = re.sub(r"-\d{8}-\d{6}$", "", rel)
                if not any(b == base and fnmatch.fnmatch(rel0.lower(), pat.lower()) for _k, b, pat, _n2 in MOVABLE):
                    continue
                src = os.path.join(root, *rel0.split("/"))
                nd = _norm(os.path.realpath(d))
                if _norm(os.path.realpath(src)) == nd:
                    continue                                                 # the same folder (directly or through a junction)
                if any(_inside(t, nd) or _inside(nd, t) for t in targets):
                    continue                                                 # inside / holding a folder a junction points at
                if not os.path.isdir(src) or is_link(src) or os.path.exists(src + OLD_SUFFIX) or os.path.exists(src + ".le_back"):
                    lines.append(f"{rel}: a copy on the other disk without its folder in place: {KEPT}")
                    continue
                if covered(d, src, "=="):
                    try:
                        shutil.rmtree(d)                                     # every file is in the original, same size: a duplicate
                        lines.append(f"{rel}: a half copy on the other disk deleted (every file is in the original)")
                    except Exception as e:  # noqa: BLE001
                        lines.append(f"{rel}: a half copy on the other disk could not be deleted ({type(e).__name__})")
                else:
                    lines.append(f"{rel}: a copy on the other disk holds files the original lacks: {KEPT}")
    return lines


# ------------------------------------------------------------------------------------------------ the hands-free run (engine/self_heal)
# day-autoroom 2026-12-02 (owner: "figure it out", no PC steps): engine/self_heal.fix_room starts `make_room.py auto` as a low-priority,
# detached child once a day when the disk is low, every account is flat and it is not the trading day. Only what is safe with the
# bot RUNNING: research/runs/_cache, backups, logs sub-folders untouched for a day; the self-heal clean + pip / npm caches + old TEMP;
# git gc (no --prune=now: an update may fetch meanwhile). Everything else is listed as "needs a click" (TRADE HOME d).
AUTO_KEYS = ("runs_cache", "backups", "logs_old")
AUTO_BUDGET_S = 20 * 60
INTERNAL_BUS = ("SATA", "NVME", "SAS", "RAID", "ATA", "SCSI", "SSA", "FIBRE CHANNEL")


def auto_window(now: float) -> bool:
    """Weekdays from 17:05 ET (after the MFFU 17:00 halt) until 01:50 ET; Saturday and Sunday any time. Never 01:50-17:05 on a weekday."""
    for e in _et_all(now):
        m = e.hour * 60 + e.minute
        if e.weekday() < 5 and 110 <= m < 17 * 60 + 5:
            return False
    return True


def detect_drives(run=None) -> list:
    """The PC's drives as the .ps1 lists them (letter, label, fs, type, bus, size, free), from PowerShell; [] when unknown."""
    run = run or subprocess.run
    ps = ("$o = foreach ($d in @(Get-CimInstance Win32_LogicalDisk)) { $b = ''; try { $b = [string]((Get-Partition -DriveLetter "
          "$d.DeviceID.Substring(0,1) -ErrorAction Stop | Get-Disk -ErrorAction Stop).BusType) } catch { }; [pscustomobject]@{ "
          "letter = $d.DeviceID; label = [string]$d.VolumeName; fs = [string]$d.FileSystem; type = [int]$d.DriveType; bus = $b; "
          "size = [int64]$d.Size; free = [int64]$d.FreeSpace } }; ConvertTo-Json -InputObject @($o) -Compress")
    try:
        r = run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True, text=True, timeout=120,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        d = json.loads((r.stdout or "").strip() or "[]")
        return d if isinstance(d, list) else [d]
    except Exception:
        return []


def pick_auto(drives: list, bot_drive: str) -> dict | None:
    """The hands-free run is stricter than the window: the bus must be KNOWN internal (an unknown bus could be a USB disk)."""
    return pick_drive([d for d in drives or [] if isinstance(d, dict) and str(d.get("bus") or "").upper() in INTERNAL_BUS], bot_drive)


def copy_until(deadline: float):
    """A copytree that stops at the deadline (TimeoutError -> move() rolls back: the copy is deleted, the folder stays)."""
    def cp(a, b):
        for dp, _dn, fns in os.walk(a):
            d = os.path.join(b, os.path.relpath(dp, a))
            os.makedirs(d, exist_ok=True)
            for fn in fns:
                if time.time() > deadline:
                    raise TimeoutError("the 20-minute budget ran out (the rest tomorrow)")
                shutil.copy2(os.path.join(dp, fn), os.path.join(d, fn))
    return cp


def clean_temp(temp: str | None, now: float, days: int = 7, bot: str = ROOT) -> int:
    """Files older than `days` in the user's TEMP (never a link, never when TEMP looks wrong: not a folder named Temp, the bot folder,
    the profile). Locked files are skipped. Returns the bytes removed."""
    if not temp or not os.path.isdir(temp) or os.path.basename(_norm(temp)).lower() != "temp" or is_link(temp):
        return 0
    if _inside(bot, temp) or _inside(temp, bot) or _norm(temp) == _norm(os.path.expanduser("~")):
        return 0
    freed = 0
    for dp, dn, fns in os.walk(temp):
        dn[:] = [x for x in dn if not is_link(os.path.join(dp, x))]
        for fn in fns:
            p = os.path.join(dp, fn)
            try:
                st = os.lstat(p)
                if is_link(p) or now - st.st_mtime < days * 86400:
                    continue
                os.remove(p)
                freed += st.st_size
            except OSError:
                continue
    return freed


def auto_clean(bot: str, now: float, run=None) -> list:
    """The non-admin cleans: the self-heal clean (old logs / zips / caches / NinjaTrader log + trace > 14 d / __pycache__), pip and
    npm caches, TEMP files older than 7 days. [(what, bytes or None)]; never raises."""
    run = run or subprocess.run
    out = []
    try:
        from engine import self_heal as SH
        r = SH.clean(SH.Ctx(root=bot, now=now, apply=True))
        out.append(("self-heal clean", r["bytes"]))
    except Exception as e:  # noqa: BLE001
        out.append((f"self-heal clean failed softly ({type(e).__name__})", None))
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        r = run([sys.executable, "-m", "pip", "cache", "purge"], capture_output=True, text=True, timeout=300, creationflags=flags)
        out.append(("pip cache", None if r.returncode else 0))
    except Exception:
        pass
    npm = shutil.which("npm")
    if npm:
        try:
            run([npm, "cache", "clean", "--force"], capture_output=True, text=True, timeout=300, creationflags=flags)
            out.append(("npm cache", 0))
        except Exception:
            pass
    out.append(("old TEMP files", clean_temp(os.environ.get("TEMP") or os.environ.get("TMP"), now, bot=bot)))
    return out


def git_busy(procs=None) -> bool:
    names = procs if procs is not None else [n for _p, n in _procs_safe()]
    return any(n in ("git", "git.exe", "git-remote-https.exe", "git-remote-https") for n in names)


def auto(bot: str, nt: str | None, now: float | None = None, facts: dict | None = None, drives=None, budget_s: float = AUTO_BUDGET_S,
         free_fn=None, cleaner=None, gc=None, procs=None, link_fn=None, mover=None, dest=None, min_bytes: int = MIN_MOVE,
         mode: str = "full", unmover=None) -> dict:
    """The hands-free run. {t0, t_end, ok, why, mode, free_before, free_after, moved, to, done[], click[], tl[]} (bytes).
    mode "repair" = only put right what a killed run left and put back links over git-tracked files (no cleans, no moves)."""
    t0 = time.time() if now is None else now
    _start = time.time()
    deadline = _start + budget_s
    clock = lambda: t0 + (time.time() - _start)      # landing 12-03: the window check on `now`'s clock (= the real clock on the PC; a test's Saturday stays Saturday)
    free_fn = free_fn or (lambda p: shutil.disk_usage(p).free)
    res = {"t0": int(t0), "t_end": None, "ok": False, "why": None, "mode": mode, "free_before": None, "free_after": None, "moved": 0,
           "to": None, "done": [], "click": [], "tl": []}
    try:
        res["free_before"] = int(free_fn(bot))
    except OSError:
        pass
    facts = facts if facts is not None else live_facts(bot)
    if not auto_window(t0) or not auto_window(t0 + budget_s + 600):     # never INTO the trading day either (a 01:45 start)
        res["why"] = "the trading day (weekdays 01:50-17:05 ET), or too close to it: not now"
    elif facts.get("flat_why"):
        res["why"] = f"not every account is flat ({facts['flat_why']}): not now"
    if res["why"]:
        res["t_end"] = int(time.time())
        return res
    drives = detect_drives() if drives is None else drives
    drive = pick_auto(drives, os.path.splitdrive(os.path.abspath(bot))[0])
    rdest = dest or (drive["letter"] + "\\" + STORE if drive else None)
    for ln in recover(bot, nt, rdest):                                        # a killed run's leftovers first
        res["done"].append([ln[:160], None])
    for rel in find_tracked_links(bot):                                       # a link over git-tracked files: the real folder back
        if time.time() > deadline:
            res["tl"].append([rel, False, "the time budget ran out (next run)"])
            break
        r = (unmover or unmove)(os.path.join(bot, *rel.split("/")), deadline=deadline)
        res["tl"].append([rel, bool(r["ok"]), r["say"][:160]])
    if mode == "repair":
        try:
            res["free_after"] = int(free_fn(bot))
        except OSError:
            pass
        res["ok"] = True
        res["t_end"] = int(time.time())
        return res
    for what, n in (cleaner or (lambda: auto_clean(bot, t0)))():
        res["done"].append([what, n])
    if not drive:
        res["click"].append(["no other disk found (internal, NTFS, 20 GB+ free): the moves wait", None])
    else:
        res["to"] = drive["letter"]
        dest_root = dest or (drive["letter"] + "\\" + STORE)
        for it in candidates(bot, nt, keys=AUTO_KEYS, now=t0, min_bytes=min_bytes):
            if it["skip"]:
                continue
            why = guard(it["needs"], t0, facts.get("bot_running"), facts.get("flat_why"), facts.get("nt_running"))
            if why:
                res["click"].append([it["dest_rel"], it["bytes"]])
                continue
            if time.time() > deadline or not auto_window(clock() + 600):
                res["done"].append([it["dest_rel"] + ": the time budget ran out, the rest tomorrow", 0])
                break
            r = (mover or move)(it["src"], dest_root, bot, it["base"], bot if it["base"] == "bot" else nt,
                                link_fn=link_fn, copy_fn=copy_until(deadline))
            res["moved"] += int(r.get("moved") or 0)
            res["done"].append([r.get("say", "")[:160], int(r.get("moved") or 0)])
    # git gc: never with a git running (an update), never --prune=now (objects a fetch is writing stay)
    if git_busy(procs):
        res["done"].append(["git gc skipped: git is busy", None])
    elif time.time() < deadline:
        try:
            (gc or (lambda: subprocess.run(["git", "-C", bot, "gc", "--quiet"], capture_output=True, timeout=max(60, deadline - time.time()),
                                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))))()
            res["done"].append(["git gc", None])
        except Exception as e:  # noqa: BLE001
            res["done"].append([f"git gc did not finish ({type(e).__name__})", None])
    # what needs a click: the folders only a stopped bot / closed NinjaTrader allows, and the two Windows parts
    for it in candidates(bot, nt, now=t0, min_bytes=min_bytes):
        if it["key"] in AUTO_KEYS or it["skip"]:
            continue
        res["click"].append([it["dest_rel"], it["bytes"]])
    res["click"].append(["hibernation off + Windows cleanup (need the Windows Yes)", None])
    try:
        res["free_after"] = int(free_fn(bot))
    except OSError:
        pass
    res["ok"] = True
    res["t_end"] = int(time.time())
    return res


def low_priority() -> None:
    """This process in background mode: low CPU AND low disk priority on Windows (the live loop is never slowed); nice 19 elsewhere."""
    try:
        if os.name == "nt":
            import ctypes
            k = ctypes.windll.kernel32
            k.SetPriorityClass(k.GetCurrentProcess(), 0x00100000)          # PROCESS_MODE_BACKGROUND_BEGIN
        else:
            os.nice(19)
    except Exception:
        pass


def take_lock(path: str, stale_s: float = 3600) -> bool:
    """One hands-free run at a time (a lock older than an hour is a crash's)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for _ in range(2):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, "w") as fh:
                fh.write(f"{os.getpid()} {int(time.time())}")
            return True
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(path) <= stale_s:
                    return False
                os.remove(path)
            except OSError:
                return False
        except OSError:
            return False
    return False


def run_auto(bot: str, nt: str | None, out: str, budget_s: float = AUTO_BUDGET_S, mode: str = "full") -> int:
    """The child engine/self_heal starts: lock, low priority, auto(), the result to `out` (logs/self_heal/room.json), unlock."""
    lock = out + ".lock"
    if not take_lock(lock):
        return 3
    try:
        low_priority()
        try:
            r = auto(bot, nt, budget_s=budget_s, mode=mode)
        except Exception as e:  # noqa: BLE001
            r = {"t0": int(time.time()), "t_end": int(time.time()), "ok": False, "why": f"crashed softly ({type(e).__name__}: {str(e)[:80]})",
                 "mode": mode, "moved": 0, "done": [], "click": [], "tl": []}
        tmp = out + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(r, fh)
        os.replace(tmp, out)
        return 0 if r.get("ok") else 1
    finally:
        try:
            os.remove(lock)
        except OSError:
            pass


# ------------------------------------------------------------------------------------------------ plan text
def plan_text(drive: dict | None, items: list, guards: dict) -> list:
    lines = []
    if not drive:
        lines.append("No other disk found (fixed, NTFS, not USB, 20 GB+ free): the moves are skipped, the cleans still run.")
    else:
        lines.append(f"Other disk: {drive['letter']} {drive.get('label') or ''} {float(drive['free']) / GB:.0f} GB free -> "
                     f"{drive['letter']}\\{STORE}")
    total = 0
    for it in items:
        if it.get("skip"):
            lines.append(f"  skip  {it['dest_rel']:<28} {it['bytes'] / GB:6.1f} GB  {it['skip']}")
            continue
        why = guards.get(it["needs"])
        if why:
            lines.append(f"  wait  {it['dest_rel']:<28} {it['bytes'] / GB:6.1f} GB  {why}")
            continue
        total += it["bytes"]
        lines.append(f"  move  {it['dest_rel']:<28} {it['bytes'] / GB:6.1f} GB")
    lines.append(f"Could move now: {total / GB:.1f} GB")
    return lines


# ------------------------------------------------------------------------------------------------ CLI (the .ps1 calls these)
def _nt_default() -> str | None:
    try:
        from engine import self_heal as SH
        return SH.nt_folder()
    except Exception:
        return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="MAKE ROOM logic (scripts/make_room.ps1 calls it)")
    ap.add_argument("cmd", choices=["pick", "biggest", "candidates", "guard", "move", "plan", "auto"])
    ap.add_argument("--bot", default=ROOT)
    ap.add_argument("--nt", default=None)
    ap.add_argument("--drives", default=None, help="JSON file of the drives (the .ps1 writes it)")
    ap.add_argument("--drive", default=None)
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--budget", type=float, default=60.0)
    ap.add_argument("--src", default=None)
    ap.add_argument("--dest-root", default=None)
    ap.add_argument("--bot-running", default="0")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out", default=None, help="auto: the result file (engine/self_heal reads it)")
    ap.add_argument("--mode", default="full", choices=["full", "repair"], help="auto: repair = only put right / put back")
    a = ap.parse_args(argv)
    nt = a.nt or _nt_default()
    if a.cmd == "auto":
        return run_auto(a.bot, nt, a.out or os.path.join(a.bot, "logs", "self_heal", "room.json"), mode=a.mode)
    if a.cmd == "pick":
        drives = json.load(open(a.drives, encoding="utf-8-sig")) if a.drives else []
        if isinstance(drives, dict):
            drives = [drives]
        print(json.dumps(pick_drive(drives, os.path.splitdrive(os.path.abspath(a.bot))[0])))
        return 0
    if a.cmd == "biggest":
        for p, b, who in biggest(a.drive or (os.path.splitdrive(os.path.abspath(a.bot))[0] + os.sep), a.top, a.budget):
            print(f"{b / GB:8.1f} GB  {who:<7}  {p}")
        return 0
    facts = live_facts(a.bot, a.bot_running == "1") if a.cmd in ("guard", "move", "plan", "candidates") else {}
    now = time.time()
    gd = {n: guard(n, now, facts.get("bot_running"), facts.get("flat_why"), facts.get("nt_running"))
          for n in ("bot_stopped", "bot_flat", "nt_closed")} if facts else {}
    if a.cmd == "guard":
        print(json.dumps(dict(facts, guards=gd)))
        return 0
    if a.cmd in ("candidates", "plan"):
        items = candidates(a.bot, nt)
        for it in items:
            it["wait"] = gd.get(it["needs"]) if gd else None
        if a.cmd == "plan":
            drive = None
            if a.drives:
                drives = json.load(open(a.drives, encoding="utf-8-sig"))
                drive = pick_drive(drives if isinstance(drives, list) else [drives], os.path.splitdrive(os.path.abspath(a.bot))[0])
            for ln in plan_text(drive, items, gd):
                say(ln)
            return 0
        print(json.dumps(items))
        return 0
    # move: the guard again, right before the move (the .ps1's question may have waited minutes)
    src = os.path.abspath(a.src or "")
    base, root = ("bot", a.bot) if _inside(src, a.bot) else ("nt", nt)
    needs = next((n for _k, b, pat, n in MOVABLE if b == base and root and
                  fnmatch.fnmatch(os.path.relpath(src, root).replace("\\", "/").lower(), pat.lower())), None)
    why = gd.get(needs) if needs else "not on the movable list"
    if why:
        print(json.dumps({"ok": False, "moved": 0, "say": f"{os.path.basename(src)}: not moved: {why}"}))
        return 1
    if a.dry_run:
        r = move(src, a.dest_root, a.bot, base, root, dry_run=True)
        print(json.dumps(r))
        return 0 if r["ok"] else 1
    lock = os.path.join(a.bot, "logs", "self_heal", "room.json.lock")      # never at the same time as the hands-free run
    if not take_lock(lock):
        print(json.dumps({"ok": False, "moved": 0, "say": f"{os.path.basename(src)}: not moved: the automatic MAKE ROOM is running; "
                                                         "try again in 20 minutes"}))
        return 1
    try:
        r = move(src, a.dest_root, a.bot, base, root)
    finally:
        try:
            os.remove(lock)
        except OSError:
            pass
    print(json.dumps(r))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    try:  # no black console flashes from its git / mklink children (engine/self_heal starts it detached; night-noflash)
        sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        import engine.nowindow  # noqa: F401
    except Exception:
        pass
    raise SystemExit(main())
