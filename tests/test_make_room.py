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

    try:
        def ki(st):
            if st == "link":
                raise KeyboardInterrupt
        MR.move(depth, dest_root, bot, "bot", bot, stage=ki)
        check("d. a Ctrl+C mid-move goes on up", False)
    except KeyboardInterrupt:
        check("d. a Ctrl+C / SystemExit mid-move: rolled back first (the original back, no copy), then goes on up",
              not MR.is_link(depth) and tree_digest(depth) == db and not os.path.exists(depth + MR.OLD_SUFFIX)
              and not os.path.exists(os.path.join(dest_root, "bot", "data", "depth")))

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
          and "then ask Claude to bring the bot back" in ps)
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


# ---------------------------------------------------------------------------------------------------------- g (day-autoroom)
def part_g(tmp):
    """The hands-free run (tools/make_room.auto + engine/self_heal.fix_room): window, flat, what moves with the bot running,
    budget, git, the lock, the self-heal hook (start once a day, collect, sh line, ONE alert)."""
    from engine import self_heal as SH
    W = MR.auto_window
    check("g. window: weekday 16:30 / 01:50 / 10:00 no; 17:05 / 23:00 / 01:49 yes; Saturday and Sunday any time",
          not W(et(2026, 12, 2, 16, 30)) and not W(et(2026, 12, 3, 1, 50)) and not W(et(2026, 12, 2, 10, 0)) and W(et(2026, 12, 2, 17, 5))
          and W(et(2026, 12, 2, 23, 0)) and W(et(2026, 12, 3, 1, 49)) and W(et(2026, 12, 5, 10, 0)) and W(et(2026, 12, 6, 15, 0)))
    real = MR._et_all
    MR._et_all = lambda now: [dt.datetime(2026, 7, 1, 17, 30), dt.datetime(2026, 7, 1, 16, 30)]      # no tz data: EST / EDT
    check("g. window without tz data: either clock inside the day = no", not W(0))
    MR._et_all = real
    D = lambda letter, bus, free=500: {"letter": letter, "label": "", "fs": "NTFS", "type": 3, "bus": bus, "size": 1000 * GB, "free": free * GB}
    check("g. hands-free drive: an unknown or USB bus never (could be a stick), SATA / NVMe yes",
          MR.pick_auto([D("E:", ""), D("F:", "USB")], "C:") is None and MR.pick_auto([D("E:", ""), D("D:", "SATA")], "C:")["letter"] == "D:")

    bot, nt = world(tmp)
    old_sub = os.path.join(bot, "logs", "2026-10")
    w(os.path.join(old_sub, "a.log"))
    os.utime(os.path.join(old_sub, "a.log"), (time_now() - 40 * 86400,) * 2)
    w(os.path.join(bot, "logs", "today", "b.log"))
    w(os.path.join(bot, "logs", "five_days", "c.log"))                    # red team: 7+ days untouched, never this month's
    os.utime(os.path.join(bot, "logs", "five_days", "c.log"), (time_now() - 5 * 86400,) * 2)
    import time as _t
    month_dir = _t.strftime("%Y-%m")
    w(os.path.join(bot, "logs", month_dir, "d.log"))
    os.utime(os.path.join(bot, "logs", month_dir, "d.log"), (time_now() - 40 * 86400,) * 2)
    w(os.path.join(bot, "logs", "self_heal", "state.json"))
    os.utime(os.path.join(bot, "logs", "self_heal", "state.json"), (time_now() - 5 * 86400,) * 2)
    w(os.path.join(bot, "logs", "connect-20260101-0000", "x.txt"))
    os.utime(os.path.join(bot, "logs", "connect-20260101-0000", "x.txt"), (time_now() - 5 * 86400,) * 2)
    dest = os.path.join(tmp, "D", "LE_STORAGE")
    state_before = tree_digest(os.path.join(bot, "data"))
    sat = et(2026, 12, 5, 11, 0)
    calls = {"clean": 0, "gc": 0}
    def cleaner():
        calls["clean"] += 1
        return [("self-heal clean", 123)]
    def gc():
        calls["gc"] += 1
    running = {"bot_running": True, "flat_why": None, "nt_running": True}
    r = MR.auto(bot, nt, now=sat, facts=running, drives=[D("D:", "SATA")], dest=dest, cleaner=cleaner, gc=gc, procs=[],
                free_fn=lambda p: 50 * GB, min_bytes=0)
    moved = sorted(os.path.relpath(os.path.realpath(os.path.join(bot, *x.split("/"))), bot) for x in ("research/runs/_cache", "backups", "logs/2026-10")
                   if MR.is_link(os.path.join(bot, *x.split("/"))))
    check("g. auto with the bot RUNNING + NinjaTrader open: moves research/runs/_cache, backups, a logs sub-folder untouched 7+ days and not this month's",
          r["ok"] and len(moved) == 3 and r["moved"] > 0 and r["to"] == "D:", (moved, r))
    check("g. ... never ticks / depth / of / NinjaTrader history (bot / NinjaTrader running): listed as 'needs a click'",
          not any(MR.is_link(p) for p in (os.path.join(bot, "data", "ticks"), os.path.join(bot, "data", "depth"), os.path.join(nt, "db", "tick")))
          and {"bot/data/ticks", "bot/data/depth", "nt/db/tick", "nt/db/minute", "nt/backup"} <= {c[0] for c in r["click"]}
          and any("hibernation" in c[0] for c in r["click"]), r["click"])
    check("g. ... never research/runs itself (git tracks it), logs/self_heal, logs/connect-*, a logs folder touched in 7 days or named this month, data/*.json",
          not MR.is_link(os.path.join(bot, "research", "runs")) and not MR.is_link(os.path.join(bot, "logs", "self_heal"))
          and not MR.is_link(os.path.join(bot, "logs", "connect-20260101-0000")) and not MR.is_link(os.path.join(bot, "logs", "today"))
          and not MR.is_link(os.path.join(bot, "logs", "five_days")) and not MR.is_link(os.path.join(bot, "logs", month_dir))
          and tree_digest(os.path.join(bot, "data")) == state_before and os.path.isfile(os.path.join(bot, "live_model.json")))
    check("g. ... the cleans and git gc ran once", calls == {"clean": 1, "gc": 1}, calls)
    r2 = MR.auto(bot, nt, now=sat, facts=running, drives=[D("D:", "SATA")], dest=dest, cleaner=cleaner, gc=gc, procs=[], min_bytes=0)
    check("g. a second run: the moved folders are links now, skipped (no junction loop), nothing moves twice",
          r2["ok"] and r2["moved"] == 0 and len([x for x in os.listdir(os.path.join(dest, "bot")) if not x.startswith(".")]) == 3, r2)
    for when, facts, why in ((et(2026, 12, 2, 10, 0), {"bot_running": False, "flat_why": None, "nt_running": False}, "trading day"),
                             (et(2026, 12, 2, 16, 30), {"bot_running": False, "flat_why": None, "nt_running": False}, "trading day"),
                             (sat, {"bot_running": True, "flat_why": "a position is open", "nt_running": False}, "not every account is flat")):
        calls["clean"] = 0
        r3 = MR.auto(bot, nt, now=when, facts=facts, drives=[D("D:", "SATA")], dest=dest, cleaner=cleaner, gc=gc, procs=[], min_bytes=0)
        check(f"g. refused ({why}): nothing cleaned, nothing moved", not r3["ok"] and why in (r3["why"] or "") and calls["clean"] == 0, r3)
    bot2, nt2 = world(os.path.join(tmp, "w2"))
    w(os.path.join(bot2, "backups", "z.zip"))
    r4 = MR.auto(bot2, nt2, now=sat, facts=running, drives=[D("D:", "SATA")], dest=os.path.join(tmp, "D2", "LE_STORAGE"), cleaner=lambda: [],
                 gc=gc, procs=["git.exe"], min_bytes=0, budget_s=-1)
    check("g. the time budget spent: no move starts ('the rest tomorrow'); git busy: gc skipped",
          r4["moved"] == 0 and any("budget" in d[0] for d in r4["done"]) and any("git is busy" in d[0] for d in r4["done"])
          and not MR.is_link(os.path.join(bot2, "backups")), r4["done"])
    r5 = MR.auto(bot2, nt2, now=sat, facts=running, drives=[D("E:", "USB")], dest=None, cleaner=lambda: [], gc=gc, procs=[], min_bytes=0)
    check("g. only a USB disk: no move at all, said in 'needs a click'", r5["moved"] == 0 and any("no other disk" in c[0] for c in r5["click"]), r5["click"])
    lk = os.path.join(tmp, "lk", "room.json.lock")
    check("g. one run at a time: the lock is taken once", MR.take_lock(lk) and not MR.take_lock(lk))
    os.utime(lk, (time_now() - 2 * 3600,) * 2)
    check("g. a crashed run's lock (2 h old) is replaced", MR.take_lock(lk))
    # the manual MAKE ROOM never moves while the hands-free one runs
    os.makedirs(os.path.join(bot2, "logs", "self_heal"), exist_ok=True)
    open(os.path.join(bot2, "logs", "self_heal", "room.json.lock"), "w").write("1")
    import io, contextlib
    old_facts, old_sess = MR.live_facts, MR.in_session
    MR.live_facts = lambda b, h=False: {"bot_running": False, "flat_why": None, "nt_running": False}
    MR.in_session = lambda now: False
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = MR.main(["move", "--bot", bot2, "--nt", nt2, "--src", os.path.join(bot2, "data", "ticks"), "--dest-root", os.path.join(tmp, "D3", "LE_STORAGE")])
    MR.live_facts, MR.in_session = old_facts, old_sess
    check("g. the manual move refuses while the automatic run holds the lock", rc == 1 and "automatic MAKE ROOM is running" in buf.getvalue()
          and not MR.is_link(os.path.join(bot2, "data", "ticks")), buf.getvalue())

    # ---- the self-heal hook
    hb = os.path.join(tmp, "hb")
    os.makedirs(os.path.join(hb, "logs", "self_heal"))
    started = []
    mk = lambda now, flat=None, apply=True: SH.Ctx(root=hb, now=now, apply=apply, flat=lambda: flat, spawn=lambda cmd: started.append(cmd) or True,
                                                   is_windows=False, nt=None, temp=os.path.join(tmp, 'temp'), total=lambda: 500 * GB, git=lambda *a, **k: (0, ""), procs=[])
    st = {}
    sat_eve = et(2026, 12, 5, 18, 0)
    it = SH.fix_room(mk(sat_eve), st, free=5.0)
    check("g. hook: disk low (5 GB), Saturday, flat: starts ONE detached run (make_room.py auto)",
          len(started) == 1 and "auto" in started[0] and any("started" in i["text"] for i in it), it)
    SH.fix_room(mk(sat_eve + 3600), st, free=5.0)
    check("g. hook: never twice the same day", len(started) == 1)
    st2 = {}
    SH.fix_room(mk(et(2026, 12, 2, 10, 0)), st2, free=5.0)
    SH.fix_room(mk(et(2026, 12, 2, 16, 30)), st2, free=5.0)
    check("g. hook: never 01:50-17:05 on a weekday", len(started) == 1)
    SH.fix_room(mk(et(2026, 12, 3, 1, 35)), {}, free=5.0)
    r6 = MR.auto(bot2, nt2, now=et(2026, 12, 3, 1, 35), facts=running, drives=[D("D:", "SATA")], dest=os.path.join(tmp, "D4", "LE_STORAGE"),
                 cleaner=lambda: [], gc=gc, procs=[], min_bytes=0)
    check("g. 01:35 ET on a weekday (a run would reach 01:50): not started, and auto() itself refuses", len(started) == 1 and not r6["ok"]
          and "too close" in (r6["why"] or ""), r6)
    SH.fix_room(mk(sat_eve), {}, free=40.0)
    check("g. hook: 40 GB free of 500 (8 %): runs (under 10 %)", len(started) == 2)
    SH.fix_room(mk(sat_eve), {}, free=80.0)
    check("g. hook: 80 GB free of 500: nothing to do", len(started) == 2)
    it = SH.fix_room(mk(sat_eve, flat="ATLAS has a position open"), {}, free=5.0)
    check("g. hook: a trade open on any account: waits", len(started) == 2 and any("waits" in i["text"] for i in it), it)
    it = SH.fix_room(mk(sat_eve, apply=False), {}, free=5.0)
    check("g. hook dry run: 'would start', nothing started", len(started) == 2 and any(i["status"] == "would" for i in it), it)
    open(os.path.join(hb, "logs", "self_heal", "room.json.lock"), "w").write("1")
    it = SH.fix_room(mk(sat_eve), {}, free=5.0)
    check("g. hook: a run already going (fresh lock): not started again", len(started) == 2 and any("running" in i["text"] for i in it), it)
    os.remove(os.path.join(hb, "logs", "self_heal", "room.json.lock"))
    # the result: collect, sh line, ONE good-news line a day
    res = {"t0": int(sat_eve), "t_end": int(sat_eve) + 900, "ok": True, "why": None, "free_before": 3 * GB, "free_after": int(10.4 * GB),
           "moved": int(6.1 * GB), "to": "D:", "done": [], "click": [["bot/data/ticks", 30 * GB], ["hibernation off", None]]}
    json.dump(res, open(os.path.join(hb, "logs", "self_heal", "room.json"), "w"))
    pushes, boards = [], []
    c = mk(sat_eve + 3600)
    c.flat = lambda: None
    r = SH.heal(c, board=lambda *a: boards.append(a) or True, push=lambda m: pushes.append(m) or True, disk_free=10.4)
    good = [m for m in pushes if m["key"] == "heal:room_good"]
    check("g. heal: the result read: 'PC freed 7.4 GB by itself (moved 6.1 GB to D:)', ONE normal-priority push",
          len(good) == 1 and good[0]["body"].startswith("PC freed 7.4 GB by itself (moved 6.1 GB to D:)") and good[0]["priority"] in ("default", "low"), pushes)
    tn = SH.read_tiny(hb, sat_eve + 3600)
    check("g. the sh line: free before -> after + moved, the rm field", tn and tn.get("rm") == [3.0, 10.4, 6.1, "D:"]
          and "auto room 3.0->10.4 GB free, moved 6.1 GB to D:" in tn["line"], tn)
    pushes.clear()
    SH.heal(mk(sat_eve + 7200), board=lambda *a: True, push=lambda m: pushes.append(m) or True, disk_free=10.4)
    check("g. the same result is not announced twice", not pushes, pushes)
    res2 = dict(res, t_end=int(sat_eve) + 90000, free_before=int(1.0 * GB), free_after=int(1.5 * GB), moved=0, click=[["bot/data/ticks", 30 * GB]])
    json.dump(res2, open(os.path.join(hb, "logs", "self_heal", "room.json"), "w"))
    pushes.clear()
    st = json.load(open(os.path.join(hb, "logs", "self_heal", "state.json")))
    st["room_day"] = _day(sat_eve + 90000 + 3600)
    st["clean_t"] = int(sat_eve + 90000)
    json.dump(st, open(os.path.join(hb, "logs", "self_heal", "state.json"), "w"))
    r = SH.heal(mk(sat_eve + 90000 + 3600), board=lambda *a: True, push=lambda m: pushes.append(m) or True, disk_free=1.5)
    disk_needs = [i for i in r["need"] if i["key"] == "disk"]
    check("g. under 2 GB after it and could not fix: ONE disk alert (its own, naming the click), no good-news line",
          len(disk_needs) == 1 and "TRADE HOME d" in disk_needs[0]["step"] and len([m for m in pushes if m["key"] == "heal:disk"]) == 1
          and not [m for m in pushes if m["key"] == "heal:room_good"], (r["need"], pushes))


