"""MAKE ROOM (day-makeroom 2026-12-02): tools/make_room.py + scripts/make_room.ps1 + tools/bat/MAKE_ROOM.bat + TRADE HOME 15.

    python -X utf8 -m tests.test_make_room        # ~2 s, Linux (a symlink stands in for the NTFS junction)

a. the other disk: fixed NTFS, not the bot's drive, not USB / removable / network, 20 GB+ free, the most free space
b. the guard: never 01:50-16:05 ET on a weekday; bot folders need the bot stopped (research / backups: stopped or flat);
   NinjaTrader folders need NinjaTrader closed
c. what may move: only the listed folders; never the bot's state / live_model / .git, never NinjaTrader.sqlite / workspaces;
   a folder holding a never-file is skipped; an already-moved (linked) folder is skipped (no loops); research/runs once
d. the move: copy -> check -> rename -> junction -> delete old; every failure point rolls back to exactly the old tree;
   a target inside the folder / not <drive>\\LE_STORAGE is refused; the dry run changes nothing
e. the CLI move refuses during the session even if the .ps1 asked; the plan text
f. static: the .ps1 deletes nothing but its temp file, every changing step sits behind -DryRun and a Y, no junction / rmdir
   in the .ps1 (Python does it, with rollback), the .bat (CRLF, ASCII, header), TRADE HOME 15
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools import make_room as MR  # noqa: E402

RES: list[bool] = []
GB = MR.GB


def check(name, cond, detail=""):
    RES.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({str(detail)[:800]})" if detail and not cond else ""))


def et(y, mo, d, h, mi):
    from zoneinfo import ZoneInfo
    return dt.datetime(y, mo, d, h, mi, tzinfo=ZoneInfo("America/New_York")).timestamp()


def w(path, data=b"x" * 1000):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def tree_digest(root):
    out = []
    for dp, dn, fns in os.walk(root):
        dn.sort()
        for fn in sorted(fns):
            p = os.path.join(dp, fn)
            out.append((os.path.relpath(p, root), hashlib.sha1(open(p, "rb").read()).hexdigest()))
    return out


# ---------------------------------------------------------------------------------------------------------- a
def part_a():
    D = lambda letter, free, **k: dict({"letter": letter, "label": "", "fs": "NTFS", "type": 3, "bus": "SATA", "size": 1000 * GB,
                                         "free": free * GB}, **k)
    drives = [D("C:", 900), D("E:", 800, bus="USB"), D("F:", 700, type=2), D("G:", 950, type=4), D("H:", 990, fs="FAT32"),
              D("D:", 400), D("I:", 600, bus="NVMe"), D("J:", 10)]
    p = MR.pick_drive(drives, "C:")
    check("a. picks the fixed NTFS non-USB drive with the most free space (I:, not the bot's C:, USB E:, removable F:, network G:, FAT32 H:)",
          p and p["letter"] == "I:", p)
    check("a. nothing fitting -> None (only the bot's drive and a USB stick)", MR.pick_drive([D("C:", 900), D("E:", 800, bus="USB")], "C:") is None)
    check("a. under 20 GB free -> not picked", MR.pick_drive([D("J:", 10)], "C:") is None)
    check("a. lower-case / odd input never crashes", MR.pick_drive([{"letter": "d:", "type": 3, "fs": "ntfs", "free": 50 * GB}, {"x": 1}, None], "c:")["letter"] == "D:")


# ---------------------------------------------------------------------------------------------------------- b
def part_b():
    wed10 = et(2026, 12, 2, 10, 0)
    G = MR.guard
    check("b. weekday 10:00 ET: refused for every kind", all(G(n, wed10, False, None, False) and "trading day" in G(n, wed10, False, None, False)
                                                         for n in ("bot_stopped", "bot_flat", "nt_closed")))
    check("b. weekday 01:50 and 16:04 refused, 01:49 and 16:05 allowed",
          G("bot_flat", et(2026, 12, 2, 1, 50), False, None, False) and G("bot_flat", et(2026, 12, 2, 16, 4), False, None, False)
          and G("bot_flat", et(2026, 12, 2, 1, 49), False, None, False) is None and G("bot_flat", et(2026, 12, 2, 16, 5), False, None, False) is None)
    sat = et(2026, 12, 5, 11, 0)
    check("b. Saturday 11:00 allowed with the bot stopped and NinjaTrader closed", all(G(n, sat, False, None, False) is None
                                                                                       for n in ("bot_stopped", "bot_flat", "nt_closed")))
    check("b. bot running: ticks / depth / logs refused (stop the bot first)", "stop the bot" in (G("bot_stopped", sat, True, None, False) or ""))
    check("b. bot running and flat: research / backups allowed", G("bot_flat", sat, True, None, False) is None)
    check("b. bot running and NOT flat: refused with the reason", "a position is open" in (G("bot_flat", sat, True, "a position is open", False) or ""))
    check("b. NinjaTrader open: its folders refused", "close NinjaTrader" in (G("nt_closed", sat, False, None, True) or ""))
    check("b. unknown kind refused", G("whatever", sat, False, None, False) is not None)


# ---------------------------------------------------------------------------------------------------------- c
def world(tmp):
    bot = os.path.join(tmp, "bot")
    nt = os.path.join(tmp, "Documents", "NinjaTrader 8")
    for rel in ("data/ticks/2026-11-30.parquet", "data/ticks/2026-12-01.parquet", "data/ticks/sub/a.bin", "data/depth/NQ_2026-12-01.csv.gz",
                "data/of_conf/x.json", "research/runs/r1/out.csv", "research/runs/_cache/c.pkl", "logs/server.log", "backups/OLYMPUS_BACKUP_1.zip",
                "data/live_state.json", "data/ninjatrader_state.json", "live_model.json", "live_model_lit.json", "engine/x.py"):
        w(os.path.join(bot, *rel.split("/")))
    import subprocess as _sp                       # a real git: research/runs/r1/out.csv is TRACKED (as ~2,300 files are on the PC)
    _sp.run(["git", "init", "-q", bot], check=True)
    _sp.run(["git", "-C", bot, "add", "research/runs/r1/out.csv", "engine/x.py"], check=True)
    for rel in ("db/tick/NQ 12-26/20261201.ncd", "db/minute/NQ/x.ncd", "db/NinjaTrader.sqlite", "workspaces/a.xml", "templates/t.xml",
                "bin/Custom/a.cs", "backup/b.zip"):
        w(os.path.join(nt, *rel.split("/")))
    return bot, nt


def part_c(tmp):
    bot, nt = world(tmp)
    items = MR.candidates(bot, nt, min_bytes=0)
    rels = {i["dest_rel"]: i for i in items}
    want = {"bot/data/ticks", "bot/data/depth", "bot/data/of_conf", "bot/research/runs/_cache", "bot/logs", "bot/backups",
            "nt/db/tick", "nt/db/minute", "nt/backup"}
    check("c. the listed folders, each once; research/runs itself never (git tracks it), only its _cache", set(rels) == want, sorted(rels))
    check("c. all movable, sizes counted", all(i["skip"] is None and i["bytes"] > 0 for i in items), items)
    never = [i for i in items if re.search(r"sqlite|workspaces|templates|/bin|live_model|live_state|\.git|engine|/data$", i["dest_rel"])]
    check("c. never NinjaTrader.sqlite / workspaces / templates / bin, never the bot's state, live_model, .git, engine", not never, never)
    check("c. the needs: ticks bot_stopped, runs/_cache bot_flat, NinjaTrader nt_closed",
          rels["bot/data/ticks"]["needs"] == "bot_stopped" and rels["bot/research/runs/_cache"]["needs"] == "bot_flat" and rels["nt/db/tick"]["needs"] == "nt_closed")
    check("c. a small folder is skipped by default (200 MB floor)", all(i["skip"] for i in MR.candidates(bot, nt)))
    # a never-file inside a movable folder: that folder stays
    w(os.path.join(bot, "backups", "live_model.json"))
    b = next(i for i in MR.candidates(bot, nt, min_bytes=0) if i["dest_rel"] == "bot/backups")
    check("c. a folder holding live_model*.json is skipped", b["skip"] and "must stay" in b["skip"], b)
    os.remove(os.path.join(bot, "backups", "live_model.json"))
    for src, base, root in ((os.path.join(bot, "data"), "bot", bot), (os.path.join(bot, ".git"), "bot", bot), (os.path.join(bot, "engine"), "bot", bot),
                            (os.path.join(nt, "db"), "nt", nt), (os.path.join(nt, "workspaces"), "nt", nt), (os.path.join(nt, "templates"), "nt", nt),
                            (os.path.join(tmp, "Documents"), "nt", nt)):
        check(f"c. check_src refuses {os.path.relpath(src, tmp)}", MR.check_src(src, base, root) is not None)
    check("c. research/runs (git tracks files there) is refused by check_src: the auto-update needs it in place",
          MR.check_src(os.path.join(bot, "research", "runs"), "bot", bot) is not None
          and not any(k == "runs" or p == "research/runs" for k, _b, p, _n in MR.MOVABLE))
    import subprocess as _sp
    _sp.run(["git", "-C", bot, "add", "-f", "data/of_conf/x.json"], check=True)
    oc = next(i for i in MR.candidates(bot, nt, min_bytes=0) if i["dest_rel"] == "bot/data/of_conf")
    check("c. any movable folder holding a git-tracked file is skipped", oc["skip"] and "git tracks" in oc["skip"], oc)
    _sp.run(["git", "-C", bot, "rm", "-q", "--cached", "data/of_conf/x.json"], check=True)
    old = MR.GIT_TRACKED
    MR.GIT_TRACKED = lambda root, rel: None
    check("c. git cannot answer: left alone (fails closed)", "could not ask git" in (MR.check_src(os.path.join(bot, "data", "ticks"), "bot", bot) or ""))
    MR.GIT_TRACKED = old
    os.symlink(os.path.join(tmp, "elsewhere"), os.path.join(bot, "data", "depth", "lnk"))
    dp = next(i for i in MR.candidates(bot, nt, min_bytes=0) if i["dest_rel"] == "bot/data/depth")
    check("c. a folder with a link inside is skipped", dp["skip"] and "links" in dp["skip"], dp)
    os.remove(os.path.join(bot, "data", "depth", "lnk"))


# ---------------------------------------------------------------------------------------------------------- d
def part_d(tmp):
    bot, nt = world(tmp)
    dest_root = os.path.join(tmp, "D", "LE_STORAGE")
    ticks = os.path.join(bot, "data", "ticks")
    before = tree_digest(ticks)
    r = MR.move(ticks, dest_root, bot, "bot", bot, dry_run=True)
    check("d. dry run: ok, says 'would move', nothing changed", r["ok"] and "would move" in r["say"] and tree_digest(ticks) == before
          and not MR.is_link(ticks) and not os.path.exists(os.path.join(dest_root, "bot")), r)
    r = MR.move(ticks, dest_root, bot, "bot", bot)
    dest = os.path.join(dest_root, "bot", "data", "ticks")
    check("d. move: ok, the old path is a link to LE_STORAGE\\bot\\data\\ticks, same files, the old copy gone",
          r["ok"] and r["moved"] > 0 and MR.is_link(ticks) and tree_digest(ticks) == before and tree_digest(dest) == before
          and not os.path.exists(ticks + MR.OLD_SUFFIX), r)
    check("d. the state files beside it untouched", os.path.isfile(os.path.join(bot, "data", "live_state.json")) and not MR.is_link(os.path.join(bot, "data")))
    r2 = MR.move(ticks, dest_root, bot, "bot", bot)
    check("d. moving it again: refused 'already moved' (no junction loop)", not r2["ok"] and "already moved" in r2["say"], r2)
    w(os.path.join(ticks, "new.parquet"))
    check("d. the bot writes through the junction to the other disk", os.path.isfile(os.path.join(dest, "new.parquet")))

    depth = os.path.join(bot, "data", "depth")
    db = tree_digest(depth)
    check("d. a target inside the folder itself is refused (loop)", not MR.move(depth, os.path.join(depth, "LE_STORAGE"), bot, "bot", bot)["ok"])
    check("d. a target not named LE_STORAGE is refused", not MR.move(depth, os.path.join(tmp, "D", "Stuff"), bot, "bot", bot)["ok"])

    def fail_at(stage_name, **kw):
        def st(s):
            if s == stage_name:
                raise OSError("test: " + s)
        return MR.move(depth, dest_root, bot, "bot", bot, stage=st, **kw)

    for s in ("copy", "rename", "link", "check"):
        r = fail_at(s)
        check(f"d. failure at '{s}': not ok, rolled back, the original tree exactly as before, no copy left",
              not r["ok"] and r.get("rolled_back") and not MR.is_link(depth) and tree_digest(depth) == db
              and not os.path.exists(os.path.join(dest_root, "bot", "data", "depth")) and not os.path.exists(depth + MR.OLD_SUFFIX), r)

    def bad_copy(a, b):
        shutil.copytree(a, b)
        os.remove(os.path.join(b, sorted(os.listdir(b))[0]))
    r = MR.move(depth, dest_root, bot, "bot", bot, copy_fn=bad_copy)
    check("d. a short copy (a file missing): rolled back, the copy deleted", not r["ok"] and "differs" in r["say"] and tree_digest(depth) == db
          and not os.path.exists(os.path.join(dest_root, "bot", "data", "depth")), r)

    def wrong_link(link, target):
        os.makedirs(os.path.join(tmp, "wrong"), exist_ok=True)
        os.symlink(os.path.join(tmp, "wrong"), link)
    r = MR.move(depth, dest_root, bot, "bot", bot, link_fn=wrong_link)
    check("d. a junction pointing elsewhere: removed, the original back", not r["ok"] and tree_digest(depth) == db and not MR.is_link(depth), r)

    def boom_link(link, target):
        raise OSError("mklink /J failed")
    r = MR.move(depth, dest_root, bot, "bot", bot, link_fn=boom_link)
    check("d. mklink fails: the original back under its name", not r["ok"] and tree_digest(depth) == db and "back as it was" in r["say"], r)
    def racer(link, target):           # the bot makes the folder again in the moment between rename and junction
        os.makedirs(link)
        w(os.path.join(link, "late.bin"))
        raise OSError("mklink /J failed: the path exists")
    r = MR.move(depth, dest_root, bot, "bot", bot, link_fn=racer)
    aside = [n for n in os.listdir(os.path.dirname(depth)) if n.startswith("depth.le_new-")]
    check("d. a folder re-made mid-move: the original back, the new file kept aside (never lost)",
          not r["ok"] and tree_digest(depth) == db and len(aside) == 1 and "kept in" in r["say"]
          and os.path.isfile(os.path.join(os.path.dirname(depth), aside[0], "late.bin")), r)
    shutil.rmtree(os.path.join(os.path.dirname(depth), aside[0]), ignore_errors=True)
    real_et = MR._et_all
    MR._et_all = lambda now: [dt.datetime(2026, 7, 1, 1, 30), dt.datetime(2026, 7, 1, 2, 30)]   # no tz database: EST and EDT
    check("d. no tz database: EST 01:30 but EDT 02:30 -> still the session (never an hour short)", MR.in_session(0))
    MR._et_all = real_et
    r = MR.move(depth, dest_root, bot, "bot", bot, free_fn=lambda p: 1 * GB)
    check("d. too little room on the other disk: refused before any copy", not r["ok"] and "too little" in r["say"] and tree_digest(depth) == db, r)
    os.makedirs(depth + MR.OLD_SUFFIX)
    r = MR.move(depth, dest_root, bot, "bot", bot)
    check("d. a leftover .le_old from an earlier try: refused, nothing touched", not r["ok"] and "earlier try" in r["say"] and tree_digest(depth) == db, r)
    os.rmdir(depth + MR.OLD_SUFFIX)
    r = MR.move(os.path.join(nt, "db"), dest_root, bot, "nt", nt)
    check("d. NinjaTrader's db (the sqlite) is refused by move() itself", not r["ok"] and os.path.isfile(os.path.join(nt, "db", "NinjaTrader.sqlite")), r)
    steps = MR.plan_steps(depth, os.path.join(dest_root, "bot", "data", "depth"))
    check("d. the plan: copy, check, rename, junction, check, delete in that order",
          [s.split()[0] for s in steps] == ["copy", "check", "rename", "junction", "check", "copy"] and "delete" in steps[-1], steps)


# ---------------------------------------------------------------------------------------------------------- e
def part_e(tmp):
    bot, nt = world(tmp)
    ticks = os.path.join(bot, "data", "ticks")
    before = tree_digest(ticks)
    old_facts, old_sess = MR.live_facts, MR.in_session
    import io
    import contextlib
    try:
        MR.live_facts = lambda b, h=False: {"bot_running": False, "flat_why": None, "nt_running": False}
        MR.in_session = lambda now: True
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = MR.main(["move", "--bot", bot, "--nt", nt, "--src", ticks, "--dest-root", os.path.join(tmp, "D", "LE_STORAGE")])
        out = json.loads(buf.getvalue())
        check("e. CLI move during the trading day: refused, nothing moved", rc == 1 and "trading day" in out["say"] and tree_digest(ticks) == before
              and not MR.is_link(ticks), out)
        MR.in_session = lambda now: False
        MR.live_facts = lambda b, h=False: {"bot_running": True, "flat_why": None, "nt_running": False}
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = MR.main(["move", "--bot", bot, "--nt", nt, "--src", ticks, "--dest-root", os.path.join(tmp, "D", "LE_STORAGE")])
        check("e. CLI move of ticks with the bot running: refused", rc == 1 and "stop the bot" in buf.getvalue() and not MR.is_link(ticks))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = MR.main(["move", "--bot", bot, "--nt", nt, "--src", os.path.join(bot, "data"), "--dest-root", os.path.join(tmp, "D", "LE_STORAGE")])
        check("e. CLI move of data/ itself: refused (not on the list)", rc == 1 and "not on the movable list" in buf.getvalue())
        MR.live_facts = lambda b, h=False: {"bot_running": False, "flat_why": None, "nt_running": True}
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = MR.main(["move", "--bot", bot, "--nt", nt, "--src", os.path.join(nt, "db", "tick"), "--dest-root", os.path.join(tmp, "D", "LE_STORAGE")])
        check("e. CLI move of NinjaTrader's db\\tick with NinjaTrader open: refused", rc == 1 and "close NinjaTrader" in buf.getvalue())
    finally:
        MR.live_facts, MR.in_session = old_facts, old_sess
    items = MR.candidates(bot, nt, min_bytes=0)
    txt = MR.plan_text({"letter": "D:", "label": "DATA", "free": 800 * GB}, items, {"bot_stopped": "stop the bot first", "bot_flat": None, "nt_closed": None})
    check("e. plan text: the other disk, 'wait' with the reason for bot_stopped folders, 'move' for the rest, a total",
          "D:\\LE_STORAGE" in txt[0] and any(ln.strip().startswith("wait") and "stop the bot" in ln for ln in txt)
          and any(ln.strip().startswith("move") for ln in txt) and txt[-1].startswith("Could move now"), txt)
    check("e. plan text without another disk says so", "No other disk" in MR.plan_text(None, [], {})[0])
    users = os.path.join(tmp, "drv", "Users", "me", "Videos")
    w(os.path.join(users, "big.mp4"), b"v" * 50000)
    w(os.path.join(tmp, "drv", "Program Files", "App", "a.dll"), b"a" * 100)
    rows = MR.biggest(os.path.join(tmp, "drv"), top=15, budget_s=10)
    check("e. biggest: Users\\<you>\\Videos listed first as 'yours' (never touched), read only", rows and rows[0][0] == users and rows[0][2] == "yours"
          and os.path.isfile(os.path.join(users, "big.mp4")), rows)


# ---------------------------------------------------------------------------------------------------------- f
def part_f():
    ps = open(os.path.join(ROOT, "scripts", "make_room.ps1"), encoding="utf-8").read()
    lines = ps.splitlines()
    check("f. make_room.ps1 is ASCII", all(ord(c) < 128 for c in ps))
    try:
        sys.path.insert(0, os.path.join(ROOT, "tests", "win_harness"))
        import ps_struct
        probs = ps_struct.check_script(ps)
    except Exception as e:
        probs = [f"ps_struct: {e}"]
    check("f. make_room.ps1 reads as Windows PowerShell 5.1 (brackets, strings, no 7-only operator)", not probs, probs)
    rm = [ln.strip() for ln in lines if re.search(r"\bRemove-Item\b|\bdel\b|\brd\b|rmdir|\bmklink\b|Format-|Clear-Disk|cipher", ln, re.I)
          and not ln.strip().startswith("#") and "Remove-Item -LiteralPath $DrivesJson" not in ln and "Remove-Item -Path Env:\\LE_TANSWER".replace("TANSWER", "T_ANSWER") not in ln]
    check("f. the .ps1 deletes nothing but its own temp drives file; no junction / rmdir in the .ps1 (tools/make_room.py does it, with rollback)",
          not rm, rm)
    risky = [(i, ln) for i, ln in enumerate(lines) if re.search(r"powercfg\.exe /h off|dism\.exe /Online|gc --prune=now --quiet|-File \$Clean -Yes|Run-Py @\('move'", ln)
             and "--dry-run" not in ln and not ln.lstrip().startswith("#")]
    bad = []
    for i, ln in risky:
        back = "\n".join(lines[max(0, i - 6): i + 1])
        if "Ask-YN" not in back:
            bad.append(ln.strip())
    check("f. every changing step (clean, move, hibernation, DISM, git gc) sits right behind Ask-YN (auto yes by default, a question with -Ask)", len(risky) == 6 and not bad, (len(risky), bad))
    dr = [ln.strip() for i, ln in risky if "$DryRun" not in "\n".join(lines[max(0, i - 10): i + 1])]
    check("f. ... and behind the -DryRun branch (a dry run never reaches them)", not dr, dr)
    check("f. param -DryRun and -Ask; the ending line 'Freed ... moved ...'; the log logs\\make_room-*.txt",
          "[switch]$DryRun" in ps and "[switch]$Ask" in ps and '"Freed "' in ps and "moved " in ps and '"make_room-"' in ps)
    check("f. the closing hint: GB skipped only because NinjaTrader / the bot ran -> ONE line 'For about N GB more: after 5 PM ...'",
          "$script:Later += [int64]$it.bytes" in ps and "For about " in ps and "after 5 PM, close NinjaTrader and stop the bot" in ps
          and "then START the bot" in ps)
    check("f. no questions by default: Ask-YN answers yes unless -Ask", "if (-not $Ask) { return $true }" in ps)
    check("f. ONE Windows Yes at the start (RunAs of itself with -Elevated, never during -DryRun); No = the rest still runs",
          ps.count("-Verb RunAs") == 1 and "'-Elevated'" in ps and "-not $DryRun -and -not $Elevated" in ps and "You clicked No" in ps)
    check("f. hibernation and DISM run only as administrator (no second Windows prompt)", ps.count("elseif (-not (Test-Admin))") == 2)
    check("f. the cleaner's answer hook is set only around its call and removed after",
          "$env:LE_T_ANSWER = 'y'" in ps and "Remove-Item -Path Env:\\LE_T_ANSWER" in ps)
    check("f. a laptop on battery keeps hibernation (Win32_Battery status 1 = discharging)", "Win32_Battery" in ps and "$onBattery" in ps)
    check("f. git gc only when no git process runs", "Get-Process -Name 'git'" in ps)
    check("f. the moves pass the .ps1's own bot-running check to the guard", "'--bot-running', $br" in ps)
    bat = open(os.path.join(ROOT, "tools", "bat", "MAKE_ROOM.bat"), "rb").read()
    check("f. MAKE_ROOM.bat: CRLF, ASCII, the LE_HOME header, runs scripts\\make_room.ps1 with %* and pauses",
          b"\n" not in bat.replace(b"\r\n", b"") and all(c < 128 for c in bat) and b'set "LE_HOME=%~dp0"' in bat
          and b'-File "%LE_HOME%scripts\\make_room.ps1" %* & echo. & pause' in bat)
    from engine import trade_home as th
    check("f. TRADE HOME 15 and D = MAKE ROOM, in the menu text too", th.ACTIONS.get("15", ("", ""))[1] == "tools/bat/MAKE_ROOM.bat"
          and th.ACTIONS.get("d", ("", ""))[1] == "tools/bat/MAKE_ROOM.bat"
          and any(ln.strip().startswith("15  Make room") for ln in th.MENU) and any(ln.strip().startswith("d  DISK FULL") for ln in th.MENU))
    doc = open(os.path.join(ROOT, "docs", "PC_PERFORMANCE.md"), encoding="utf-8").read()
    check("f. docs/PC_PERFORMANCE.md has the Make LOTS of room section", "Make LOTS of room" in doc and "MAKE_ROOM.bat" in doc)


def main() -> int:
    part_a()
    part_b()
    for fn in (part_c, part_d, part_e):
        tmp = tempfile.mkdtemp(prefix="mkroom_")
        try:
            fn(tmp)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    part_f()
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


def test_make_room():
    assert main() == 0


if __name__ == "__main__":
    sys.exit(main())
