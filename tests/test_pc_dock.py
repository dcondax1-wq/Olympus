"""PC data dock (wave-datadock 2026-12-02, engine/pc_dock.py + tools/pc_data.py). Offline: a temp PC folder with fake state
files / logs / a NinjaTrader log, the "backup repo" is a local bare repo (real git, no network). The sanitizer is checked hard:
no MFFU-style id, known account name, e-mail, user folder or computer name survives in anything that would be pushed.

  python -X utf8 -m tests.test_pc_dock        # ~5 s
"""
from __future__ import annotations

import datetime as dt
import gzip
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import pc_dock as D  # noqa: E402
from tools import pc_data as R  # noqa: E402

ET = ZoneInfo("America/New_York")
RES = []
DAY = "2026-12-02"
LIT, ATL, X25, RPD = "MFFUEVSTD50K000071234", "MFFUSFBLD25K000085555", "MFFUEVBLD25K000096666", "MFFUEVRPD25K000037777"
SECRET_ENV = {"USERNAME": "OwnerPerson", "COMPUTERNAME": "SURFACE-DRAWER7"}


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:500]}"))


def ts(day, hh, mm=0):
    return int(dt.datetime.combine(dt.date.fromisoformat(day), dt.time(hh, mm), ET).timestamp())


def git(*a, cwd=None):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})


def wj(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)


def make_pc(tmp) -> tuple:
    root = os.path.join(tmp, "pc")
    data, logs = os.path.join(root, "data"), os.path.join(root, "logs")
    t_in = ts(DAY, 2, 30)
    wj(os.path.join(data, "live_state.json"), {
        "nt_account": LIT, "adapter": "ninjatrader", "saved_at": t_in,
        "ledger": [{"t": t_in, "entry_t": t_in, "side": "buy", "entry": 21000.25, "stop": 20990.0, "target": 21082.0,
                    "reason": "LIT", "result": {"adapter": "ninjatrader", "account": LIT}, "note": f"routed to {LIT} by OwnerPerson"}],
        "accounts": {"b25k_2": {"nt_account": X25, "ledger": [{"t": t_in, "side": "buy", "entry": 21000.5, "stop": 20990.0,
                                                                "note": f"copy to {X25}"}]}}})
    wj(os.path.join(data, "live_state_acctb.json"), {
        "nt_account": ATL, "adapter": "ninjatrader", "open_routed": {"entry_t": t_in, "side": "long", "account": ATL},
        "ledger": [{"t": t_in, "entry_t": t_in, "side": "buy", "entry": 21001.0, "stop": 20991.0, "reason": "ATLAS MACD",
                    "result": {"adapter": "ninjatrader", "account": ATL}, "balance": 50883.0}]})
    wj(os.path.join(data, "live_state_acctr.json"), {"nt_account": RPD, "adapter": "ninjatrader", "ledger": []})
    wj(os.path.join(data, "ninjatrader_state_acctb.json"), {"legs": {"LE1795000000E": {"account": ATL, "state": "FILLED"}}})
    os.makedirs(logs, exist_ok=True)
    stamp = dt.datetime.fromtimestamp(t_in, ET).strftime("%Y-%m-%d %H:%M:%S")
    with open(os.path.join(logs, "ninjatrader_oif.log"), "w", encoding="utf-8") as fh:
        fh.write(f"2026-11-28 10:00:00 ET  {LIT}  oif_le_1794000000000_1.txt  PLACE;{LIT};MNQ 12-26;BUY;1;MARKET;0;0;DAY;;LE1794000000E;;\n")
        fh.write(f"{stamp} ET  {LIT}  oif_le_{t_in}000_1.txt  PLACE;{LIT};MNQ 12-26;BUY;2;MARKET;0;0;DAY;;LE{t_in}E;;\n")
    with open(os.path.join(logs, "ninjatrader_oif_acctb.log"), "w", encoding="utf-8") as fh:
        fh.write(f"{stamp} ET  {ATL}  oif_le_acctb{t_in}000_2.txt  PLACE;{ATL};MNQ 12-26;SELL;2;STOPMARKET;0;20991;GTC;;LE{t_in}S;;\n")
        fh.write(f"{stamp} ET  {ATL}  oif_le_acctb{t_in}001_3.txt  CLOSEPOSITION;{ATL};MNQ 12-26;;;;;;;;;;\n")
    with open(os.path.join(logs, f"server-{DAY.replace('-', '')}.log"), "w", encoding="utf-8") as fh:
        fh.write("poll ok 0.2s\n" * 50)
        fh.write(f"ATLAS routed LONG to {ATL} (C:\\Users\\OwnerPerson\\Documents\\NinjaTrader 8) mail owner.person@example.com\n")
        fh.write(f"stop moved by hand on {ATL}: record left open\n")
    wj(os.path.join(logs, "exec_audit", "legs.json"), {f"LE{t_in}E": {"account": ATL, "sent_at": t_in, "fill_px": 21001.25}})
    with open(os.path.join(logs, "exec_audit", "orders.jsonl"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"id": f"LE{t_in}E", "state": "FILLED", "filled": 2, "avg": 21001.25, "seen": t_in + 2,
                             "acct": ATL}) + "\n")
    wj(os.path.join(logs, "risk", "breaker.json"), {"atlas": {"r": -1.0}, "note": f"acct {RPD}"})
    nt = os.path.join(tmp, "nt8")
    os.makedirs(os.path.join(nt, "log"), exist_ok=True)
    with open(os.path.join(nt, "log", "log.20261202.00001.txt"), "w", encoding="utf-8") as fh:
        fh.write(f"{stamp}:120|1|32|Order='LE{t_in}E/{ATL}' Name='Entry' New state='Filled' Instrument='MNQ 12-26' Action='Buy' "
                 f"Limit price=0 Stop price=0 Quantity=2 Type='Market' Filled=2 Fill price=21001.25\n")
        fh.write(f"{stamp}:121|1|32|Execution='abc123' Instrument='MNQ 12-26' Account='{ATL}' Exchange=Globex Price=21001.25 "
                 f"Quantity=2 Market position=Long\n")
        fh.write(f"{stamp}:122|1|4|Chart rendering fine\n")
        fh.write("2026-11-20 09:00:00:000|1|32|Order='old' Account='Sim101' New state='Filled'\n")
    return root, nt