# ---------------------------------------------------------------------------------------------------------- h (undo a tracked link)
def part_h(tmp):
    """research/runs moved by the old MAKE ROOM (a link over git-tracked files): found, put back, checked, rolled back on error;
    the self-heal hook (outside trading, flat) and its sh line."""
    from engine import self_heal as SH
    bot, nt = world(tmp)
    store = os.path.join(tmp, "D", "LE_STORAGE")

    def old_move(rel):                         # what the old code did: copy to LE_STORAGE, junction (a symlink here) at the old path
        src = os.path.join(bot, *rel.split("/"))
        dst = os.path.join(store, "bot", *rel.split("/"))
        shutil.copytree(src, dst)
        shutil.rmtree(src)
        os.symlink(dst, src, target_is_directory=True)
        return src, dst
    runs = os.path.join(bot, "research", "runs")
    before = tree_digest(runs)
    old_move("research/runs")
    old_move("data/ticks")                     # an untracked moved folder: fine where it is
    found = MR.find_tracked_links(bot)
    check("h. finds the link over git-tracked files (research/runs), not the untracked data/ticks link", found == ["research/runs"], found)
    for st in ("copy", "unlink", "rename", "check"):
        def boom(s, st=st):
            if s == st:
                raise OSError("test: " + s)
        r = MR.unmove(runs, stage=boom)
        check(f"h. failure at '{st}': the link is back exactly as it was, no half copy", not r["ok"] and MR.is_link(runs)
              and tree_digest(runs) == before and not os.path.exists(runs + ".le_back") and "back as it was" in r["say"], r)
    r = MR.unmove(runs, free_fn=lambda p: 1)
    check("h. too little room on the bot's drive: left as a link, said", not r["ok"] and "too little room" in r["say"] and MR.is_link(runs), r)
    # the self-heal hook: it never copies in-process; it starts the idle child (--mode repair) when it may, and reads its result
    started = []
    mk = lambda now, flat=None, apply=True: SH.Ctx(root=bot, now=now, apply=apply, flat=lambda: flat, is_windows=False, nt=None,
                                                   temp=os.path.join(tmp, 'temp'), spawn=lambda cmd: started.append(cmd) or True,
                                                   git=lambda *a, **k: (0, ""), procs=[], ping=lambda: True)
    for when, label in ((et(2026, 12, 8, 10, 0), "10:00"), (et(2026, 12, 8, 16, 30), "16:30"), (et(2026, 12, 8, 1, 45), "01:45 (a run would reach 02:00)")):
        r = SH.run(mk(when), {}, only=["tracked_link"])
        check(f"h. hook Tuesday {label} ET: nothing started, only reported", not started and MR.is_link(runs)
              and any("after 17:05" in i["text"] for i in r["items"]), r["items"])
    r = SH.run(mk(et(2026, 12, 8, 18, 0), flat="a position is open"), {}, only=["tracked_link"])
    check("h. hook with a trade open: waits", not started and any("once flat" in i["text"] for i in r["items"]), r["items"])
    r = SH.run(mk(et(2026, 12, 8, 18, 0), apply=False), {}, only=["tracked_link"])
    check("h. hook dry run: would, nothing started", not started and any(i["status"] == "would" for i in r["items"]), r["items"])
    st = {}
    r = SH.run(mk(et(2026, 12, 8, 18, 0)), st, only=["tracked_link"])
    check("h. hook Tuesday 18:00 ET, flat: starts the idle child in repair mode (no copy in the hourly run itself)",
          len(started) == 1 and "--mode" in started[0] and "repair" in started[0] and MR.is_link(runs), (started, r["items"]))
    SH.run(mk(et(2026, 12, 8, 18, 30)), st, only=["tracked_link"])
    check("h. hook: at most once an hour", len(started) == 1)
    # the child itself (what `make_room.py auto --mode repair` runs)
    flat = {"bot_running": True, "flat_why": None, "nt_running": True}
    cleaned = []
    rr = MR.auto(bot, nt, now=et(2026, 12, 8, 18, 0), facts=flat, drives=[], cleaner=lambda: cleaned.append(1) or [("x", 1)],
                 gc=lambda: cleaned.append(2), procs=[], mode="repair")
    check("h. the repair child: ok, mode repair, no clean / move / git gc", rr["ok"] and rr["mode"] == "repair" and not cleaned and rr["moved"] == 0, rr)
    bot_r = rr
    import subprocess as _sp
    gs = _sp.run(["git", "-C", bot, "status", "--porcelain", "--", "research/runs"], capture_output=True, text=True).stdout
    check("h. ... it put research/runs back before anything else; git sees real files again (nothing deleted / type-changed)",
          not MR.is_link(runs) and tree_digest(runs) == before and not os.path.exists(os.path.join(store, "bot", "research", "runs"))
          and MR.is_link(os.path.join(bot, "data", "ticks")) and bot_r["tl"] and bot_r["tl"][0][:2] == ["research/runs", True]
          and not any(ln[:2].strip() in ("D", "T", "AD", "AT") for ln in gs.splitlines()) and "out.csv" in gs, (bot_r["tl"], gs))
    os.makedirs(os.path.join(bot, "logs", "self_heal"), exist_ok=True)
    json.dump(dict(bot_r, t_end=int(et(2026, 12, 8, 18, 20))), open(os.path.join(bot, "logs", "self_heal", "room.json"), "w"))
    st2 = {}
    r = SH.run(mk(et(2026, 12, 8, 19, 0)), st2, only=["room"], disk_free=50.0)
    tn = SH.tiny(dict(st2, t=et(2026, 12, 8, 19, 0)), et(2026, 12, 8, 19, 5))
    check("h. the next hourly run reads it: 'put the real research/runs back' fixed; the sh line 'put research/runs back', field tl",
          any(i["status"] == "fixed" and "research/runs" in i["text"] for i in r["items"]) and tn.get("tl") == "research/runs"
          and "put research/runs back" in tn["line"], (r["items"], tn))
    check("h. nothing left to find afterwards", MR.find_tracked_links(bot) == [])
    r = MR.unmove(os.path.join(bot, "data", "ticks"), deadline=time_now() - 1)
    check("h. unmove past its deadline: rolled back, the link as it was (red team: never a long copy into the session)",
          not r["ok"] and MR.is_link(os.path.join(bot, "data", "ticks")) and not os.path.exists(os.path.join(bot, "data", "ticks.le_back")), r)

    # a link whose disk is gone
    gone_dst = os.path.join(tmp, "gone", "LE_STORAGE", "x")
    os.makedirs(gone_dst)
    lk = os.path.join(bot, "research", "lnk")
    os.symlink(gone_dst, lk, target_is_directory=True)
    shutil.rmtree(os.path.join(tmp, "gone"))
    r = MR.unmove(lk)
    check("h. the other disk gone (the link points nowhere): refused, said plainly", not r["ok"] and "missing" in r["say"], r)


