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
    ("backups", "bot", "backups", "bot_flat"),
    ("nt_tick", "nt", "db/tick", "nt_closed"),
    ("nt_minute", "nt", "db/minute", "nt_closed"),
    ("nt_backup", "nt", "backup", "nt_closed"),
)
# file names that must never leave their place; a folder holding one never moves
NEVER_FILES = ("live_model*.json", "ninjatrader.sqlite*", ".env*", "live_state*.json", "ninjatrader_state*.json", "guards_state*",
               "accounts*.json", "*.kdbx", "id_rsa*", "id_ed25519*")
# folders that never move and never sit inside a moved folder (relative to their base)
NEVER_DIRS = {"bot": (".git", "data", "engine", "ninjatrader", "tools", "scripts", "research", ".venv", "venv"),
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
    out = {"bytes": 0, "files": 0, "links": 0, "never": [], "complete": True}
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
                    out["files"] += 1
                    out["bytes"] += e.stat(follow_symlinks=False).st_size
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


def candidates(bot: str, nt: str | None, min_bytes: int = MIN_MOVE) -> list:
    """[{key, base, src, dest_rel, needs, bytes, files, skip}] of the movable folders that exist. skip = why it will not move."""
    out = []
    seen = []
    for key, base, rel, needs in MOVABLE:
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
    if rel.lower() in NEVER_DIRS.get(base, ()):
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
    except Exception as e:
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
        return res
    # the junction works: copy anything written to the old folder meanwhile, then delete the old folder
    try:
        stage("late")
        for dp, _dn, fns in os.walk(old):
            for fn in fns:
                a = os.path.join(dp, fn)
                b = os.path.join(dest, os.path.relpath(a, old))
                if not os.path.exists(b) or os.path.getsize(b) != os.path.getsize(a):
                    os.makedirs(os.path.dirname(b), exist_ok=True)
                    shutil.copy2(a, b)
        stage("delete")
        if is_link(old):
            raise OSError("the old folder is a link")
        shutil.rmtree(old)
        res.update(ok=True, moved=m["bytes"], say=f"{os.path.basename(src)}: moved {m['bytes'] / GB:.1f} GB to {dest} (junction left)")
    except Exception as e:
        res.update(ok=True, moved=0, say=f"{os.path.basename(src)}: moved and working, but the old copy {old} could not be "
                                         f"deleted ({e}): run MAKE ROOM again later or delete that folder by hand")
    return res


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
    ap.add_argument("cmd", choices=["pick", "biggest", "candidates", "guard", "move", "plan"])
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
    a = ap.parse_args(argv)
    nt = a.nt or _nt_default()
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
    r = move(src, a.dest_root, a.bot, base, root, dry_run=a.dry_run)
    print(json.dumps(r))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