def sanitizer_checks():
    lanes = {LIT: "lit", ATL: "atlas", X25: "b25k_2", RPD: "rapid"}
    s = D.Sanitizer(lanes, env=SECRET_ENV, extra_secrets=("owner.person@example.com",))
    line = s.text(f"PLACE;{LIT};MNQ 12-26;BUY;2;MARKET;0;0;DAY;;LE1795164300E;; on {ATL.lower()} and ...5555 and ...6666")
    check("text: every known account -> its lane (case-insensitive, masked last-4 too); the LE order id is kept",
          "PLACE;lit;MNQ 12-26" in line and "atlas" in line and "LE1795164300E" in line and "b25k_2" in line
          and "...5555" not in line and "MFFU" not in line, line)
    unk = s.text("route to MFFUEVRPD50K000012345 / FFN-25K-98765432 / APEXX12345678 today")
    check("text: an UNKNOWN MFFU-style / prop id -> acct_xxxx (hash), never the id", "MFFU" not in unk and "FFN" not in unk
          and "APEX" not in unk and unk.count("acct_") == 3, unk)
    num = s.text("2026-12-02 02:30:00 ET  88812345  oif_le_1_1.txt  PLACE;88812345;MNQ 12-26;BUY;1;MARKET;0;0;DAY;;LE1795164300E;; "
                 "Order='LE1795164300E/77712345' Account='77712345' Account=Sim101")
    check("text: a NUMERIC-only unknown account in the OIF column / command / NinjaTrader Account= field is hashed",
          "88812345" not in num and "77712345" not in num and "Account='acct_" in num and "Account=Sim101" in num, num)
    p = s.text(r"saved C:\Users\OwnerPerson\Documents\NinjaTrader 8\x.txt and /home/owner/x by SURFACE-DRAWER7, mail a.b@c.com")
    check("text: user folder, paths, computer name, e-mail removed", "OwnerPerson" not in p and "SURFACE-DRAWER7" not in p
          and "a.b@c.com" not in p and "/home/owner" not in p, p)
    o = s.obj({"account": ATL, "nt_account": "...7777", "balance": 50883.0, "cash": 1, "email": "x@y.z",
               "rows": [{"acct_name": X25, "why": f"held: {RPD} not flat"}], ATL: {"k": 1}, "sim": "Sim101"})
    flat = json.dumps(o)
    check("obj: account keys -> lane, balances / e-mail dropped, nested text + dict keys cleaned, Sim kept",
          o.get("account") == "atlas" and o.get("nt_account") == "rapid" and "balance" not in o and "cash" not in o
          and "email" not in o and o["rows"][0]["acct_name"] == "b25k_2" and "rapid" in o["rows"][0]["why"]
          and "atlas" in o and o.get("sim") == "Sim101" and "MFFU" not in flat, flat)
    check("leaks(): finds a raw id / name / e-mail / user folder / computer name, clean text passes",
          s.leaks(gzip.compress(LIT.encode())) and s.leaks(b"MFFUEVX50K99990000") and s.leaks(b"a@b.co")
          and s.leaks(b"C:\\Users\\Bob\\x") and s.leaks(b"on surface-drawer7") and s.leaks(b"lit atlas LE1795164300E 21001.25") == [],
          [s.leaks(b"lit atlas LE1795164300E 21001.25")])
    check("lanes from state file names", D._lane_of_stem("live_state") == "lit" and D._lane_of_stem("live_state_acctb") == "atlas"
          and D._lane_of_stem("live_state_acctr") == "rapid" and D._lane_of_stem("live_state_acctb25k_2x") == "b25k_2"
          and D._lane_of_stem("live_state_acctc") == "blitz", [D._lane_of_stem(x) for x in ("live_state_acctb25k_2x",)])


