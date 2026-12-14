"""Supercomputer data (dp-ops 2026-12-14, docs/DATAPORT.md): every real job that keeps Olympus alive, as a dependency graph.

    python tools/dp/compute_build.py           # writes tools/web_public/renaissance/dp/data/compute.json
    python tools/dp/compute_build.py --check   # exit 1 when stale (tools/ship.py BUILDERS; run it LAST, after every other builder)

What it reads (read only, nothing is run, no network):
  - the job registry below: names, workers and cadences copied from the docs that state them (STATE.md, research/runner/JOBS.md,
    docs/LEARN_LOOP.md, docs/AUTO_UPDATE.md, research/findings/LEDGER.md, the scripts' own docstrings). No trigger ids, no account ids.
  - tools/ship.py BUILDERS (parsed, never imported) and tools/cronos/registry.py TASKS: each becomes a sub-job with its own evidence.
  - each job's output files: the time stamp INSIDE the file (generated / updated / built / t / asof ...) and the date of the last
    git commit that touched it. A job with no output in the repo says so; nothing is guessed.
  - git ls-files + file sizes: how big the repo's data folders are (tracked files only, rounded to 0.1 MB).
The PC's own jobs are not in the repo: the page reads them LIVE from the PC's public status post (pc_feed.js), never from here.
State ("ran on time" / "not heard from since ...") is decided by the PAGE against the clock; this file only holds evidence + schedules.

Deterministic: no wall clock. "asof" = the newest evidence time found. --check ignores the volatile fields (git commit dates "c",
file sizes "kb", the storage table): those change with every commit, including ship's own, and would otherwise make ship stop.
No other builder may read compute.json (it reads theirs; a loop would never settle).
"""
from __future__ import annotations

import ast
import datetime as dt
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from tools.dp import common as C  # noqa: E402

try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:  # noqa: BLE001
    ET = None

NAME = "compute"
WEB = "tools/web_public/"
VOLATILE = ("c", "kb", "storage")
WD = [1, 2, 3, 4, 5]           # Mon-Fri (ISO weekday numbers)
ALL = [1, 2, 3, 4, 5, 6, 7]

WORKERS = [
    {"id": "pc", "title": "Owner's PC", "kind": "pc",
     "what": "The Windows PC that runs NinjaTrader and the trading bot. Its state reaches the site only through its signed status post "
             "(every 15 minutes, public topic in status_feed.json).",
     "reports": "heartbeat, bot server, NinjaTrader connection, self-heal, free disk, charger / battery",
     "not_reported": "CPU and memory use (the status post does not carry them)"},
    {"id": "cloud", "title": "Cloud (Claude sessions)", "kind": "cloud",
     "what": "Claude cloud sessions: the scheduled runner session for nightly jobs, the hourly health watch, the finder loop, "
             "and the lead's landings (tools/ship.py) and publishes.",
     "reports": "only what they commit or publish: their output files and commits",
     "not_reported": "CPU, memory and run logs (a cloud session keeps no public log)"},
    {"id": "phone", "title": "This phone", "kind": "phone",
     "what": "The phone reads the PC's status post directly and keeps uploads in its own storage (IndexedDB). Nothing it holds is "
             "sent anywhere unless you share it.",
     "reports": "measured in the browser: this site's storage use and quota",
     "not_reported": "CPU and memory (browsers do not expose them)"},
]

# Stages (rows of the map, top to bottom). A job's row is its stage; the order inside a row is computed (fewest crossings).
STAGES = [
    {"id": "in", "title": "Inputs"},
    {"id": "pc", "title": "On the PC"},
    {"id": "post", "title": "PC reports"},
    {"id": "collect", "title": "Collect"},
    {"id": "process", "title": "Process"},
    {"id": "research", "title": "Research"},
    {"id": "build", "title": "Build"},
    {"id": "ship", "title": "Ship"},
    {"id": "deliver", "title": "Deliver"},
    {"id": "view", "title": "On the phone"},
]


def sched(kind, text, doc, **kw):
    s = {"kind": kind, "text": text, "doc": doc}
    s.update(kw)
    return s