# ---------------------------------------------------------------------------------------------------------- i (killed runs, a missing disk)
def part_i(tmp):
    """Red team 2026-12-02: a move / put-back killed between its steps is put right at the next run (never the only copy deleted);
    a junction whose disk is gone is a NEEDS YOU item."""
    from engine import self_heal as SH
    bot, nt = world(tmp)
    store = os.path.join(tmp, "D", "LE_STORAGE")
    ticks, depth, ofc = (os.path.join(bot, "data", x) for x in ("ticks", "depth", "of_conf"))
    tb, db_ = tree_digest(ticks), tree_digest(depth)
    # 1. killed between rename(src -> .le_old) and the junction: src missing, src.le_old there (+ a full copy in LE_STORAGE)
    shutil.copytree(ticks, os.path.join(store, "bot", "data", "ticks"))
    os.rename(ticks, ticks + MR.OLD_SUFFIX)
    # 2. a finished move whose old copy could not be deleted: depth is a link, depth.le_old a duplicate
    shutil.copytree(depth, os.path.join(store, "bot", "data", "depth"))
    os.rename(depth, depth + MR.OLD_SUFFIX)
    os.symlink(os.path.join(store, "bot", "data", "depth"), depth, target_is_directory=True)
    # 3. a half copy in LE_STORAGE of a folder still in place (killed while copying)
    os.makedirs(os.path.join(store, "bot", "data", "of_conf"))                  # a real half copy: some of the original's files
    shutil.copy2(os.path.join(ofc, "x.json"), os.path.join(store, "bot", "data", "of_conf", "x.json"))
    # 4. a put-back killed while copying (the link still there) and one killed after the link was off (the copy checked)
    runs_cache = os.path.join(bot, "research", "runs", "_cache")
    shutil.copytree(runs_cache, os.path.join(store, "bot", "research", "runs", "_cache"))
    shutil.rmtree(runs_cache)
    os.symlink(os.path.join(store, "bot", "research", "runs", "_cache"), runs_cache, target_is_directory=True)
    os.makedirs(runs_cache + ".le_back")                                         # a real partial put-back: a truncated file
    with open(os.path.join(runs_cache + ".le_back", "c.pkl"), "wb") as fh:
        fh.write(b"x" * 10)
    bk = os.path.join(bot, "backups")
    bkd = tree_digest(bk)
    os.rename(bk, bk + ".le_back")
    lines = MR.recover(bot, nt, store)
    check("i. killed between rename and junction: the folder is back in place, every file", os.path.isdir(ticks) and not MR.is_link(ticks)
          and tree_digest(ticks) == tb and not os.path.exists(ticks + MR.OLD_SUFFIX), lines)
    check("i. the moved copy of that half move (the original back): deleted from LE_STORAGE",
          not os.path.exists(os.path.join(store, "bot", "data", "ticks")), lines)
    check("i. a finished move's leftover old copy: deleted, the link and its data kept", MR.is_link(depth) and tree_digest(depth) == db_
          and not os.path.exists(depth + MR.OLD_SUFFIX), lines)
    check("i. a half copy in LE_STORAGE of a folder still in place: deleted; the original untouched",
          not os.path.exists(os.path.join(store, "bot", "data", "of_conf")) and os.path.isfile(os.path.join(ofc, "x.json")), lines)
    check("i. a put-back killed while copying: its partial copy deleted, the link kept (it runs again)",
          MR.is_link(runs_cache) and not os.path.exists(runs_cache + ".le_back"), lines)
    check("i. a put-back killed after the link was off: finished (the checked copy renamed into place)",
          os.path.isdir(bk) and not MR.is_link(bk) and tree_digest(bk) == bkd and not os.path.exists(bk + ".le_back"), lines)
    check("i. LE_STORAGE folders a junction points at (or holding one) are never deleted",
          os.path.isdir(os.path.join(store, "bot", "data", "depth")) and os.path.isdir(os.path.join(store, "bot", "research", "runs", "_cache")))
    check("i. each fix is one plain line", len(lines) >= 5 and all(isinstance(x, str) and len(x) < 200 for x in lines), lines)
    check("i. a second recover finds nothing", MR.recover(bot, nt, store) == [] and MR.leftovers(bot, nt) == [])
    # 5. .le_old while the source folder is real again: both kept (never the only copy deleted)
    os.makedirs(ticks + MR.OLD_SUFFIX)
    w(os.path.join(ticks + MR.OLD_SUFFIX, "only_here.bin"))
    lines = MR.recover(bot, nt, store)
    check("i. a .le_old next to a real folder: both kept, said", os.path.isfile(os.path.join(ticks + MR.OLD_SUFFIX, "only_here.bin"))
          and any("kept" in x for x in lines), lines)
    shutil.rmtree(ticks + MR.OLD_SUFFIX)
    # 6. the auto run does the recovery first
    os.rename(ticks, ticks + MR.OLD_SUFFIX)
    r = MR.auto(bot, nt, now=et(2026, 12, 5, 11, 0), facts={"bot_running": True, "flat_why": None, "nt_running": True}, drives=[],
                cleaner=lambda: [], gc=lambda: None, procs=[], mode="repair")
    check("i. the hands-free run puts a killed move right first (a done line)", os.path.isdir(ticks) and not MR.is_link(ticks)
          and any("interrupted move" in d[0] for d in r["done"]), r["done"])
    # 7. a disk gone: the junction dangles -> NEEDS YOU, one plain step
    shutil.rmtree(os.path.join(store, "bot", "data", "depth"))
    dg = MR.dangling(bot, nt)
    check("i. a junction whose target is gone is found", [(b, rel) for b, rel, _t in dg] == [("bot", "data/depth")], dg)
    c = SH.Ctx(root=bot, now=et(2026, 12, 8, 10, 0), apply=True, flat=lambda: None, is_windows=False, nt=None, temp=os.path.join(tmp, "temp"),
               spawn=lambda cmd: True, git=lambda *a, **k: (0, ""), procs=[], ping=lambda: True)
    r = SH.run(c, {}, only=["tracked_link"])
    need = [i for i in r["need"] if i["key"] == "dangling"]
    check("i. self-heal: NEEDS YOU 'points at a disk that is not there', step: turn it on / unlock it, even during the session",
          len(need) == 1 and "not there" in need[0]["text"] and "BitLocker" in need[0]["step"], r["items"])
    check("i. ... and the sh words name it", "dangling" in SH.tiny({"need": ["dangling"], "t": 1}, 1)["line"] or
          "disk is missing" in SH.tiny({"need": ["dangling"], "t": 1}, 1)["line"])