def build_checks(tmp):
    root, nt = make_pc(tmp)
    lanes = D.lane_map(root, nt)
    check("lane_map: lit / atlas / b25k_2 / rapid from the PC's own state files", lanes.get(LIT) == "lit"
          and lanes.get(ATL) == "atlas" and lanes.get(X25) == "b25k_2" and lanes.get(RPD) == "rapid", lanes)
    san = D.Sanitizer(lanes, env=SECRET_ENV)
    work = os.path.join(tmp, "work")
    now = ts(DAY, 17, 10)
    files = D.build_day(DAY, root=root, folder=nt, now=now, san=san, frames={}, work=work)
    man = json.loads(files["manifest.json"])
    names = set(files)
    check("build_day: trades / fills / orders / OIF log / NT log / server log / risk / manifest present",
          {"trades.jsonl.gz", "orders.jsonl.gz", "oif.log.gz", "nt_log.txt.gz", "server.log.gz", "risk.json.gz",
           "manifest.json"} <= names, sorted(names) + [man.get("withheld")])
    blob = b"".join(D.dp.ungz(b) for b in files.values()).decode("utf-8", "replace")
    bad = [x for x in (LIT, ATL, X25, RPD, "MFFU", "OwnerPerson", "SURFACE-DRAWER7", "gmail.com", "50883") if x.lower() in blob.lower()]
    check("NOTHING private survives in the day (no MFFU id, owner / computer name, e-mail, balance)", not bad, bad)
    oif = D.dp.ungz(files["oif.log.gz"]).decode()
    check("OIF log: only the day's lines, oldest first, every lane, accounts as lanes",
          oif.count("\n") == 3 and "2026-11-28" not in oif and "PLACE;lit;" in oif and "PLACE;atlas;" in oif
          and "CLOSEPOSITION;atlas" in oif, oif)
    ntl = D.dp.ungz(files["nt_log.txt.gz"]).decode()
    check("NinjaTrader log: the day's order + execution lines (account -> lane), no chart chatter, no older day",
          "Execution=" in ntl and "Account='atlas'" in ntl and "Chart rendering" not in ntl and "old" not in ntl, ntl)
    srv = D.dp.ungz(files["server.log.gz"]).decode()
    check("server log: risk / order lines kept, poll noise dropped", "stop moved by hand on atlas" in srv
          and "poll ok" not in srv, srv)
    rk = json.loads(D.dp.ungz(files["risk.json.gz"]))
    check("risk block: the stuck-open ATLAS record + its adapter legs are visible (the 12-02 question)",
          (rk.get("open_records_now") or {}).get("atlas", {}).get("open_routed", {}).get("account") == "atlas"
          and "acctb" in (rk.get("adapter_legs_now") or {}), rk)
    tr = D.dp.jsonl_rows(files["trades.jsonl.gz"])
    check("trades: the day's ledger rows of lit, b25k_2 and atlas, no balances", len(tr) >= 3 and all("balance" not in r for r in tr)
          and {"atlas", "lit"} <= {str((r.get("result") or {}).get("account")) for r in tr if r.get("result")}, tr)
    check("manifest: lanes + counts, under 5 MB", set(man["lanes"]) >= {"lit", "atlas", "b25k_2", "rapid"}
          and sum(len(b) for b in files.values()) < D.DAY_CAP and man["counts"].get("oif") == 3, man)
    # a leak the sanitizer cannot see is withheld (simulate: a sanitizer that knows no names and lets one through)
    class Leaky(D.Sanitizer):
        def text(self, s):
            return str(s)
    lk = D.build_day(DAY, root=root, folder=nt, now=now, san=Leaky(lanes, env=SECRET_ENV), frames={}, work=work)
    w = json.loads(lk["manifest.json"]).get("withheld") or {}
    check("last check: a file that still holds an id is WITHHELD, never pushed", "oif.log.gz" not in lk
          and "privacy" in str(w.get("oif.log.gz")), w)
    # size cap: a huge server log is cut to the newest lines under the file cap
    with open(os.path.join(root, "logs", f"server-{DAY.replace('-', '')}.log"), "a", encoding="utf-8") as fh:
        for i in range(400000):
            fh.write(f"order {i} {os.urandom(12).hex()} routed\n")
    big = D.build_day(DAY, root=root, folder=nt, now=now, san=san, frames={}, work=work)
    bm = json.loads(big["manifest.json"])
    check("size cap: every file <= 1.5 MB, the day < 5 MB, the cut is in the manifest",
          all(len(b) <= D.FILE_CAP for b in big.values()) and sum(len(b) for b in big.values()) < D.DAY_CAP
          and "server.log.gz" in (bm.get("withheld") or {}), {k: len(v) for k, v in big.items()})
    return root, nt, san