# The registry. live = what the page reads from the PC's status post (dotted paths into the post); "t" = a time, "on" = a 1/0 flag,
# "present" = the block exists in the post (it is only posted while fresh). outputs = repo files (stamp inside + last commit).
JOBS = [
    # ---- inputs ----
    {"id": "nt", "short": "NinjaTrader", "title": "NinjaTrader", "worker": "pc", "via": "Windows app", "stage": "in",
     "what": "The trading platform on the PC. The bot's bars, prices and orders all go through it.",
     "code": "engine/ninjatrader.py",
     "sched": sched("continuous", "Open during trading hours. 'Connect on startup' is off, so after a restart it needs a sign-in.", "STATE.md"),
     "live": {"on": "reporter.nc"}},
    {"id": "vault", "short": "Notes vault", "title": "Notes vault (ZEUS Brain)", "worker": "cloud", "via": "tools/ship.py vault_sync", "stage": "in",
     "what": "vault/ is rebuilt from STATE.md, the docs and the research write-ups at every ship. It feeds the Knowledge Universe.",
     "code": "tools/obsidian_brain.py",
     "sched": sched("per-ship", "At every ship, before the push (only when something it reads changed).", "tools/ship.py"),
     "outputs": ["vault"], "commit_ev": True},
    {"id": "nexus", "short": "Nexus", "title": "Nexus (ChatGPT and Claude bridge)", "worker": "cloud", "via": "ChatGPT + tools/bridge_sync.py", "stage": "in",
     "what": "Assignments go to ChatGPT from the Bridge page; its results land in handoff/inbox/<id>/ and Claude builds them in. "
             "Details in the Nexus panel.",
     "code": "tools/bridge_sync.py",
     "sched": sched("on-demand", "When you hand ChatGPT a job and say 'Bridge: <id> done'.", "handoff/inbox/README.md"),
     "outputs": [WEB + "bridge/status.json", "handoff/SYNC.md"], "page": "../../bridge/", "panel": "nexus"},
    {"id": "upload", "short": "Uploads", "title": "Upload Center", "worker": "phone", "via": "this phone (IndexedDB)", "stage": "in",
     "what": "Files you add on the phone: checked, scanned and indexed on the phone. 'Send to Olympus' hands Claude a bundle next session.",
     "code": "tools/web_public/renaissance/dp/upload.js",
     "sched": sched("on-demand", "When you add a file.", "docs/DATAPORT.md"),
     "page": "upload.html", "phone": "upload"},
    # ---- on the PC ----
    {"id": "bot", "short": "Trading bot", "title": "Trading bot (ZEUS)", "worker": "pc", "via": "server.py + engine/live.py", "stage": "pc",
     "what": "Runs Zlarior (LIT) and ATLAS and sends their orders to NinjaTrader. Its heartbeat rides every status post.",
     "code": "server.py",
     "sched": sched("continuous", "Always on while armed; the heartbeat is written every few seconds.", "docs/CLAUDE_REFERENCE.md"),
     "live": {"t": "t", "on": "pc.running", "srv": "reporter.server"}},
    {"id": "heal", "short": "Self-heal", "title": "PC self-heal", "worker": "pc", "via": "engine/self_heal.py", "stage": "pc",
     "what": "About every hour: checks disk, clock, git lock, NinjaTrader and the bot server, fixes what is safe and says what needs you.",
     "code": "engine/self_heal.py",
     "sched": sched("interval", "About every hour (55 minutes).", "engine/self_heal.py", every_s=3300),
     "live": {"t": "sh.t", "ok": "sh.ok", "need": "sh.need", "free": "sh.free"}},
    {"id": "chronos", "short": "CHRONOS", "title": "CHRONOS archive (PC)", "worker": "pc", "via": "engine/chronos_hook.py + tools/chronos.py", "stage": "pc",
     "what": "After the close it archives the PC's own bar, tick and depth recordings with checksums and rebuilds the research bar files.",
     "code": "tools/chronos.py",
     "sched": sched("daily", "Weekdays from 17:20 ET (every session is over at 17:00 ET), retried up to 3 times.", "engine/chronos_hook.py",
                    at=["17:20"], days=WD),
     "live": {"present": "cv", "day": "cv.l"}},
    {"id": "learnpc", "short": "PC learning", "title": "Nightly learning (PC)", "worker": "pc", "via": "engine/learn_loop.py", "stage": "pc",
     "what": "Re-tests Zlarior and ATLAS on the newest bars, checks live fills against the backtest and tries the queued experiments.",
     "code": "engine/learn_loop.py",
     "sched": sched("daily", "Once a day: weekdays after 17:00 ET, Saturday, Sunday before 17:00 ET; never with a trade open.", "docs/LEARN_LOOP.md",
                    at=["17:00"], days=WD, wkend=True),
     "live": {"t": "zl.t", "day": "zl.d"}, "queue_file": "research/learn_queue.json"},
    {"id": "ofhunt", "short": "OF hunt", "title": "Order-flow hunt (PC)", "worker": "pc", "via": "engine/of_hunt_night.py", "stage": "pc",
     "what": "Grades the pre-registered order-flow rules on the PC's tick year, out of sample, outside trading hours.",
     "code": "engine/of_hunt_night.py",
     "sched": sched("daily", "Weekdays after 16:10 ET (never 09:25-16:10 ET).", "engine/of_hunt_night.py", at=["16:10"], days=WD),
     "live": {"present": "ofh"}},
    # ---- PC reports ----
    {"id": "report", "short": "Status post", "title": "PC status post", "worker": "pc", "via": "Windows task OlympusPCReport", "stage": "post",
     "what": "tools/pc_report.py posts a small signed status every 15 minutes (heartbeat, accounts, health) to the public topic the site reads.",
     "code": "tools/pc_report.py",
     "sched": sched("interval", "Every 15 minutes.", "docs/CLAUDE_REFERENCE.md (task_audit)", every_s=900),
     "live": {"t": "reporter.t"}},
    {"id": "datafeed", "short": "PC data", "title": "PC data answer", "worker": "pc", "via": "engine/datafeed.py", "stage": "post",
     "what": "When the cloud asks, the PC zips its NinjaTrader bars and posts them; it also posts its chart bars every hour.",
     "code": "engine/datafeed.py",
     "sched": sched("on-demand", "On request; answers within about 5 minutes outside 01:50-16:00 ET.", "tools/data_pull.py"),
     "ev": "datafeed", "outputs": ["data/pull_status.json"]},
    # ---- collect ----
    {"id": "pull", "short": "Data pull", "title": "Data pull", "worker": "cloud", "via": "Claude runner session", "stage": "collect",
     "what": "tools/data_pull.py asks the PC for its newest bars and imports them into data/ (futures only, never Yahoo or CFD).",
     "code": "tools/data_pull.py",
     "sched": sched("daily", "Weekday evenings: the scheduled run at 19:25 ET and step 1 of nightly learning.", "tools/data_pull.py",
                    at=["19:25"], days=WD),
     "ev": "pull", "outputs": ["data/pull_status.json", WEB + "nq/data_health.json"], "page": "../../nq/datahealth.html"},
    {"id": "watch", "short": "Health watch", "title": "Claude health watch", "worker": "cloud", "via": "Claude routine", "stage": "collect",
     "what": "Reads the PC's post, the published site and the 7-day clocks, and writes the plain-words watch lines on the site.",
     "code": "tools/claude_watch.py",
     "sched": sched("interval", "Every hour.", "tools/claude_watch.py", every_s=3600),
     "ev": "watch", "outputs": [WEB + "nq/updates.json"], "log": "../../nq/updates.json", "site": "nq/updates.json"},
    {"id": "kalshi", "short": "Kalshi paper", "title": "Kalshi cloud paper", "worker": "cloud", "via": "Claude runner session", "stage": "collect",
     "what": "Records and settles paper bets on Kalshi's public prices (no key, never a real order) and copies the card to the live site.",
     "code": "tools/kalshi_cloud.py",
     "sched": sched("daily", "Weekdays 04:58 and 15:50 ET.", "STATE.md / research/runner/JOBS.md", at=["04:58", "15:50"], days=WD),
     "outputs": [WEB + "kalshi/cloud_paper.json"], "log": "../../kalshi/cloud_paper.json", "page": "../../kalshi/"},
    {"id": "finder", "short": "Finder loop", "title": "Finder loop", "worker": "cloud", "via": "Claude routine", "stage": "collect",
     "what": "Looks for problems and money ideas through several lenses, checks each one adversarially, and keeps the survivors in the findings ledger.",
     "code": "research/findings/LEDGER.md",
     "sched": sched("daily", "09:30, 12:30, 15:30, 18:30 and 21:30 ET (light rounds).", "research/findings/LEDGER.md",
                    at=["09:30", "12:30", "15:30", "18:30", "21:30"], days=ALL),
     "ev": "ledger", "outputs": ["research/findings/LEDGER.md"]},
    {"id": "cronos", "short": "CRONOS", "title": "CRONOS workflows (GitHub Actions)", "worker": "cloud", "via": "GitHub Actions", "stage": "collect",
     "what": "Nightly / weekly refresh tasks written as GitHub workflows (tools/cronos/registry.py). Their run log would be cronos/status.json.",
     "code": "tools/cronos/registry.py",
     "sched": sched("daily", "Weeknights after the CME close (the workflow files' own schedule).", "tools/cronos/registry.py", at=["18:00"], days=WD),
     "ev": "cronos", "site": "cronos/status.json",
     "blocked": "not registered on GitHub (never ran)",
     "note": "STATE.md 2026-12-10: the repo's default branch is main, so GitHub registers none of the pc branch's workflows; they have "
             "never run. The page checks the live site for a run log."},
    # ---- process ----
    {"id": "nightly", "short": "Nightly learn", "title": "Nightly learning (cloud)", "worker": "cloud", "via": "Claude runner session", "stage": "process",
     "what": "research/runner/JOBS.md 'nightly-learning': live-vs-backtest audit, market learning, forward paper, brain and money health, NQ site data.",
     "code": "research/runner/JOBS.md",
     "sched": sched("daily", "Weeknights at 20:47 ET.", "docs/STATE_HISTORY.md / research/runner/JOBS.md", at=["20:47"], days=WD),
     "ev": "nightly", "outputs": [WEB + "brain/learn.json", WEB + "trading/bands.json", WEB + "business/forecast.json"],
     "commit_subject": "Nightly learning", "page": "../../brain/"},
    {"id": "athena", "short": "ATHENA DB", "title": "ATHENA market DB", "worker": "cloud", "via": "Claude session (by hand)", "stage": "process",
     "what": "tools/athena_db.py counts every trading day's bars since 2021 (coverage) and builds the market-state tables.",
     "code": "tools/athena_db.py",
     "sched": sched("on-demand", "By hand after a data pull (no schedule is written down).", "tools/athena_db.py"),
     "outputs": [WEB + "aegis/data/coverage.json", WEB + "aegis/data/market_state.json"], "page": "../../aegis/audit.html"},
    {"id": "hubs", "short": "Hub keeper", "title": "Market Brain hub keeper", "worker": "cloud", "via": "Claude runner session", "stage": "process",
     "what": "Builds the Market Brain hubs, grades yesterday's calls and improves one hub out of sample, on its own branch for the lead to land.",
     "code": "tools/hubs/",
     "sched": sched("daily", "Nightly at 21:41 ET.", "tools/claude_watch.py (HUB_SCORES)", at=["21:41"], days=WD),
     "ev": "hubs", "outputs": [WEB + "nq/hubs/scores.json"], "log": "../../nq/hubs/scores.json"},
    {"id": "dplearn", "short": "Data Port learn", "title": "Data Port learning", "worker": "cloud", "via": "tools/dp/learn.py", "stage": "process",
     "what": "The Data Port's acquisition pipeline: receives, validates, classifies, indexes and links sources, with a permanent ledger. Indexing, not AI training.",
     "code": "tools/dp/learn.py",
     "sched": sched("per-ship", "When it is run (its own schedule is set by the Data Port pipeline).", "docs/DATAPORT.md"),
     "ev": "dplearn", "outputs": [WEB + "renaissance/dp/data/streams.json", WEB + "renaissance/dp/data/journal.json",
                                  WEB + "renaissance/dp/data/sources.json"],
     "page": "streams.html"},
    # ---- research ----
    {"id": "prometheus", "short": "PROMETHEUS", "title": "PROMETHEUS walk-forward", "worker": "cloud", "via": "step 7 of nightly learning", "stage": "research",
     "what": "Re-runs the registered Zlarior and ATLAS baselines on the newest bars and flags changes. It only flags; it never edits a live file.",
     "code": "tools/prometheus_nightly.py",
     "sched": sched("daily", "Inside nightly learning (weeknights).", "research/runner/JOBS.md", at=["20:47"], days=WD),
     "ev": "prometheus", "outputs": ["research/oracle/latest.json"]},
    {"id": "weekly", "short": "Weekly learn", "title": "Weekly learning", "worker": "cloud", "via": "Claude runner session", "stage": "research",
     "what": "tools/market_learn_weekly.py, then the pillars, brain hub, research hub and strategy lab data are rebuilt.",
     "code": "tools/market_learn_weekly.py",
     "sched": sched("weekly", "Once a week (the day is not written in research/runner/JOBS.md).", "research/runner/JOBS.md", every_s=7 * 86400),
     "outputs": [WEB + "pillars/pillars-data.json"], "page": "../../pillars/"},
    # ---- build / ship / deliver ----
    {"id": "builders", "short": "Site builders", "title": "Site data builders", "worker": "cloud", "via": "tools/ship.py BUILDERS", "stage": "build",
     "what": "At every ship each builder rebuilds its site file when stale, the hidden bot is taken out of the public copies, then all are checked once.",
     "code": "tools/ship.py",
     "sched": sched("per-ship", "At every ship.", "tools/ship.py"), "ev": "builders"},
    {"id": "ship", "short": "Ship", "title": "Ship (push to the pc branch)", "worker": "cloud", "via": "tools/ship.py", "stage": "ship",
     "what": "Tests the touched areas, rebuilds the vault and site data, and pushes the pc branch. The PC updates itself from it.",
     "code": "tools/ship.py",
     "sched": sched("per-ship", "At every landing (the owner's rule: every landing ends with ship + publish).", "STATE.md"),
     "commit_subject": "site data: rebuilt for this ship"},
    {"id": "publish", "short": "Publish", "title": "Publish the phone site", "worker": "cloud", "via": "tools/gh_publish.py", "stage": "deliver",
     "what": "Builds the public site and pushes it to GitHub Pages, the site this phone opens.",
     "code": "tools/gh_publish.py",
     "sched": sched("per-ship", "After each ship.", "STATE.md"), "ev": "publish", "site_head": "sw.js"},
    {"id": "update", "short": "Auto-update", "title": "PC auto-update", "worker": "pc", "via": "engine/autoupdate.py", "stage": "deliver",
     "what": "The PC pulls the pc branch and applies it, never during trading hours or with a trade open.",
     "code": "docs/AUTO_UPDATE.md",
     "sched": sched("window", "Weekdays 16:00-17:30 ET (never 01:50-16:00 ET, never with a trade open).", "docs/AUTO_UPDATE.md / STATE.md",
                    at=["16:00"], until="17:30", days=WD),
     "live": {"need": "sh.need"},
     "note": "The status post carries no update time; a blocked update shows up as the self-heal's 'the update is blocked'."},
    {"id": "live", "short": "Live status", "title": "Live status on this phone", "worker": "phone", "via": "pc_feed.js / botlight.js", "stage": "view",
     "what": "Every Olympus page reads the PC's newest signed status post straight from the public topic (no GitHub in between).",
     "code": "tools/web_public/pc_feed.js",
     "sched": sched("continuous", "Each time a page opens, and while it stays open.", "tools/web_public/pc_feed.js"), "phone": "live"},
]