# ---------------------------------------------------------------------------------------------------------- j (re-check: never the only copy)
def part_j(tmp):
    """Red-team re-check 2026-12-02: recover() deletes only what is PROVABLY a duplicate (every file by relative path + size);
    in doubt it keeps both and says so (a NEEDS YOU item)."""
    from engine import self_heal as SH
    bot, nt = world(tmp)
    store = os.path.join(tmp, "D", "LE_STORAGE")
    # 1. a click-move of WHOLE logs: LE_STORAGE/bot/logs/2026-10 is the ONLY copy, reached through the logs junction
    logs = os.path.join(bot, "logs")
    w(os.path.join(logs, "2026-10", "trades.csv"), b"only copy")
    r = MR.move(logs, store, bot, "bot", bot)
    check("j. setup: whole logs moved behind a junction", r["ok"] and MR.is_link(logs), r)
    lines = MR.recover(bot, nt, store)
    check("j. SERIOUS: logs\\2026-10 reached THROUGH the logs junction is never seen as a half copy: trades.csv kept",
          os.path.isfile(os.path.join(store, "bot", "logs", "2026-10", "trades.csv")) and os.path.isfile(os.path.join(logs, "2026-10", "trades.csv")),
          lines)
    # 2. killed in 'late': the .le_old holds a late file the copy lacks; the bot then adds 2 files through the junction
    ticks = os.path.join(bot, "data", "ticks")
    dst = os.path.join(store, "bot", "data", "ticks")
    shutil.copytree(ticks, dst)
    os.rename(ticks, ticks + MR.OLD_SUFFIX)
    w(os.path.join(ticks + MR.OLD_SUFFIX, "late.parquet"), b"late" * 10)          # written between the copy and the rename
    os.symlink(dst, ticks, target_is_directory=True)
    w(os.path.join(ticks, "new1.parquet"), b"n" * 500)                            # the bot writes through the junction
    w(os.path.join(ticks, "new2.parquet"), b"n" * 500)
    lines = MR.recover(bot, nt, store)
    check("j. killed in 'late': the old copy holding a file the moved folder lacks is NOT deleted (totals would say >=)",
          os.path.isfile(os.path.join(ticks + MR.OLD_SUFFIX, "late.parquet")), lines)
    check("j. ... it is said as needing a look (kept), never silently", any("kept" in x for x in lines), lines)
    # 2b. the same with nothing missing: the duplicate goes
    os.remove(os.path.join(ticks + MR.OLD_SUFFIX, "late.parquet"))
    lines = MR.recover(bot, nt, store)
    check("j. an old copy whose every file (path + size) is in the moved folder: deleted", not os.path.exists(ticks + MR.OLD_SUFFIX), lines)
    # 3. a 'half copy' in LE_STORAGE holding a file the original lacks: kept (in doubt keep both)
    of = os.path.join(bot, "data", "of_conf")
    w(os.path.join(store, "bot", "data", "of_conf", "x.json"))                     # same as the original
    w(os.path.join(store, "bot", "data", "of_conf", "extra.json"), b"e")          # not in the original
    lines = MR.recover(bot, nt, store)
    check("j. a copy in LE_STORAGE with a file the original lacks: kept, said", os.path.isfile(os.path.join(store, "bot", "data", "of_conf", "extra.json"))
          and any("kept" in x for x in lines), lines)
    os.remove(os.path.join(store, "bot", "data", "of_conf", "extra.json"))
    lines = MR.recover(bot, nt, store)
    check("j. a copy whose every file is in the original (same size): deleted", not os.path.exists(os.path.join(store, "bot", "data", "of_conf"))
          and os.path.isfile(os.path.join(of, "x.json")), lines)
    # 4. a .le_back next to its link holding a file the link's target lacks: kept
    dep = os.path.join(bot, "data", "depth")
    r = MR.move(dep, store, bot, "bot", bot)
    w(os.path.join(dep + ".le_back", "odd.bin"), b"o")
    lines = MR.recover(bot, nt, store)
    check("j. a .le_back holding a file the link's folder lacks: kept, said", os.path.isfile(os.path.join(dep + ".le_back", "odd.bin"))
          and any("kept" in x for x in lines), lines)
    # 5. the self-heal turns a 'kept' line into ONE needs-you item
    res = {"t0": 1, "t_end": int(et(2026, 12, 8, 18, 20)), "ok": True, "mode": "repair", "moved": 0, "done": [[x, None] for x in lines],
           "click": [], "tl": []}
    os.makedirs(os.path.join(bot, "logs", "self_heal"), exist_ok=True)
    json.dump(res, open(os.path.join(bot, "logs", "self_heal", "room.json"), "w"))
    c = SH.Ctx(root=bot, now=et(2026, 12, 8, 19, 0), apply=True, flat=lambda: None, is_windows=False, nt=None, temp=os.path.join(tmp, "temp"),
               spawn=lambda cmd: True, git=lambda *a, **k: (0, ""), procs=[], ping=lambda: True)
    rr = SH.run(c, {}, only=["room"], disk_free=50.0)
    nd = [i for i in rr["need"] if i["key"] == "room_kept"]
    check("j. self-heal: a kept leftover = ONE needs-you item naming it", len(nd) == 1 and "kept" in nd[0]["text"], rr["items"])