def push_checks(tmp, root, nt, san):
    bare = os.path.join(tmp, "backup.git")
    git("init", "-q", "--bare", bare)
    et = subprocess.run(["git", "--git-dir", bare, "mktree"], input="", capture_output=True, text=True).stdout.strip()
    pc_c = subprocess.run(["git", "--git-dir", bare, "-c", "user.name=t", "-c", "user.email=t@t", "commit-tree", et, "-m", "pc"],
                          capture_output=True, text=True, env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                                                                "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}).stdout.strip()
    git("--git-dir", bare, "update-ref", "refs/heads/pc", pc_c)
    work = os.path.join(tmp, "work")
    days_dir = os.path.join(work, "days")
    gd = os.path.join(tmp, "scratch.git")
    now = ts(DAY, 17, 10)
    old_day = "2026-10-20"
    D.write_local(old_day, {"manifest.json": b"{}"}, days_dir)
    D.write_local(DAY, D.build_day(DAY, root=root, folder=nt, now=now, san=san, frames={}, work=work), days_dir)
    pruned = D.prune_local(days_dir, now)
    check("local copies: days older than 30 are pruned", pruned == [old_day], pruned)
    r = D.push(days_dir, bare, now=now, git_dir=gd)
    tip = git("--git-dir", bare, "rev-parse", "refs/heads/pc-data").stdout.strip()
    ls = git("--git-dir", bare, "ls-tree", "-r", "--name-only", "refs/heads/pc-data").stdout.split()
    check("push: branch pc-data = days/<day>/... + README", r.get("ok") and tip.startswith(r.get("commit") or "x")
          and f"days/{DAY}/oif.log.gz" in ls and "README.md" in ls, [r, ls])
    r2 = D.push(days_dir, bare, now=now, git_dir=gd)
    check("push again with nothing new: unchanged, no new commit", r2.get("ok") and r2.get("unchanged"), r2)
    # an old day sitting on the branch is pruned by the next push; history does not grow (one orphan commit)
    D.write_local("2026-12-01", {"manifest.json": b'{"day":"2026-12-01"}'}, days_dir)
    later = ts("2026-12-03", 17, 10)
    shutil.rmtree(os.path.join(days_dir, DAY))       # the PC lost its local copy: the branch's copy is kept
    r3 = D.push(days_dir, bare, now=later, git_dir=gd)
    ls3 = git("--git-dir", bare, "ls-tree", "-r", "--name-only", "refs/heads/pc-data").stdout.split()
    n = git("--git-dir", bare, "rev-list", "--count", "refs/heads/pc-data").stdout.strip()
    check("push: a day only on the branch is kept, a new local day added, ONE commit (no history)",
          r3.get("ok") and f"days/{DAY}/oif.log.gz" in ls3 and "days/2026-12-01/manifest.json" in ls3 and n == "1", [r3, ls3, n])
    far = ts("2027-01-10", 17, 10)
    r4 = D.push(days_dir, bare, now=far, git_dir=gd)
    ls4 = git("--git-dir", bare, "ls-tree", "-r", "--name-only", "refs/heads/pc-data").stdout.split()
    check("push: days older than 30 leave the branch", r4.get("ok") and not any(p.startswith("days/2026-12") for p in ls4)
          and DAY in str(r4.get("pruned")), [r4, ls4])
    refused = D.push(days_dir, bare, now=now, git_dir=gd, branch="pc")
    pc_tip = git("--git-dir", bare, "rev-parse", "refs/heads/pc").stdout.strip()
    check("guard: the dock refuses any branch but pc-data (pc untouched)", not refused.get("ok") and "refused" in refused["error"]
          and pc_tip == pc_c, [refused, pc_tip])
    # someone else moved pc-data: the lease fails once, re-read, pushed over the new tip
    other = os.path.join(tmp, "other.git")
    r5 = D.push(days_dir, bare, now=far, git_dir=other)
    D.write_local("2027-01-08", {"manifest.json": b'{"day":"2027-01-08"}'}, days_dir)
    r6 = D.push(days_dir, bare, now=far, git_dir=gd)
    check("push: a branch moved by another writer is re-read and pushed over (lease)", r5.get("ok") and r6.get("ok"), [r5, r6])
    return bare


def reader_checks(tmp, bare):
    # rebuild a branch with the full day for the reader
    root, nt = make_pc(os.path.join(tmp, "r"))
    san = D.Sanitizer(D.lane_map(root, nt), env=SECRET_ENV)
    work = os.path.join(tmp, "rwork")
    days_dir = os.path.join(work, "days")
    D.write_local(DAY, D.build_day(DAY, root=root, folder=nt, now=ts(DAY, 17, 10), san=san, frames={}, work=work), days_dir)
    r = D.push(days_dir, bare, now=ts(DAY, 17, 15), git_dir=os.path.join(tmp, "rscratch.git"))
    clone = os.path.join(tmp, "cloud")
    git("init", "-q", clone)
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = R.main(["--remote", bare, "--repo", clone])
    out = buf.getvalue()
    check("reader: lists the days on pc-data", r.get("ok") and rc == 0 and DAY in out, out)
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = R.main(["--remote", bare, "--repo", clone, "--day", DAY, "--no-fetch"])
    out = buf.getvalue()
    check("reader: one day = trades, orders, OIF log, NT log, risk log, open records; no ids", rc == 0 and "-- trades" in out
          and "OIF order log" in out and "NinjaTrader's own log" in out and "OPEN at pack time" in out and "MFFU" not in out
          and "PLACE;atlas;" in out, out[-1500:])
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = R.main(["--remote", bare, "--repo", clone, "--day", DAY, "--no-fetch", "--file", "oif.log.gz"])
    check("reader: --file prints one file raw", rc == 0 and "CLOSEPOSITION;atlas" in buf.getvalue(), buf.getvalue())
    out_dir = os.path.join(tmp, "x")
    with redirect_stdout(io.StringIO()):
        rc = R.main(["--remote", bare, "--repo", clone, "--day", DAY, "--no-fetch", "--out", out_dir])
    check("reader: --out extracts the day", rc == 0 and os.path.exists(os.path.join(out_dir, "oif.log.gz")), os.listdir(tmp))


def hook_checks(tmp):
    work = os.path.join(tmp, "hook")
    env = {"LE_PCDOCK": "1"}
    spawned = []

    def sp(w):
        spawned.append(w)
        return os.getpid()                       # alive: the lock holds while "the child" runs
    D.dp._write_json(os.path.join(work, "state.json"), {"done_day": "2026-12-01"})     # yesterday already sent
    snap = {"log": [{"t": ts(DAY, 2, 30), "type": "route", "text": f"ATLAS routed LONG to {ATL}"},
                    {"t": ts(DAY, 2, 31), "type": "risk", "text": "stop moved by hand"}]}
    pid = D.maybe_run(now=ts(DAY, 16, 50), env=env, work=work, spawn_fn=sp, flat_fn=lambda: None, fetch=lambda: snap)
    bl = D.dp._jl_read(os.path.join(work, "botlog", f"{DAY}.jsonl"))
    check("hook before 17:02: bot log copied, no run", pid is None and not spawned and len(bl) == 2, [pid, bl])
    D.maybe_run(now=ts(DAY, 16, 55), env=env, work=work, spawn_fn=sp, flat_fn=lambda: None, fetch=lambda: snap)
    check("bot log copy is de-duplicated", len(D.dp._jl_read(os.path.join(work, "botlog", f"{DAY}.jsonl"))) == 2)
    pid = D.maybe_run(now=ts(DAY, 17, 5), env=env, work=work, spawn_fn=sp, flat_fn=lambda: "a trade is open", fetch=lambda: {})
    st = D.dp._read_json(os.path.join(work, "state.json"), {})
    check("hook after 17:02 but NOT flat: waits (says why)", pid is None and not spawned and "open" in str(st.get("waiting")), st)
    pid = D.maybe_run(now=ts(DAY, 17, 10), env=env, work=work, spawn_fn=sp, flat_fn=lambda: None, fetch=lambda: {})
    check("hook after 17:02 and flat: starts the child once", pid == os.getpid() and len(spawned) == 1, [pid, spawned])
    pid = D.maybe_run(now=ts(DAY, 17, 15), env=env, work=work, spawn_fn=sp, flat_fn=lambda: None, fetch=lambda: {})
    check("hook: the child still running = no second start", pid is None and len(spawned) == 1, spawned)
    check("hook: LE_PCDOCK=0 = off", D.maybe_run(now=ts(DAY, 18, 0), env={"LE_PCDOCK": "0"}, work=work, spawn_fn=sp) is None)
    D.dp._write_json(os.path.join(work, "state.json"), {"done_day": DAY})
    check("due(): done for the day; Saturday catch-up = Friday; session hours never",
          not D.due(ts(DAY, 19, 0), {"done_day": DAY})[0] and D.due(ts("2026-12-05", 10, 0), {})[1] == "2026-12-04"
          and not D.due(ts("2026-12-03", 10, 0), {})[0])


def redteam_checks(tmp):
    """wave-datadock-rt 2026-12-02: (1) ATLAS's kept eval state file live_state_acctb.eval_<Name>.json made a lane FROM the
    account name ("acctbeval_mffuev...") that reached the manifest + risk.json unhashed; (2) a stuck open record must not stop
    the day being packed once CME is shut (17:30-18:00 ET); (3) LE_PR_NO_NET=1 turns the hook off like the data pipe."""
    root = os.path.join(tmp, "rt")
    ev = "MFFUEVPRO2025123456"
    wj(os.path.join(root, "data", f"live_state_acctb.eval_{ev}.json"), {"nt_account": ev, "open_routed": {"side": "long",
                                                                                                       "account": ev}})
    wj(os.path.join(root, "data", "live_state_acctb.json"), {"nt_account": ATL})
    lanes = D.lane_map(root, os.path.join(tmp, "nonexistent_nt"))
    check("rt: the ATLAS eval state file's lane is atlas_eval, never built from the account name",
          lanes.get(ev) == "atlas_eval" and lanes.get(ATL) == "atlas" and D._lane_of_stem(f"live_state_acctb.eval_{ev}") ==
          "atlas_eval", lanes)
    check("rt: a lane that looks like an id (4+ digits / prop-firm word) is hashed",
          D._safe_lane("acctbeval_mffuev2025").startswith("acct_") and D._safe_lane("b25k_2") == "b25k_2"
          and D._safe_lane("rapid2") == "rapid2")
    files = D.build_day(DAY, root=root, folder=os.path.join(tmp, "nonexistent_nt"), now=ts(DAY, 17, 40),
                        work=os.path.join(tmp, "rtw"), frames={}, extra={"not_flat_at_pack": f"open record on {ev}"})
    blob = b"".join(gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b for b in files.values()).lower()
    check("rt: no part of the eval account name in ANY packed file (manifest + risk.json included)",
          b"mffuev" not in blob and b"123456" not in blob and b"2025" not in blob, blob[:600])
    man = json.loads(files["manifest.json"])
    check("rt: the manifest says the day was packed while not flat", "not_flat_at_pack" in man, man.keys())
    s = D.Sanitizer({ATL: "atlas"}, env={})
    check("rt: a prop id glued to a word char (x_MFFU...) is caught by text() and leaks()",
          "MFFU" not in s.text("acctbeval_MFFUEVX99990000") and s.leaks(b"acctbeval_mffuevx99990000"))
    work, env, spawned = os.path.join(tmp, "rthook"), {"LE_PCDOCK": "1"}, []

    def sp(w):
        spawned.append(w)
        return os.getpid()
    D.dp._write_json(os.path.join(work, "state.json"), {"done_day": "2026-12-01"})
    stuck = lambda: "an open MNQ leg in data/ninjatrader_state_acctb.json (FILLED)"   # noqa: E731
    p1 = D.maybe_run(now=ts(DAY, 17, 20), env=env, work=work, spawn_fn=sp, flat_fn=stuck, fetch=lambda: {})
    p2 = D.maybe_run(now=ts(DAY, 17, 35), env=env, work=work, spawn_fn=sp, flat_fn=stuck, fetch=lambda: {})
    check("rt: a stuck open record waits at 17:20 but the day is packed at 17:35 (CME shut)", p1 is None and p2 == os.getpid()
          and len(spawned) == 1, [p1, p2, spawned])
    D.dp._write_json(os.path.join(work, "state.json"), {"done_day": "2026-12-01"})
    D.dp._write_json(os.path.join(work, "running.json"), {})
    p3 = D.maybe_run(now=ts(DAY, 18, 20), env=env, work=work, spawn_fn=sp, flat_fn=stuck, fetch=lambda: {})
    p4 = D.maybe_run(now=ts(DAY, 17, 40), env={"LE_PCDOCK": "1", "LE_PR_NO_NET": "1"}, work=work, flat_fn=lambda: None,
                     fetch=lambda: {})
    check("rt: after 18:00 (market open again) a not-flat PC still waits; LE_PR_NO_NET=1 = off", p3 is None and p4 is None,
          [p3, p4])


def public_repo_checks(tmp):
    """2026-12-26: the day's trades and fills never go to a repo a stranger can read. Real push() and run(), GitHub's answer faked."""
    gh = "https://github.com/someone/somerepo"

    class NoGit:                                     # any git call on a blocked push = a failed test
        git_dir = tmp

        def run(self, *a, **k):
            raise AssertionError("git was called")
    asked = []

    def says(code):
        def fn(u):
            asked.append(u)
            if isinstance(code, Exception):
                raise code
            return code
        return fn
    root, nt = make_pc(os.path.join(tmp, "pub"))
    days_dir = os.path.join(tmp, "pubdays")
    D.write_local(DAY, {"manifest.json": b"{}"}, days_dir)
    r = D.push(days_dir, gh, now=ts(DAY, 17, 10), g=NoGit(), status_fn=says(200))
    check("public repo: refused before any git call", r.get("blocked") == "public" and not r.get("ok"), r)
    check("public repo: GitHub is asked about that exact repo", asked == ["https://api.github.com/repos/someone/somerepo"], asked)
    bad = {str(c): D.push(days_dir, gh, now=ts(DAY, 17, 10), g=NoGit(), status_fn=says(c)).get("blocked")
           for c in (301, 401, 403, 429, 500, OSError("no network"))}
    check("no clear answer (limit, error, offline) = no push", set(bad.values()) == {"unknown"}, bad)
    never = says(AssertionError("asked"))
    odd = [D.push_block(u, never)[0] for u in ("https://example.com/a/b", "https://github.com.evil.com/a/b", "git@host:a/b", "")]
    check("a place that is not GitHub or a folder here = no push", odd == ["unknown"] * 4, odd)
    forms = [D.push_block(u, says(200))[0] for u in (gh, gh + ".git", gh + "/", "https://tok@github.com/a/b.git",
                                                    "git@github.com:a/b.git", "ssh://git@github.com/a/b")]
    check("every way to write a GitHub address is checked", forms == ["public"] * 6, forms)
    check("a private repo (404 to a stranger) and a local folder may get it",
          D.push_block(gh, says(404)) == (None, "") and D.push_block(tmp, never) == (None, ""))
    work = os.path.join(tmp, "pubwork")
    out = D.run(day=DAY, now=ts(DAY, 17, 10), root=root, work=work, folder=nt, url=gh, git_dir=os.path.join(tmp, "pub.git"),
                status_fn=says(200))
    st = D.dp._read_json(os.path.join(work, "state.json"), {}) or {}
    check("the night run still packs the day on the PC, sends nothing and does not retry all night",
          out["pushed"].get("blocked") == "public" and os.path.exists(os.path.join(work, "days", DAY, "manifest.json"))
          and not os.path.exists(os.path.join(tmp, "pub.git")) and not D.due(ts(DAY, 17, 20), st)[0]
          and "public" in str(st.get("last_error")), [out, st])
    out = D.run(day=DAY, now=ts(DAY, 17, 10), root=root, work=os.path.join(tmp, "pubw2"), folder=nt, url=gh,
                git_dir=os.path.join(tmp, "pub2.git"), status_fn=says(503))
    st = D.dp._read_json(os.path.join(tmp, "pubw2", "state.json"), {}) or {}
    check("no answer from GitHub: tried again later", D.due(ts(DAY, 17, 20), st)[0] and st.get("fails") == 1, st)


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="pcdock_")
    try:
        sanitizer_checks()
        root, nt, san = build_checks(tmp)
        bare = push_checks(tmp, root, nt, san)
        reader_checks(tmp, bare)
        hook_checks(tmp)
        redteam_checks(tmp)
        public_repo_checks(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    n, ok = len(RES), sum(RES)
    print(f"\ntest_pc_dock: {ok}/{n} passed")
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