EDGES = [  # [from, to, what flows]
    ["nt", "bot", "bars, fills"], ["nt", "chronos", "recordings"], ["nt", "learnpc", "bars"], ["nt", "ofhunt", "ticks"], ["nt", "datafeed", "bars"],
    ["bot", "report", "heartbeat"], ["heal", "report", "health line"], ["chronos", "report", "archive line"], ["learnpc", "report", "learn line"],
    ["ofhunt", "report", "verdict line"],
    ["report", "watch", "status post"], ["report", "finder", "status post"], ["report", "live", "status post"],
    ["datafeed", "pull", "bar zip"],
    ["pull", "nightly", "data/"], ["pull", "athena", "data/"], ["pull", "hubs", "data/"],
    ["nightly", "prometheus", "bars + runs"], ["nightly", "weekly", "research/learn"], ["nightly", "builders", "site data"],
    ["weekly", "builders", "pillars"], ["vault", "builders", "notes"], ["prometheus", "dplearn", "report"],
    ["athena", "ship", "aegis data"], ["hubs", "ship", "branch"], ["dplearn", "ship", "Data Port data"], ["finder", "ship", "fixes"],
    ["nexus", "ship", "built-in results"], ["upload", "nexus", "bundle (you share it)"],
    ["builders", "ship", "site files"], ["ship", "publish", "pc branch"], ["ship", "update", "pc branch"], ["update", "bot", "new code"],
    ["publish", "live", "site"], ["watch", "publish", "watch lines"], ["kalshi", "publish", "card"], ["cronos", "publish", "run log"],
]