# ---------------------------------------------------------------------------------------------------------- k (re-check 2: same size / grown)
def part_k(tmp):
    """Red-team re-check 2 2026-12-02: an old copy (.le_old) goes only when every file is IDENTICAL (size + time) in the folder in
    use; move()'s 'late' step copies a same-size rewrite, and when both sides changed it keeps the old copy (never loses a line)."""
    bot, nt = world(tmp)
    store = os.path.join(tmp, "D", "LE_STORAGE")
    logs = os.path.join(bot, "data", "ticks")
    dst = os.path.join(store, "bot", "data", "ticks")

    def killed_in_late(old_txt, new_txt, new_time):
        shutil.rmtree(dst, ignore_errors=True)
        for p in (logs, logs + MR.OLD_SUFFIX):
            if MR.is_link(p):
                os.unlink(p)
            elif os.path.isdir(p):
                shutil.rmtree(p)
        os.makedirs(logs)
        w(os.path.join(logs, "journal.log"), b"a\n")
        os.utime(os.path.join(logs, "journal.log"), (1_700_000_000, 1_700_000_000))
        shutil.copytree(logs, dst)                                        # the copy (copy2: same time)
        os.rename(logs, logs + MR.OLD_SUFFIX)
        with open(os.path.join(logs + MR.OLD_SUFFIX, "journal.log"), "wb") as fh:   # a late line, then killed before 'late'
            fh.write(old_txt)
        os.symlink(dst, logs, target_is_directory=True)
        with open(os.path.join(logs, "journal.log"), "wb") as fh:                  # the bot writes through the junction
            fh.write(new_txt)
        os.utime(os.path.join(logs, "journal.log"), (new_time, new_time))
        return MR.recover(bot, nt, store)

    lines = killed_in_late(b"a\nlate\n", b"a\nbot1\nbot2\n", time_now())
    check("k. old has a late line, the bot then appended (the folder in use is BIGGER): the old copy is KEPT",
          os.path.isfile(os.path.join(logs + MR.OLD_SUFFIX, "journal.log")) and any(MR.KEPT in x for x in lines), lines)
    lines = killed_in_late(b"a\nXX\n", b"a\nYY\n", time_now())
    check("k. old rewritten, the bot rewrote to the SAME size (another time): the old copy is KEPT",
          os.path.isfile(os.path.join(logs + MR.OLD_SUFFIX, "journal.log")) and any(MR.KEPT in x for x in lines), lines)
    shutil.rmtree(logs + MR.OLD_SUFFIX)
    os.unlink(logs)
    os.makedirs(logs)
    w(os.path.join(logs, "j.log"), b"same\n")
    shutil.copytree(logs, dst + "_x")
    shutil.rmtree(dst, ignore_errors=True)
    os.rename(dst + "_x", dst)
    os.rename(logs, logs + MR.OLD_SUFFIX)
    os.symlink(dst, logs, target_is_directory=True)
    lines = MR.recover(bot, nt, store)
    check("k. every old file identical (size + time) in the folder in use: the old copy deleted", not os.path.exists(logs + MR.OLD_SUFFIX), lines)

    # move()'s 'late' step
    dep = os.path.join(bot, "data", "depth")
    jf = os.path.join(dep, "NQ_2026-12-01.csv.gz")

    def rewrite_old(stage_name):
        if stage_name == "late":                                          # after the copy: the bot rewrote the old file, same size
            with open(os.path.join(dep + MR.OLD_SUFFIX, "NQ_2026-12-01.csv.gz"), "wb") as fh:
                fh.write(b"y" * 1000)
            os.utime(os.path.join(dep + MR.OLD_SUFFIX, "NQ_2026-12-01.csv.gz"), (time_now() + 5, time_now() + 5))
    r = MR.move(dep, store, bot, "bot", bot, stage=rewrite_old)
    check("k. move: a same-size rewrite in the old folder during the move is copied over (not lost), then the old folder goes",
          r["ok"] and open(jf, "rb").read() == b"y" * 1000 and not os.path.exists(dep + MR.OLD_SUFFIX), r)
    of = os.path.join(bot, "data", "of_conf")

    def both_changed(stage_name):
        if stage_name == "late":
            with open(os.path.join(of + MR.OLD_SUFFIX, "x.json"), "wb") as fh:
                fh.write(b"old side")
            with open(os.path.join(of, "x.json"), "wb") as fh:           # through the junction: the new side changed too
                fh.write(b"new side!")
    r = MR.move(of, store, bot, "bot", bot, stage=both_changed)
    check("k. move: a file changed on BOTH sides: the old folder is kept (KEPT), the new side untouched",
          r["ok"] and os.path.isfile(os.path.join(of + MR.OLD_SUFFIX, "x.json")) and open(os.path.join(of, "x.json"), "rb").read() == b"new side!"
          and MR.KEPT in r["say"], r)


def time_now():
    import time as _t
    return _t.time()


def _day(t):
    return dt.datetime.fromtimestamp(t, __import__("zoneinfo").ZoneInfo("America/New_York")).strftime("%Y-%m-%d")


def main() -> int:
    part_a()
    part_b()
    for fn in (part_c, part_d, part_e, part_g, part_h, part_i, part_j, part_k):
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