# ------------------------------------------------------------------------------------------------ time stamps
STAMP_KEYS = ("generated", "updated", "built_t", "built", "made", "t", "asof", "date", "said_when", "built_from")
RUN_KEYS = {"generated", "updated", "built_t", "built", "made", "t", "built_from", "said_when"}   # the time the job wrote it
DATE_RX = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?)?\s*(Z|UTC|ET|[+-]\d{2}:?\d{2})?$")


def iso_utc(v):
    """A stamp -> ('2026-12-10T04:57:14Z', 'min') | ('2026-12-10', 'day') | (None, None). Unix seconds / ms, ISO with Z / offset,
    'YYYY-MM-DD HH:MM ET' (America/New_York), 'YYYY-MM-DD HH:MM UTC', or a bare date. Anything else -> None (never guessed)."""
    if isinstance(v, bool):
        return None, None
    if isinstance(v, (int, float)):
        s = float(v) / 1000 if v > 1e12 else float(v)
        if s < 1.5e9 or s > 2.2e9:
            return None, None
        return dt.datetime.fromtimestamp(int(s), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "min"
    m = DATE_RX.match(str(v or "").strip())
    if not m:
        return None, None
    y, mo, d, hh, mi, ss, tz = m.groups()
    if hh is None:
        return f"{y}-{mo}-{d}", "day"
    base = dt.datetime(int(y), int(mo), int(d), int(hh), int(mi), int(ss or 0))
    if tz in (None, "Z", "UTC"):
        if tz is None:
            return None, None        # a clock time with no zone: unknown, not guessed
        u = base.replace(tzinfo=dt.timezone.utc)
    elif tz == "ET":
        if ET is None:
            return None, None
        u = base.replace(tzinfo=ET).astimezone(dt.timezone.utc)
    else:
        sign = 1 if tz[0] == "+" else -1
        hm = tz[1:].replace(":", "")
        u = base.replace(tzinfo=dt.timezone(sign * dt.timedelta(hours=int(hm[:2]), minutes=int(hm[2:])))).astimezone(dt.timezone.utc)
    return u.strftime("%Y-%m-%dT%H:%M:%SZ"), "min"


def rel(p):
    return os.path.join(ROOT, *p.rstrip("/").split("/"))


def load_json(p):
    try:
        with open(rel(p), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def file_stamp(p):
    """the newest usable stamp INSIDE a JSON file's top level: {at, k, prec} or None."""
    d = load_json(p)
    if not isinstance(d, dict):
        return None
    for k in STAMP_KEYS:
        if k in d:
            at, prec = iso_utc(d[k])
            if at:
                return {"at": at, "k": k, "prec": prec}
    return None


def newer(a, b):
    """the later of two stamps (day-precision dates sort as their day)"""
    if not a:
        return b
    if not b:
        return a
    return a if a["at"] >= b["at"] else b


# ------------------------------------------------------------------------------------------------ git
_SHALLOW = None


def git(*a):
    try:
        r = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, timeout=60)
        return r.stdout if r.returncode == 0 else ""
    except Exception:  # noqa: BLE001
        return ""


def shallow():
    global _SHALLOW
    if _SHALLOW is None:
        p = git("rev-parse", "--git-path", "shallow").strip()
        try:
            with open(p if os.path.isabs(p) else os.path.join(ROOT, p), encoding="utf-8") as fh:
                _SHALLOW = set(fh.read().split())
        except OSError:
            _SHALLOW = set()
    return _SHALLOW


def commit_date(path, grep=None):
    """ISO UTC of the last commit that touched path (or whose subject starts with grep); None at a shallow clone's cut (unknown)."""
    args = ["log", "-1", "--format=%H %cI"]
    if grep:
        args += ["--fixed-strings", f"--grep={grep}"]
    out = git(*args, "--", path) if path else git(*args)
    if not out.strip():
        return None
    h, _, t = out.strip().partition(" ")
    if h in shallow():
        return None
    at, _ = iso_utc(t)
    return at


# ------------------------------------------------------------------------------------------------ per-job evidence readers
def ev_default(job):
    best = None
    for p in job.get("outputs") or []:
        if p.endswith(".json"):
            best = newer(best, file_stamp(p))
    return {"last": best} if best else {}


def ev_pull(job):
    d = load_json("data/pull_status.json") or {}
    out = {}
    at, _ = iso_utc(d.get("t"))
    if at:
        out["last"] = {"at": at, "k": "t", "prec": "min", "file": "data/pull_status.json"}
    errs = []
    srcs = d.get("sources") if isinstance(d.get("sources"), dict) else {}
    if isinstance(srcs.get("pc_answer"), str) and "no answer" in srcs["pc_answer"]:
        errs.append({"lvl": "warn", "text": "Last pull: the PC had not answered yet (" + srcs["pc_answer"][:60] + ")"})
    stale = [f for f in d.get("files") or [] if isinstance(f, dict) and f.get("stale")]
    if stale:
        errs.append({"lvl": "warn", "text": f"{len(stale)} price files marked stale at the last pull"})
    h = load_json(WEB + "nq/data_health.json") or {}
    if h.get("last_session"):
        out["facts"] = [["price files end", str(h["last_session"])[:10]]]
    if h.get("status") == "red" and h.get("say"):
        errs.append({"lvl": "bad", "text": "Data health: " + str(h["say"])[:140]})
    out["errors"] = errs
    return out


def ev_datafeed(job):
    d = load_json("data/pull_status.json") or {}
    cp = ((d.get("sources") or {}).get("pc_chart_posts") or {}) if isinstance(d.get("sources"), dict) else {}
    out = {}
    at, _ = iso_utc(cp.get("last")) if isinstance(cp, dict) else (None, None)
    if at:
        out["last"] = {"at": at, "k": "pc_chart_posts.last", "prec": "min", "file": "data/pull_status.json",
                       "say": "newest PC chart post the cloud had seen at the last pull"}
    if isinstance(cp, dict) and isinstance(cp.get("total"), int):
        out["facts"] = [["chart posts seen", f"{cp['total']:,}"]]
    return out


def ev_watch(job):
    d = load_json(WEB + "nq/updates.json") or {}
    out = {}
    at, _ = iso_utc(d.get("t"))
    if at:
        out["last"] = {"at": at, "k": "t", "prec": "min", "file": WEB + "nq/updates.json", "say": "repo copy (the live site's copy is newer when the watch pushes it)"}
    items = [i for i in d.get("items") or [] if isinstance(i, dict)]
    out["findings"] = [{"lvl": "bad", "text": str(i.get("txt") or "")[:120]} for i in items if i.get("lvl") in ("bad", "warn")][:4]
    return out


def ev_ledger(job):
    p = "research/findings/LEDGER.md"
    try:
        with open(rel(p), encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return {}
    best = None
    for m in re.finditer(r"^(?:\| |- )(\d{4}-\d{2}-\d{2})(?: (\d{2}:\d{2}) ET)?", text, re.M):
        s = m.group(1) + (" " + m.group(2) + " ET" if m.group(2) else "")
        at, prec = iso_utc(s)
        if at:
            best = newer(best, {"at": at, "k": "newest ledger row", "prec": prec, "file": p})
    rows = len(re.findall(r"^\| \d{4}-\d{2}-\d{2}", text, re.M))
    out = {"facts": [["ledger rows", str(rows)]]}
    if best:
        out["last"] = best
    return out


def ev_nightly(job):
    out = ev_default(job)
    d = load_json(WEB + "brain/learn.json") or {}
    days = [str(j.get("date")) for j in d.get("journal") or [] if isinstance(j, dict) and DATE_RX.match(str(j.get("date") or ""))]
    if days:
        out["facts"] = [["newest learning journal day", max(days)[:10]]]
    return out


def ev_hubs(job):
    d = load_json(WEB + "nq/hubs/scores.json") or {}
    days = [str(x.get("day")) for x in d.get("days") or [] if isinstance(x, dict) and DATE_RX.match(str(x.get("day") or ""))]
    out = {}
    if days:
        out["last"] = {"at": max(days)[:10], "k": "newest graded day", "prec": "day", "file": WEB + "nq/hubs/scores.json"}
        out["facts"] = [["graded days", str(len(days))]]
    return out


def ev_prometheus(job):
    d = load_json("research/oracle/latest.json") or {}
    out = ev_default(job)
    if isinstance(d.get("seconds"), (int, float)):
        out["dur_s"] = round(float(d["seconds"]), 1)
        if d.get("cached"):
            out["dur_note"] = "cached run"
    out["findings"] = [{"lvl": "warn", "text": str(f.get("text") or "")[:150]}           # what it flagged (it ran fine)
                       for f in d.get("flags") or [] if isinstance(f, dict) and f.get("level") in ("warn", "bad")][:4]
    if d.get("data_last_bar"):
        out["facts"] = [["newest bar used", str(d["data_last_bar"])[:10]]]
    return out


def ev_dplearn(job):
    out = ev_default(job)
    have = [p for p in job["outputs"] if os.path.exists(rel(p))]
    if not have:
        out["missing"] = "The Data Port pipeline has not published its files yet (renaissance/dp/data/streams.json, journal.json, sources.json)."
    return out


def ev_cronos(job):
    tasks = []
    try:
        from tools.cronos import registry as R
        for t in R.TASKS:
            tasks.append({"name": t.name, "every": t.every, "runner": t.runner, "what": (t.what or "")[:140],
                          "workflow": t.workflow or (".github/workflows/cronos.yml" if t.runner == "cronos" else "")})
    except Exception:  # noqa: BLE001
        pass
    out = {"tasks": tasks}
    have = os.path.exists(rel(WEB + "cronos/status.json"))
    out["facts"] = [["tasks in the registry", str(len(tasks))], ["run log in the repo", "yes" if have else "none"]]
    if have:
        st = file_stamp(WEB + "cronos/status.json")
        if st:
            out["last"] = st
    return out


def builders_list():
    """tools/ship.py BUILDERS, parsed from the source (never imported: ship has side effects)."""
    try:
        with open(rel("tools/ship.py"), encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "BUILDERS" for t in node.targets):
                return [tuple(x) for x in ast.literal_eval(node.value)]
    except Exception:  # noqa: BLE001
        pass
    return []


EXTRA_BUILDERS = [("tools/dp/compute_build.py", WEB + "renaissance/dp/data/compute.json"),
                  ("tools/dp/bridge_build.py", WEB + "renaissance/dp/data/bridge.json")]


def ev_builders(job):
    lst = builders_list()
    known = {t for t, _o in lst}
    rows = []
    best = None
    for tool, outp in lst + [b for b in EXTRA_BUILDERS if b[0] not in known]:
        r = {"tool": tool, "out": outp, "in_ship": tool in known, "pub": pub(outp)}
        if outp.endswith("/compute.json"):
            r["self"] = True              # this file: its own stamp is the page's as-of
        else:
            st = file_stamp(outp) if os.path.exists(rel(outp)) else None
            if st:
                r["at"], r["k"], r["prec"] = st["at"], st["k"], st["prec"]
                best = newer(best, {**st, "file": outp})
            r["c"] = commit_date(outp)
            r["exists"] = os.path.exists(rel(outp))
            if r["exists"]:
                r["kb"] = round(os.path.getsize(rel(outp)) / 1024, 1)
        rows.append(r)
    out = {"subs": rows, "facts": [["builders in tools/ship.py", str(len(lst))]]}
    if best:
        out["last"] = best
    missing = [b[0] for b in EXTRA_BUILDERS if b[0] not in known]
    if missing:
        out["errors"] = [{"lvl": "info", "text": "Not in tools/ship.py BUILDERS yet: " + ", ".join(missing) + " (the lead wires them)"}]
    return out


def ev_publish(job):
    return {"facts": [["evidence", "the live site's sw.js 'Last-Modified' (read by the page)"]]}


EV = {"pull": ev_pull, "datafeed": ev_datafeed, "watch": ev_watch, "ledger": ev_ledger, "nightly": ev_nightly, "hubs": ev_hubs,
      "prometheus": ev_prometheus, "dplearn": ev_dplearn, "cronos": ev_cronos, "builders": ev_builders, "publish": ev_publish}


def pub(p):
    """a repo path under tools/web_public -> its link from renaissance/dp/ (None when it is not on the site)"""
    return "../../" + p[len(WEB):] if p.startswith(WEB) else None


def queue_of(job):
    q = job.get("queue_file")
    if not q:
        return None
    d = load_json(q)
    if isinstance(d, dict) and isinstance(d.get("experiments"), list):
        ex = [e for e in d["experiments"] if isinstance(e, dict)]
        return {"n": len(ex), "what": "pre-registered experiments", "file": q,
                "items": [str(e.get("title") or e.get("id") or "")[:80] for e in ex][:8]}
    return None


# ------------------------------------------------------------------------------------------------ layout (stable: a pure function of the registry)
def layout(jobs, edges):
    rows = {s["id"]: [] for s in STAGES}
    for j in jobs:
        rows[j["stage"]].append(j["id"])
    order = [s["id"] for s in STAGES]
    nbr = {j["id"]: set() for j in jobs}
    for a, b, _w in edges:
        nbr[a].add(b)
        nbr[b].add(a)
    pos = {}

    def place():
        for s in order:
            n = len(rows[s])
            for i, jid in enumerate(rows[s]):
                pos[jid] = (i + 1) / (n + 1)
    place()
    for _sweep in range(6):                       # barycenter sweeps, down then up; ties keep the registry order
        for s in (order if _sweep % 2 == 0 else order[::-1]):
            reg = {jid: k for k, jid in enumerate(rows[s])}
            rows[s].sort(key=lambda jid: (round(sum(pos[x] for x in nbr[jid]) / len(nbr[jid]), 6) if nbr[jid] else pos[jid], reg[jid]))
            place()
    return {jid: {"row": order.index(s), "col": rows[s].index(jid), "n": len(rows[s])} for s in order for jid in rows[s]}


# ------------------------------------------------------------------------------------------------ storage (volatile)
FOLDERS = [("data", "Market data (data/)"), ("research", "Research (research/)"), ("tools/web_public", "Phone site (tools/web_public/)"),
           ("vault", "Notes vault (vault/)"), ("engine", "Bot engine code (engine/)"), ("tools", "Tools (tools/, without the site)"),
           ("tests", "Tests (tests/)"), ("docs", "Docs (docs/)"), ("handoff", "Bridge (handoff/)")]


def storage():
    out = git("ls-files", "-z")
    if not out:
        return None
    sums = {k: [0, 0] for k, _t in FOLDERS}
    other = [0, 0]
    for f in out.split("\0"):
        if not f:
            continue
        try:
            b = os.path.getsize(os.path.join(ROOT, f))
        except OSError:
            continue
        key = next((k for k, _t in FOLDERS if f == k or f.startswith(k + "/")), None)
        tgt = sums[key] if key else other
        tgt[0] += b
        tgt[1] += 1
    rows = [{"id": k, "title": t, "mb": round(sums[k][0] / 1048576, 1), "files": sums[k][1]} for k, t in FOLDERS]
    rows.append({"id": "other", "title": "Everything else", "mb": round(other[0] / 1048576, 1), "files": other[1]})
    return {"rows": rows, "total_mb": round(sum(r["mb"] for r in rows), 1), "how": "git ls-files: tracked files only, measured on disk, rounded to 0.1 MB",
            "shallow": bool(shallow())}


# ------------------------------------------------------------------------------------------------ build
def build():
    ids = {j["id"] for j in JOBS}
    edges = [e for e in EDGES if e[0] in ids and e[1] in ids]
    lay = layout(JOBS, edges)
    jobs, src, newest = [], {"tools/dp/compute_build.py", "tools/ship.py", "tools/cronos/registry.py"}, None
    for j in JOBS:
        ev = EV.get(j.get("ev"), ev_default)(j)
        outs = []
        for p in j.get("outputs") or []:
            exists = os.path.exists(rel(p))
            o = {"p": p, "exists": exists}
            if pub(p):
                o["pub"] = pub(p)
            if exists and p.endswith(".json"):
                st = file_stamp(p)
                if st:
                    o.update(st)
                o["kb"] = round(os.path.getsize(rel(p)) / 1024, 1)
            o["c"] = commit_date(p) if exists else None
            outs.append(o)
            src.add(p)
        rec = {k: j[k] for k in ("id", "short", "title", "worker", "via", "stage", "what", "code", "sched") if k in j}
        for k in ("live", "log", "page", "note", "blocked", "site", "site_head", "phone", "panel"):
            if j.get(k):
                rec[k] = j[k]
        rec.update(lay[j["id"]])
        rec["outputs"] = outs
        last = ev.get("last")
        if not last and j.get("commit_ev"):          # no stamp inside (a folder): the last commit is the evidence (ship commits it
            cs = [o for o in outs if o.get("c")]       # BEFORE the site data step, so this never moves under ship's own check)
            if cs:
                o = max(cs, key=lambda x: x["c"])
                last = {"at": o["c"], "k": "last commit", "prec": "min", "file": o["p"]}
        if last and "file" not in last and outs:
            last = {**last, "file": next((o["p"] for o in outs if o.get("at") == last["at"]), outs[0]["p"])}
        if last:
            rec["last"] = last
            newest = newer(newest, last)
        for k in ("facts", "errors", "findings", "dur_s", "dur_note", "missing", "subs", "tasks"):
            if ev.get(k):
                rec[k] = ev[k]
        if j.get("commit_subject"):
            rec["commit"] = {"subject": j["commit_subject"], "c": commit_date(None, grep=j["commit_subject"])}
        q = queue_of(j)
        if q:
            rec["queue"] = q
            src.add(q["file"])
        jobs.append(rec)
        for s in rec.get("subs") or []:
            src.add(s["out"])
    asof = newest["at"] if newest else ""
    return {"v": 1, "kind": "dp-compute", "asof": asof, "src": sorted(src),
            "note": "Real jobs only. States are decided on the phone from these times and schedules; a job with no evidence says so. "
                    "The PC's jobs are read live from its public status post.",
            "workers": WORKERS, "stages": STAGES, "jobs": jobs, "edges": edges, "storage": storage()}


def strip_volatile(o):
    if isinstance(o, dict):
        return {k: strip_volatile(v) for k, v in o.items() if k not in VOLATILE}
    if isinstance(o, list):
        return [strip_volatile(x) for x in o]
    return o


def check(doc) -> bool:
    p = C.path(NAME)
    if not p.exists():
        return False
    try:
        old = json.loads(p.read_text(encoding="utf-8"))
    except ValueError:
        return False
    return strip_volatile(old) == strip_volatile(json.loads(C.render(doc)))


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    doc = build()
    if "--check" in argv:
        ok = check(doc)
        print(f"{NAME}.json {'fresh' if ok else 'STALE'}")
        return 0 if ok else 1
    changed = C.publish(NAME, doc)
    print(f"{NAME}.json {'written' if changed else 'unchanged'}: {len(doc['jobs'])} jobs, {len(doc['edges'])} links, as of {doc['asof'] or 'unknown'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
