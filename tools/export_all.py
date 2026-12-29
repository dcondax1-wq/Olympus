"""EXPORT ALL: one click on the PC sends every piece of market data the PC has (or can fetch from NinjaTrader) to the cloud research
sessions, in a PRIVATE GitHub repo (day-1221-exportall 2026-12-21; owner: "Give me one click that will do everything, export all the
data for you to understand orderflow; all of the data... I need trading to work"). docs/EXPORT_ALL.md is the plain-words page.

    python -X utf8 tools/export_all.py run --interactive     tools/bat/EXPORT_ALL.bat (menu M -> 55): the one click
    python -X utf8 tools/export_all.py run --from-hook       engine/export_hook.py: the PC finishes what was queued, by itself
    python -X utf8 tools/export_all.py status                plain words: what is done, what waits, what failed
    python -X utf8 tools/export_all.py plan                  the 1-minute history request (contracts, pieces), nothing written
    python -X utf8 tools/export_all.py clean                 frees the local staging copy once everything is uploaded

Stages (each resumable; state in data/export_all/state.json, gitignored):
  auth    GitHub sign-in (the PC's Git Credential Manager; a window / device code the FIRST time only). The token is asked from git's
          credential store each run and kept in memory only: never written to a file, never printed (engine/gh_auth.redact).
          GCM's sign-in refused (or another account) -> the token file of engine/gh_auth ("Olympus PC" token) is tried next, in
          the click and the hook; a failure names every source tried and the one fix. NO answer (0) never swaps credentials.
  repo    dcondax1-wq/olympus-data: created PRIVATE with the owner's sign-in when missing; private + owner checked again right
          before EVERY push. A public (or foreign) repo = nothing is pushed, ever.
  nt      LE_HistoryGuard (tools/ninjascript) into NinjaTrader's AddOns, NinjaTrader compiles it by itself, PROOF = its status line
          with this build id within 10 minutes. No proof = the file is removed again (or the previous copy put back) and the other
          LE add-ons' status lines are checked fresh again; reported plainly. Only outside 01:50-16:00 ET on weekdays, only flat.
  hist    the 1-minute history request (DATA_REQUEST.md: 18 NQ contracts 2021-10-17 .. 2026-01-09 + the same ES contracts) as
          14-day pieces in le_chronos\\bulk_requests.txt (tagged); LE_HistoryGuard answers one piece at a time outside the trading
          window. Answers -> data/nt_hist/NQ_<MM-YY>_1m.csv (+ data/nt_hist_es/), per contract bars reported honestly.
  gold    the same for gold (GC) and crude oil (CL), asked only once every NQ / ES piece is answered (GOLD_CONTRACTS below; a few
          test pieces first). Answers -> data/nt_hist_gc/, data/nt_hist_cl/. No bars / no answer = said in plain words, never an
          error: the NQ / ES export is done without it. Needs an LE_HistoryGuard that knows GC / CL (guard_knows), else skipped.
  verdict tools/nt_hist_1m.py all on the PC once the NQ history is in: the one-line verdict goes into the status post ("ex").
  of      order flow per minute for every recorded day and root: m1 (OHLC, buy / sell volume by aggressor, delta, trades, big
          trades), fp1 (volume at price per minute by aggressor = the footprint), bk1 (book: top-of-book / 5-level imbalance, OFI,
          pulls / stacks, spread per minute) + the existing 5m / 1m day summaries (logs/datapipe/days/<day>/of).
  raw     raw NQ trades (the data/ticks layout), newest days first, only into the size budget left (and only with >= 8 GB free).
  bars    the PC's bar files (CHRONOS export, data/nt_bars, le_feed 1m / 5m, data/xmkt bars).
  push    gzip'd files (each < 45 MB) in commits of <= 90 MB, manifest.json (sha256, rows, bytes per file); a cut upload continues
          from what the remote holds. Only outside 01:50-16:00 ET on weekdays and flat (it uses the upload line).

SAFETY: never places / changes / cancels an order, never arms, never writes NinjaTrader's incoming (ATI) folder, never restarts the
bot; imports nothing that can trade. Its only NinjaTrader write is the one add-on file (+ its removal on no proof) and the request
file in le_chronos\\. Disk: stops writing under 3 GB free (above engine/tick_retention's 2.5 GB emergency), total budget 1.5 GB.
No owner identity leaves the PC: commits are made as "olympus-export", pushed JSON has its paths scrubbed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import gzip
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

ET = ZoneInfo("America/New_York")
OWNER = "dcondax1-wq"
REPO_NAME = "olympus-data"
DATA_REPO = f"{OWNER}/{REPO_NAME}"
REPO_URL = f"https://github.com/{DATA_REPO}.git"
API = "https://api.github.com"
GUARD = "LE_HistoryGuard.cs"
GUARD_SRC = os.path.join(ROOT, "tools", "ninjascript", GUARD)
GUARD_STATUS = os.path.join("le_chronos", "le_historyguard_status.txt")
OTHER_ADDONS = ("LE_TickRec.cs", "LE_Feed.cs", "LE_DepthRec.cs")      # their status lines prove NinjaTrader runs our add-ons
DATA_REQUEST = os.path.join(ROOT, "research", "aegis", "litbase", "DATA_REQUEST.md")
TICK = 0.25
FILE_MAX = 45 * 1024 * 1024          # GitHub warns at 50 MB, refuses 100 MB
BATCH_MAX = 90 * 1024 * 1024         # one commit + push: a cut upload resends at most this
TOTAL_BUDGET = 1500 * 1024 * 1024    # the whole private repo
RAW_BUDGET = 400 * 1024 * 1024       # raw NQ trades: only this much (and only what the total leaves)
MIN_FREE_GB = 3.0                    # no export write under this (engine/tick_retention empties tick days at 2.5 GB free)
RAW_MIN_FREE_GB = 8.0                # raw trades only with this much free (the staging copy doubles them)
CHUNK_DAYS = 14                      # one BarsRequest = <= 14 calendar days of 1-minute bars (~19k bars)
COMPILE_WAIT_S = 600                 # proof of the compile: the guard's status line with this build within 10 minutes
ROLLBACK_WAIT_S = 300                # after a removal: the other add-ons' status lines fresh again within 5 minutes
FRESH_S = 300
BIG = {"NQ": (10, 50), "ES": (25, 100), "MNQ": (50, 200), "MES": (100, 500)}   # big trade / block sizes per root (contracts)
ROOTS = ("NQ", "ES", "MNQ", "MES")
HOOK_GAP_S = 55 * 60
GOLD = {"GC": "gold", "CL": "oil"}   # 1-minute history only, after NQ / ES, in this order
GOLD_MONTHS = {"GC": (2, 4, 6, 8, 12), "CL": tuple(range(1, 13))}    # the months that lead the volume (gold: October never does)
GOLD_FROM = "2021-10-01"             # two weeks before the first judged day (the day test looks 14 sessions back)
GOLD_GIVE_UP = 6                     # hourly runs without one new answer: gold / oil is left as it is
BOT_NAME, BOT_MAIL = "olympus-export", "export@olympus.invalid"   # commit identity: never the PC's git user / the owner's email


def work_dir() -> str:
    return os.environ.get("EXPORT_ALL_DIR") or os.path.join(ROOT, "data", "export_all")


def tiny_path() -> str:
    return os.path.join(ROOT, "data", "export_all_tiny.json")


# ------------------------------------------------------------------------------------------------ small helpers
def _read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def _write_json(path, obj) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, sort_keys=True)
    from engine.fsutil import replace as _rep
    _rep(tmp, path)


def _write_bytes(path, b: bytes) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(b)
    from engine.fsutil import replace as _rep
    _rep(tmp, path)


def gz_bytes(raw: bytes) -> bytes:
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0, compresslevel=9) as g:
        g.write(raw)
    return buf.getvalue()


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def rows_of(path: str) -> int | None:
    """Data rows of a .csv / .csv.gz (lines minus the header); None for anything else."""
    try:
        if path.endswith(".csv.gz") or path.endswith(".csv"):
            op = gzip.open if path.endswith(".gz") else open
            n = 0
            with op(path, "rb") as fh:
                for _ in fh:
                    n += 1
            return max(0, n - 1)
    except Exception:  # noqa: BLE001
        return None
    return None


def free_gb(path: str) -> float:
    try:
        p = path
        while p and not os.path.exists(p):
            p = os.path.dirname(p)
        return shutil.disk_usage(p or ROOT).free / 1e9
    except Exception:  # noqa: BLE001
        return 0.0


def dir_bytes(path: str) -> int:
    n = 0
    for dp, _dn, fn in os.walk(path):
        for f in fn:
            try:
                n += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return n


_USER_RX = re.compile(r"(?i)([A-Z]:[\\/]+(?:Users|Documents and Settings)[\\/]+)[^\\/\"',;\s]+")
_HOME_RX = re.compile(r"(/home/|/Users/)[^/\"',;\s]+")


def scrub(text: str) -> str:
    """No PC paths (they carry the Windows user name) in anything pushed or posted."""
    t = str(text or "")
    for p, name in ((ROOT, "<bot>"), (os.path.expanduser("~"), "<home>")):
        if p and len(p) > 3:
            t = t.replace(p, name).replace(p.replace("\\", "\\\\"), name).replace(p.replace("\\", "/"), name)
    t = _USER_RX.sub(r"\1<user>", t)
    return _HOME_RX.sub(r"\1<user>", t)


def in_freeze(now: float) -> bool:
    """01:50-16:00 ET on a weekday: the bot trades; nothing heavy, nothing that touches NinjaTrader."""
    e = dt.datetime.fromtimestamp(float(now), ET)
    m = e.hour * 60 + e.minute
    return e.weekday() < 5 and 110 <= m < 960


def freeze_starts_in(now: float) -> float:
    """Seconds until the next 01:50 ET weekday freeze (a weekend / evening run stops starting new work 10 minutes before)."""
    e = dt.datetime.fromtimestamp(float(now), ET)
    for add in range(0, 8):
        d = (e + dt.timedelta(days=add)).date()
        if d.weekday() >= 5:
            continue
        start = dt.datetime(d.year, d.month, d.day, 1, 50, tzinfo=ET).timestamp()
        if start > now:
            return start - now
    return 7 * 86400.0


def bulk_tag(rid: str, body: str) -> str:
    """= LE_HistoryGuard.BulkTag: first 16 hex of SHA-256("LE_BULK_V1\\n" + id + "\\n" + body)."""
    return hashlib.sha256(("LE_BULK_V1\n" + rid + "\n" + body).encode("utf-8")).hexdigest()[:16]


# ------------------------------------------------------------------------------------------------ context (swappable in tests)
class Ctx:
    """Everything that touches the outside world. Tests swap these; the CLI uses the real ones. remote_url / visibility can only
    be changed from Python (no CLI flag, no environment variable): the real run always pushes to REPO_URL after the API said
    PRIVATE + the owner's repo."""

    def __init__(self, root=ROOT, work=None, nt="auto", now=None, sleep=None, flat=None, say=None, interactive=False,
                 remote_url=None, visibility=None, api=None, credential=None, git="git", budget_s=3000.0, hist_dirs=None,
                 tick_dir=None, depth_dir=None, chronos_dir=None, pcdays_dir=None, run_verdict=None, free=None, token_file=None):
        self.root = root
        self.work = work or work_dir()
        if nt == "auto":
            from engine.tickrec import nt_dir
            nt = nt_dir()
        self.nt = nt
        self.now = now or time.time
        self.sleep = sleep or time.sleep
        self.flat = flat or _files_flat
        self.say = say or (lambda t: print(t, flush=True))
        self.interactive = interactive
        self.remote_url = remote_url or REPO_URL
        self.real_remote = remote_url is None
        self._visibility = visibility
        self._api = api
        self._credential = credential
        self._token_file = token_file         # tests: a callable -> the token file's token (None = none saved)
        self.git_bin = git
        self.token = None
        self.token_src = ""                   # which sign-in stage_auth kept: gcm / gcm-any / token ("" = none yet)
        self.deadline = self.now() + float(budget_s)
        self.hist_nq, self.hist_es = hist_dirs or (os.path.join(root, "data", "nt_hist"), os.path.join(root, "data", "nt_hist_es"))
        self.hist_gold = {r: os.path.join(os.path.dirname(self.hist_nq), "nt_hist_" + r.lower()) for r in GOLD}
        self.tick_dir = tick_dir or os.path.join(root, "data", "ticks")
        self.depth_dir = depth_dir or os.path.join(root, "data", "depth")
        self.chronos_dir = chronos_dir or _chronos_dir(root)
        self.pcdays_dir = pcdays_dir or os.path.join(root, "logs", "datapipe", "days")
        self.run_verdict = run_verdict or _run_verdict
        self.free = free or free_gb

    # -------------------------------------------------------------- time budget
    def left(self) -> float:
        n = self.now()
        return min(self.deadline - n, freeze_starts_in(n) - 600)

    # -------------------------------------------------------------- GitHub API
    def api(self, method, path, body=None):
        if self._api:
            return self._api(method, path, body, self.token)
        return _http_api(method, path, body, self.token)

    def visibility_ok(self) -> tuple:
        """(ok, why) right before a push: the repo answers, is PRIVATE and belongs to the owner. Fails closed."""
        if self._visibility is not None:
            try:
                return (True, "") if self._visibility() else (False, "the data repo is not private: refused")
            except Exception:  # noqa: BLE001
                return False, "visibility check failed"
        if not self.real_remote:
            return False, "unknown remote"
        st, j = self.api("GET", f"/repos/{DATA_REPO}")
        if st in (403, 404):
            return False, _repo_access_words(self.token_src, st)
        if st != 200 or not isinstance(j, dict):
            return False, f"GitHub did not answer for the data repo ({st}{': ' + NET_ERR['why'] if st == 0 and NET_ERR.get('why') else ''})"
        if j.get("private") is not True:
            return False, "the data repo is PUBLIC: nothing pushed (make it private on GitHub, then click again)"
        if str((j.get("owner") or {}).get("login", "")).lower() != OWNER or str(j.get("full_name", "")).lower() != DATA_REPO:
            return False, "the data repo is not the owner's: refused"
        return True, ""

    # -------------------------------------------------------------- git
    def git_env(self) -> dict:
        e = dict(os.environ)
        e.update({"GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never", "GIT_AUTHOR_NAME": BOT_NAME, "GIT_AUTHOR_EMAIL": BOT_MAIL,
                  "GIT_COMMITTER_NAME": BOT_NAME, "GIT_COMMITTER_EMAIL": BOT_MAIL, "GIT_ASKPASS": "", "SSH_ASKPASS": "",
                  "LC_ALL": "C"})
        for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
            e.pop(k, None)
        if self.token and self.real_remote:
            from engine import gh_auth
            urls = [REPO_URL, REPO_URL[:-4]]
            e2 = gh_auth.git_env(e, token=self.token, urls=urls)
            if e2:
                e = e2
        return e

    def git(self, *args, inp: bytes | None = None, timeout: float = 120, env_extra: dict | None = None) -> tuple:
        """(returncode, stdout text, stderr text) in the staging repo; never raises; output redacted."""
        gd = os.path.join(self.work, "stage.git")
        env = self.git_env()
        if env_extra:
            env.update(env_extra)
        cmd = [self.git_bin, "--git-dir", gd] + [str(a) for a in args]
        try:
            from engine.heartbeat import _run_cmd
            r = _run_cmd(cmd, cwd=self.work, inp=inp, timeout=timeout, env=env)
            out, err, rc = (r.stdout or b"").decode("utf-8", "replace"), (r.stderr or b"").decode("utf-8", "replace"), r.returncode
            if r.timed_out:
                rc, err = 124, "timed out"
        except Exception as e:  # noqa: BLE001
            return 1, "", e.__class__.__name__
        try:
            from engine import gh_auth
            out, err = gh_auth.redact(out, self.token), gh_auth.redact(err, self.token)
        except Exception:  # noqa: BLE001
            pass
        return rc, out.strip(), err.strip()


def _chronos_dir(root) -> str:
    j = _read_json(os.path.join(root, "data", "chronos.json"), {}) or {}
    return os.environ.get("CHRONOS_DIR") or (j.get("dir") if isinstance(j, dict) else None) or os.path.join(root, "data", "chronos")


def _files_flat() -> str | None:
    """None = flat (no open leg in any account file); else why not. Fails closed."""
    try:
        from engine.autoupdate import files_flat_reason
        return files_flat_reason()
    except Exception as e:  # noqa: BLE001
        return f"flat check failed ({e.__class__.__name__})"


NET_ERR = {"why": ""}     # 12-22: why GitHub gave NO answer (status 0), shown in the window instead of a bare "(0)"
_CURL = None              # tests: a fake curl runner (cmd list) -> (returncode, stdout bytes, stderr bytes, body bytes)


def _scrub(text, token=None) -> str:
    """One short public-safe line: no token, no Windows path, no user folder."""
    t = str(text or "")
    if token:
        t = t.replace(token, "***")
    t = re.sub(r"(gh[pousr]_|github_pat_)[A-Za-z0-9_]+", "***", t)
    t = re.sub(r"[A-Za-z]:\\[^\s'\"]*", "<path>", t)
    return " ".join(t.split())[:140]


def _urllib_api(method, path, body, token, context=None):
    """(status, json, why). status 0 = no HTTP answer at all (network, TLS, proxy, timeout); why says which."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "olympus-export")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30, context=context) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else None), ""
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"null"), ""
        except Exception:  # noqa: BLE001
            return e.code, None, ""
    except Exception as e:  # noqa: BLE001
        return 0, None, _scrub(f"{e.__class__.__name__}: {e}", token)


def _curl_bin():
    if os.name == "nt":
        p = os.path.join(os.environ.get("SystemRoot") or r"C:\Windows", "System32", "curl.exe")
        if os.path.isfile(p):
            return p
    return shutil.which("curl")


def _curl_api(method, path, body, token):
    """(status, json, why) through curl (Windows 10/11 ship curl.exe; it uses Windows' own TLS, which fetches a missing root
    certificate by itself, where Python's TLS cannot). The token goes in a header FILE in a private temp folder, never on the
    command line; the folder is removed at once. Never raises."""
    import tempfile
    cb = _curl_bin() if _CURL is None else "curl"
    if not cb:
        return 0, None, "no curl on this PC"
    d = tempfile.mkdtemp(prefix="oly_gh_")
    try:
        hdr, out, bod = os.path.join(d, "h.txt"), os.path.join(d, "o.json"), os.path.join(d, "b.json")
        lines = ["Authorization: Bearer " + token, "Accept: application/vnd.github+json", "User-Agent: olympus-export"]
        cmd = [cb, "-sS", "--max-time", "30", "-X", method, "-H", "@" + hdr, "-o", out, "-w", "%{http_code}"]
        if body is not None:
            lines.append("Content-Type: application/json")
            with open(bod, "wb") as f:
                f.write(json.dumps(body).encode())
            cmd += ["--data-binary", "@" + bod]
        with open(hdr, "w", encoding="ascii", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
        cmd.append(API + path)
        if _CURL is not None:
            rc, so, se, raw = _CURL(cmd)
        else:
            kw = {"creationflags": 0x08000000} if os.name == "nt" else {}     # CREATE_NO_WINDOW
            r = subprocess.run(cmd, capture_output=True, timeout=60, **kw)
            rc, so, se = r.returncode, r.stdout, r.stderr
            try:
                with open(out, "rb") as f:
                    raw = f.read()
            except OSError:
                raw = b""
        try:
            st = int((so or b"0").decode("ascii", "replace").strip()[-3:] or 0)
        except ValueError:
            st = 0
        if not st:
            return 0, None, _scrub(f"curl exit {rc}: {(se or b'').decode('utf-8', 'replace')}", token)
        try:
            return st, (json.loads(raw) if raw else None), ""
        except ValueError:
            return st, None, ""
    except Exception as e:  # noqa: BLE001
        return 0, None, _scrub(f"curl {e.__class__.__name__}: {e}", token)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _http_api(method, path, body, token):
    """(status, json) from api.github.com; never raises; the token only in the Authorization header (or curl's header file).
    12-22 (owner's PC, EXPORT_ALL said "GitHub said 0"): Python got NO answer from GitHub (most likely Python's TLS on Windows
    missing GitHub's root certificate; git and the browser use Windows' own). Then: Python with certifi's roots if installed,
    then Windows' curl.exe. The reason of a final no-answer is kept in NET_ERR for the window."""
    if not token:
        return 0, None
    st, j, why = _urllib_api(method, path, body, token)
    if st:
        NET_ERR["why"] = ""
        return st, j
    whys = [why]
    try:
        import ssl
        import certifi    # optional
        st, j, w2 = _urllib_api(method, path, body, token, context=ssl.create_default_context(cafile=certifi.where()))
        if st:
            NET_ERR["why"] = ""
            return st, j
        whys.append("certifi: " + w2)
    except Exception:  # noqa: BLE001
        pass
    st, j, w3 = _curl_api(method, path, body, token)
    if st:
        NET_ERR["why"] = ""
        return st, j
    whys.append(w3)
    NET_ERR["why"] = _scrub("; ".join(w for w in whys if w))
    return 0, None


# ------------------------------------------------------------------------------------------------ state
def load_state(ctx) -> dict:
    s = _read_json(os.path.join(ctx.work, "state.json"), {}) or {}
    s.setdefault("v", 1)
    s.setdefault("stages", {})
    s.setdefault("of", {})
    s.setdefault("files", {})
    return s


def save_state(ctx, s) -> None:
    try:
        _write_json(os.path.join(ctx.work, "state.json"), s)
    except Exception:  # noqa: BLE001
        pass


def mark(s, stage, st, why="", now=None):
    s["stages"][stage] = {"st": st, "why": scrub(why)[:300], "t": int(now or time.time())}


class Lock:
    """One run at a time (the click and the hook): a lock file with the pid, stale after 3 h."""

    def __init__(self, ctx):
        self.p = os.path.join(ctx.work, "run.lock")
        self.ok = False
        self.now = ctx.now

    def __enter__(self):
        os.makedirs(os.path.dirname(self.p), exist_ok=True)
        for _ in range(2):
            try:
                fd = os.open(self.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                with os.fdopen(fd, "w") as fh:
                    fh.write(json.dumps({"pid": os.getpid(), "t": self.now()}))
                self.ok = True
                return self
            except FileExistsError:
                d = _read_json(self.p, {}) or {}
                alive = False
                try:
                    from engine.learn_loop import _pid_alive
                    alive = bool(_pid_alive(d.get("pid")))
                except Exception:  # noqa: BLE001
                    pass
                if not alive or self.now() - float(d.get("t") or 0) > 8 * 3600:    # a live holder keeps it (red team)
                    try:
                        os.remove(self.p)
                    except OSError:
                        return self
                    continue
                return self
        return self

    def __exit__(self, *a):
        if self.ok:
            try:
                os.remove(self.p)
            except OSError:
                pass


# ------------------------------------------------------------------------------------------------ 1. sign-in
def _fill(ctx, inp: bytes, interactive: bool):
    """One `git credential fill` -> the saved password (token) or None. In memory only."""
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "1" if interactive else "0"
    env["GCM_INTERACTIVE"] = "auto" if interactive else "never"
    try:
        from engine.heartbeat import _run_cmd    # holds its timeout on Windows even while GCM keeps the pipes (red team)
        r = _run_cmd([ctx.git_bin, "credential", "fill"], inp=inp, timeout=900 if interactive else 60, env=env)
        if r.returncode == 0:
            for ln in (r.stdout or b"").decode("utf-8", "replace").splitlines():
                if ln.startswith("password="):
                    return ln[len("password="):].strip() or None
    except Exception:  # noqa: BLE001
        pass
    return None


def credential(ctx, interactive: bool) -> tuple:
    """(token | None, source, why). Git Credential Manager's saved GitHub sign-in (asked through `git credential fill`, the
    window / device code only when interactive and none is saved), then the token file of engine/gh_auth. In memory only."""
    if ctx._credential is not None:
        return ctx._credential(interactive)
    # the owner's sign-in first (username=OWNER), never another saved one unasked
    tok = _fill(ctx, f"protocol=https\nhost=github.com\nusername={OWNER}\n\n".encode(), interactive)
    if tok:
        return tok, "gcm", ""
    # 12-22 21:50 ET on the PC: `git credential fill` without a user name found the saved sign-in, the one above did not (GCM
    # kept it under no / another user name). Take it only after GitHub says it IS the owner (stage_auth checks the login).
    tok = _fill(ctx, b"protocol=https\nhost=github.com\n\n", False)
    if tok:
        return tok, "gcm-any", ""
    try:
        from engine import gh_auth
        t2 = gh_auth.load_token()
        if t2:
            return t2, "token", ""
    except Exception:  # noqa: BLE001
        pass
    return None, "", "no GitHub sign-in on this PC yet"


def _reject(ctx, tok) -> None:
    """Tell GCM a saved sign-in is dead (it forgets it), so the next interactive fill opens the GitHub window. Never raises."""
    if ctx._credential is not None:
        return
    try:
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
        from engine.heartbeat import _run_cmd
        _run_cmd([ctx.git_bin, "credential", "reject"],
                 inp=f"protocol=https\nhost=github.com\nusername={OWNER}\npassword={tok}\n\n".encode(), timeout=60, env=env)
    except Exception:  # noqa: BLE001
        pass


def _approve(ctx, tok) -> None:
    """Tell GCM the sign-in worked (it keeps it). Never raises."""
    if ctx._credential is not None:
        return
    try:
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
        from engine.heartbeat import _run_cmd
        _run_cmd([ctx.git_bin, "credential", "approve"],
                 inp=f"protocol=https\nhost=github.com\nusername={OWNER}\npassword={tok}\n\n".encode(), timeout=60, env=env)
    except Exception:  # noqa: BLE001
        pass


TOKEN_URL = "github.com/settings/personal-access-tokens"
SRC_WORDS = {"gcm": "GCM sign-in", "gcm-any": "GCM sign-in", "token": "token file", "window": "GitHub window"}


def _token_file(ctx):
    """The token file of engine/gh_auth (the "Olympus PC" token the PC already uses for update / control pushes), or None.
    In memory only, never printed, never raises. A test that swaps credential() alone reads no real file."""
    try:
        if ctx._token_file is not None:
            return ctx._token_file() or None
        if ctx._credential is not None:
            return None
        from engine import gh_auth
        return gh_auth.load_token() or None
    except Exception:  # noqa: BLE001
        return None


def _who(ctx, tok) -> tuple:
    """(status, json, owner_ok) of GET /user with this token (set as ctx.token)."""
    ctx.token = tok
    st, j = ctx.api("GET", "/user")
    ok = st == 200 and isinstance(j, dict) and str(j.get("login", "")).lower() == OWNER
    return st, j, ok


def _verdict(st, j) -> str:
    if st == 200 and isinstance(j, dict):
        return f"another GitHub account (not {OWNER})"
    return f"refused {st}"


def _repo_access_words(src, st) -> str:
    """Plain words when the sign-in itself works but GitHub hides (404) or refuses (403) the private data repo."""
    how = "hides" if st == 404 else "refuses"
    if src == "token":
        return (f"The token file works, but GitHub {how} the private repo {DATA_REPO} ({st}): the Olympus PC token lacks access to "
                f"{REPO_NAME}: add it at {TOKEN_URL} (Repository access + Contents: Read and write"
                + ("; no repo yet = create it Private at github.com/new)" if st == 404 else ")"))
    return (f"The saved sign-in works, but GitHub {how} the private repo {DATA_REPO} ({st}): run tools/bat/EXPORT_ALL.bat at "
            f"the PC and sign in as {OWNER}")


def _auth_fail(tried) -> str:
    """The failure line, led by exactly which sources were tried (the phone post shows its first 34 characters), then the ONE
    fix. Under 300 characters (mark() keeps 300). Never a token."""
    head = "Tried: " + "; ".join(f"{SRC_WORDS.get(k, k)} = {v}" for k, v in tried) + ". Nothing pushed. "
    tf = next((v for k, v in tried if k == "token"), "none saved")
    if tf.startswith("refused") or tf.startswith("same token"):
        fix = f"Fix: the Olympus PC token is expired or revoked: renew it at {TOKEN_URL} and save it with tools/bat/GITHUB_TOKEN.bat"
    elif tf.startswith("another"):
        fix = f"Fix: make the Olympus PC token as {OWNER} at {TOKEN_URL} and save it with tools/bat/GITHUB_TOKEN.bat"
    else:
        fix = f"Fix: run tools/bat/EXPORT_ALL.bat at the PC and sign in as {OWNER}"
    return head + fix


def stage_auth(ctx, s) -> tuple:
    ctx.token_src = ""
    tok, src, why = credential(ctx, False)
    if not tok and ctx.interactive:
        ctx.say("  [..]   GitHub sign-in: a GitHub window opens (once). Sign in as " + OWNER
                + " (pick the browser, or 'device code' and type the code it shows on github.com/login/device).")
        tok, src, why = credential(ctx, True)
    if not tok:
        return "fail", ("No GitHub sign-in on this PC yet (tried: GCM sign-in = none saved; token file = none saved): run "
                        "tools/bat/EXPORT_ALL.bat again at the PC and finish the GitHub window")
    st, j, ok = _who(ctx, tok)
    if st == 0:
        # 12-22: NO answer from GitHub is not a dead sign-in: keep the saved one (never 'reject' it, never swap to another
        # credential) and say why
        ctx.token = None
        return "fail", ("GitHub did not answer this PC (" + (NET_ERR.get("why") or "no answer") + "). Your GitHub sign-in was kept. "
                        "Check the internet, then run tools/bat/EXPORT_ALL.bat again; still the same = send Claude a photo of this window")
    first, seen, tried = (st, j), {tok}, []
    if not ok:
        # 12-23 16:20 ET on the PC (hook run): GitHub refused the Git Credential Manager sign-in and the export failed without
        # trying the token file the PC already has (the "Olympus PC" token of update / control pushes). Try it next, both runs.
        if src == "token":
            tried = [("gcm", "none saved"), ("token", _verdict(st, j))]
        else:
            tried = [(src, _verdict(st, j))]
            t2 = _token_file(ctx)
            if not t2:
                tried.append(("token", "none saved"))
            elif t2 in seen:
                tried.append(("token", "same token, " + _verdict(st, j)))
            else:
                seen.add(t2)
                st2, j2, ok2 = _who(ctx, t2)
                if st2 == 0:
                    ctx.token = None
                    return "fail", (f"GCM sign-in = {_verdict(st, j)}, then GitHub did not answer this PC for the token file ("
                                    + (NET_ERR.get("why") or "no answer") + "). Your token file was kept. Check the internet, then "
                                    "run tools/bat/EXPORT_ALL.bat again; still the same = send Claude a photo of this window")
                if ok2:
                    tok, src, st, j, ok = t2, "token", st2, j2, True
                else:
                    tried.append(("token", _verdict(st2, j2)))
    if not ok and first[0] != 200 and ctx.interactive:
        # 2026-12-21 17:15 ET: a DEAD saved sign-in (GitHub said 401) was found first, so the window above never opened, and the
        # owner's menu-14 sign-in could not replace it (it fetches the PUBLIC code repo: GitHub asks no login). At the PC (and
        # the token file did not work either): forget the dead one and open the GitHub window now.
        if src == "gcm" and first[0] in (401, 403):
            _reject(ctx, tok)
        ctx.say(f"  [..]   The saved GitHub sign-in is old (GitHub said {first[0]}): a GitHub window opens now. Sign in as " + OWNER
                + " (pick the browser, or 'device code' and type the code it shows on github.com/login/device).")
        tok2, src2, _why2 = credential(ctx, True)
        if tok2 and tok2 not in seen:
            seen.add(tok2)
            st, j, ok = _who(ctx, tok2)
            if st == 0:
                ctx.token = None
                return "fail", ("GitHub did not answer this PC after the sign-in (" + (NET_ERR.get("why") or "no answer")
                                + "): run tools/bat/EXPORT_ALL.bat again; still the same = send Claude a photo of this window")
            if ok:
                tok, src = tok2, src2
            else:
                tried.append(("window", _verdict(st, j)))
        else:
            tried.append(("window", "no new sign-in"))
    if not ok:
        ctx.token = None
        return "fail", _auth_fail(tried)
    ctx.token, ctx.token_src = tok, src
    if src in ("gcm", "gcm-any"):
        _approve(ctx, tok)          # gcm-any: now kept under the owner's name too, found first next time
    s["auth"] = {"src": src, "t": int(ctx.now())}
    note = f"; saved sign-in: {_verdict(*first)}" if src == "token" and tried else ""
    return "done", "GitHub sign-in OK (" + ("saved sign-in" if src in ("gcm", "gcm-any") else "token file") + note + ")"


# ------------------------------------------------------------------------------------------------ 2. the private repo
def stage_repo(ctx, s) -> tuple:
    if not ctx.real_remote:
        ok, why = ctx.visibility_ok()
        return ("done", "test remote") if ok else ("fail", why)
    st, j = ctx.api("GET", f"/repos/{DATA_REPO}")
    if st == 404:
        cs, cj = ctx.api("POST", "/user/repos", {"name": REPO_NAME, "private": True, "has_issues": False, "has_wiki": False,
                                                 "has_projects": False, "auto_init": False,
                                                 "description": "Olympus market data export (private, tools/export_all.py)"})
        if cs not in (200, 201):
            if ctx.token_src == "token":    # a fine-grained token sees 404 for a repo it was not given (and cannot create one)
                return "fail", _repo_access_words("token", 404)
            return "fail", f"could not create the private data repo ({cs}): the sign-in may lack the repo right"
        ctx.say("  [OK]   Created the PRIVATE repo " + DATA_REPO)
    elif st == 403:
        return "fail", _repo_access_words(ctx.token_src, 403)
    elif st != 200:
        return "fail", f"GitHub did not answer for the data repo ({st})"
    ok, why = ctx.visibility_ok()
    if not ok:
        s["refused_public"] = int(ctx.now())
        return "fail", why
    return "done", DATA_REPO + " is private"


# ------------------------------------------------------------------------------------------------ 3. NinjaTrader add-on
def _status_line(path: str) -> tuple:
    """(build or '', mtime) of a status line file; (None, 0) without one."""
    try:
        m = os.path.getmtime(path)
        line = open(path, encoding="utf-8", errors="replace").read().strip()
    except OSError:
        return None, 0.0
    v = ""
    for part in line.split(","):
        if part.startswith("v="):
            v = part[2:].strip()
    return v, m


def guard_dest(nt: str) -> str:
    return os.path.join(nt, "bin", "Custom", "AddOns", GUARD)


def others_fresh(ctx, after: float = 0.0) -> dict:
    """{add-on: build} of our other add-ons whose status line was written in the last 5 minutes (and after `after`)."""
    from engine import ns_sync
    out = {}
    now = ctx.now()
    for name in OTHER_ADDONS:
        for rel in ns_sync.SPEC.get(name, ("", ()))[1]:
            v, m = _status_line(os.path.join(ctx.nt, rel))
            if v is not None and now - m <= FRESH_S and m > after:
                out[name] = v
    return out


def guard_proof(ctx, want: str, after: float = 0.0) -> bool:
    v, m = _status_line(os.path.join(ctx.nt, GUARD_STATUS))
    return v == want and ctx.now() - m <= FRESH_S and m >= after


def gate(ctx) -> str | None:
    """None = NinjaTrader / heavy work allowed now; else why not (queued for the hook)."""
    if in_freeze(ctx.now()):
        return "trading hours (01:50-16:00 ET): queued for tonight"
    why = ctx.flat()
    if why:
        return "not flat (" + scrub(str(why))[:80] + "): queued"
    return None


def market_closed(now: float) -> bool:
    """CME index futures closed: weekdays 16:10-17:40 ET (the daily break is 17:00-18:00; no bot entry window then), Friday from
    16:10 ET, Saturday, Sunday before 17:40 ET. Only then is NinjaScript recompiled (a compile reloads every add-on, LE_Bridge too:
    red team 2026-12-21, ATLAS has an evening / Asia mode that trades 18:00-02:00 ET)."""
    e = dt.datetime.fromtimestamp(float(now), ET)
    m = e.hour * 60 + e.minute
    wd = e.weekday()
    if wd == 5:
        return True
    if wd == 6:
        return m < 17 * 60 + 40
    if wd == 4:
        return m >= 16 * 60 + 10
    return 16 * 60 + 10 <= m < 17 * 60 + 40


def nt_gate(ctx, room_s: float) -> str | None:
    """None = a NinjaScript compile (or the heavy verdict) may start now and finish inside the closed market."""
    now = ctx.now()
    if not market_closed(now) or not market_closed(now + room_s):
        return "only while the market is closed (weekdays 16:10-17:40 ET, Friday evening, Saturday, Sunday before 17:40 ET): queued"
    why = ctx.flat()
    if why:
        return "not flat (" + scrub(str(why))[:80] + "): queued"
    if ctx.left() < room_s:
        return "not enough time left in this run: queued"
    return None


def _rollback(ctx, rec: dict, want: str) -> str | None:
    """Take the unproven add-on out again: the owner's OLDER copy goes back (never a copy of this same build), else the file is
    deleted. -> None when done, else why not."""
    from engine import ns_sync
    from engine.fsutil import replace as _rep
    dst = guard_dest(ctx.nt)
    prev = os.path.join(ctx.work, GUARD + ".prev")
    try:
        ptxt = open(prev, encoding="utf-8", errors="replace").read() if (rec.get("had") and os.path.exists(prev)) else None
        if ptxt is not None and ns_sync.build_id(ptxt) != want:
            shutil.copyfile(prev, dst + ".le_new")
            _rep(dst + ".le_new", dst)
        elif os.path.exists(dst):
            os.remove(dst)
        rec.pop("pending", None)
        rec.update(failed=want, removed=int(ctx.now()))
        return None
    except OSError as e:
        return e.__class__.__name__


def stage_nt(ctx, s) -> tuple:
    from engine import ns_sync
    if not ctx.nt or not os.path.isdir(ctx.nt):
        return "skip", "no NinjaTrader folder on this computer"
    src = open(GUARD_SRC, encoding="utf-8").read()
    want = ns_sync.build_id(src)
    if ns_sync.stamped(src) != want:
        return "fail", "LE_HistoryGuard.cs build id not stamped (Claude: re-stamp it)"
    rec = s.setdefault("nt", {})
    if guard_proof(ctx, want):
        rec.update(proven=want, t=int(ctx.now()))
        rec.pop("pending", None)
        return "done", "LE_HistoryGuard runs in NinjaTrader (build " + want + ")"
    if rec.get("pending"):                 # a run that stopped while waiting (window closed, reboot): take the file out FIRST
        why = _rollback(ctx, rec, rec["pending"])
        save_state(ctx, s)
        if why:
            return "fail", f"an unproven LE_HistoryGuard is still in AddOns and could not be removed ({why}): delete it from AddOns, F5"
        return "fail", "the last install stopped before its proof: LE_HistoryGuard was removed again; click again in the evening"
    if rec.get("failed") == want and not ctx.interactive:
        return "fail", "LE_HistoryGuard did not compile last time: removed; the hook does not retry (click again to retry)"
    g = nt_gate(ctx, COMPILE_WAIT_S + ROLLBACK_WAIT_S + 600)
    if g:
        return "queued", g
    before = others_fresh(ctx)
    if not before:
        return "queued", "NinjaTrader is not running (no LE add-on status line in the last 5 minutes): queued"
    dst = guard_dest(ctx.nt)
    prev = os.path.join(ctx.work, GUARD + ".prev")
    os.makedirs(ctx.work, exist_ok=True)
    had = False
    if os.path.exists(dst):
        old = open(dst, encoding="utf-8", errors="replace").read()
        if ns_sync.build_id(old) != want:  # a copy of THIS build is a leftover, never "the previous good copy"
            shutil.copyfile(dst, prev)
            had = True
    if not had and os.path.exists(prev):
        os.remove(prev)
    if ctx.interactive and rec.get("failed"):
        ctx.say("  [..]   Last time NinjaTrader did not compile it by itself. Now, in NinjaTrader: New > NinjaScript Editor > press F5 once.")
    why = ctx.flat()                       # flat again right before the copy
    if why:
        return "queued", "not flat (" + scrub(str(why))[:80] + "): queued"
    t0 = ctx.now()
    rec.update(pending=want, copied=int(t0), build=want, had=had)
    save_state(ctx, s)                     # BEFORE the copy: a cut run is rolled back by the next one
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(GUARD_SRC, dst + ".le_new")
    from engine.fsutil import replace as _rep
    _rep(dst + ".le_new", dst)
    ctx.say(f"  [..]   History add-on copied into NinjaTrader: waiting up to {COMPILE_WAIT_S // 60} min for it to compile and start "
            "(leave this window open) ...")
    end = t0 + COMPILE_WAIT_S
    try:
        while ctx.now() < end:
            if guard_proof(ctx, want, after=t0 - 1):
                rec.update(proven=want, t=int(ctx.now()), failed=None)
                rec.pop("pending", None)
                return "done", f"LE_HistoryGuard compiled and runs (build {want}, {int(ctx.now() - t0)} s)"
            ctx.sleep(10)
    except BaseException:                  # the window closed / Ctrl+C while waiting: out again before leaving
        _rollback(ctx, rec, want)
        save_state(ctx, s)
        raise
    # no proof: take it out again so a bad compile can never block LE_TickRec / LE_Feed / LE_BarFeed / LE_Bridge
    t1 = ctx.now()
    why = _rollback(ctx, rec, want)
    save_state(ctx, s)
    if why:
        return "fail", f"LE_HistoryGuard did not compile AND could not be removed ({why}): delete it from AddOns, F5"
    end = t1 + ROLLBACK_WAIT_S
    after = {}
    while ctx.now() < end:
        after = others_fresh(ctx, after=t1)
        if all(k in after for k in before):
            break
        ctx.sleep(10)
    stale = [k for k in before if k not in after]
    if stale:
        return "fail", ("LE_HistoryGuard did not start within 10 min: removed again, but " + ", ".join(stale)
                        + " did not write a fresh status line after that: check NinjaTrader (New > NinjaScript Editor > F5)")
    return "fail", ("LE_HistoryGuard did not start within 10 min (NinjaTrader may not compile by itself on this PC): removed "
                    "again; " + ", ".join(sorted(before)) + " run normally. Click again in the evening and press F5 in NinjaTrader "
                    "when asked, or use the manual export (docs/EXPORT_ALL.md)")


# ------------------------------------------------------------------------------------------------ 4. the 1-minute history
def contracts(path: str = DATA_REQUEST) -> list:
    """DATA_REQUEST.md section 6: [{contract, nt_name, download_from, download_to}] (the single source of truth)."""
    txt = open(path, encoding="utf-8").read()
    m = re.search(r"```json\s*(\{.*?\})\s*```", txt, re.S)
    return list(json.loads(m.group(1))["contracts"])


def chunks(a: str, b: str, days: int = CHUNK_DAYS) -> list:
    d0, d1 = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    out = []
    while d0 <= d1:
        e = min(d1, d0 + dt.timedelta(days=days - 1))
        out.append((d0.isoformat(), e.isoformat()))
        d0 = e + dt.timedelta(days=1)
    return out


def bulk_lines(with_es: bool = True) -> list:
    """Newest NQ contract first (if the server stops short, the newest years still come), then the same ES contracts."""
    cs = list(reversed(contracts()))
    out = []
    for root in (("NQ", "ES") if with_es else ("NQ",)):
        for c in cs:
            name = root + " " + c["nt_name"].split(" ", 1)[1]
            for a, b in chunks(c["download_from"], c["download_to"]):
                out.append(f"{name},{a},{b}")
    return out


def answer_base(line: str) -> str:
    name, a, b = line.split(",")
    root, mmyy = name.split(" ")
    return f"{root}_{mmyy}_{a}_{b}_1m"


def _answered(ctx, line: str) -> bool:
    b = os.path.join(ctx.nt, "le_chronos", "bulk", answer_base(line))
    return os.path.exists(b + ".csv") or os.path.exists(b + ".none")


def write_bulk(ctx, lines: list) -> bool:
    """le_chronos\\bulk_requests.txt (only when its lines change; the add-on rereads it on change). -> written?"""
    p = os.path.join(ctx.nt, "le_chronos", "bulk_requests.txt")
    body = "\n".join(lines)
    if lines and all(_answered(ctx, x) for x in lines):
        return False                       # nothing left to ask (keeps the gold / oil request in place once NQ / ES are complete)
    try:
        old = open(p, encoding="utf-8").read().split("\n", 1)
        if len(old) == 2 and old[1].strip() == body.strip():
            return False
    except OSError:
        pass
    rid = "ex" + dt.datetime.fromtimestamp(ctx.now(), ET).strftime("%Y%m%d%H%M")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    _write_bytes(p, (f"v1bulk {rid} {bulk_tag(rid, body)}\n" + body + "\n").encode("utf-8"))
    return True


def _touch_bulk(ctx) -> None:
    """The add-on rebuilds its queue when the request file's time changes (it skips what is answered): re-asks dropped pieces."""
    p = os.path.join(ctx.nt, "le_chronos", "bulk_requests.txt")
    try:
        t = ctx.now()
        os.utime(p, (t, t))
    except OSError:
        pass


def hist_collect(ctx, lines: list) -> dict:
    """Bulk answers -> data/nt_hist/NQ_<MM-YY>_1m.csv (+ data/nt_hist_es/ES_...): per contract bars / pieces, honestly."""
    import pandas as pd
    bd = os.path.join(ctx.nt, "le_chronos", "bulk") if ctx.nt else ""
    rep = {}
    for ln in lines:
        name = ln.split(",")[0]
        r = rep.setdefault(name, {"pieces": 0, "csv": 0, "none": 0, "bars": 0, "first": None, "last": None, "files": []})
        r["pieces"] += 1
        base = os.path.join(bd, answer_base(ln))
        if bd and os.path.exists(base + ".csv"):
            r["csv"] += 1
            r["files"].append(base + ".csv")
        elif bd and os.path.exists(base + ".none"):
            r["none"] += 1
    for name, r in rep.items():
        files = r.pop("files")
        root, mmyy = name.split(" ")
        out_dir = ctx.hist_nq if root == "NQ" else ctx.hist_es
        out = os.path.join(out_dir, f"{root}_{mmyy}_1m.csv")
        if not files:
            continue
        sig = hashlib.sha256(json.dumps([(f, os.path.getsize(f), int(os.path.getmtime(f))) for f in files]).encode()).hexdigest()[:16]
        meta = out + ".sig"
        try:
            same = open(meta).read().strip() == sig and os.path.exists(out)
        except OSError:
            same = False
        if same:
            df = pd.read_csv(out, usecols=["time"])
        else:
            df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
            df = df.drop_duplicates("time", keep="last").sort_values("time")
            os.makedirs(out_dir, exist_ok=True)
            df.to_csv(out + ".tmp", index=False, lineterminator="\n")
            from engine.fsutil import replace as _rep
            _rep(out + ".tmp", out)
            open(meta, "w").write(sig)
        r["bars"] = int(len(df))
        if len(df):
            r["first"] = dt.datetime.fromtimestamp(int(df["time"].min()), ET).strftime("%Y-%m-%d")
            r["last"] = dt.datetime.fromtimestamp(int(df["time"].max()), ET).strftime("%Y-%m-%d")
    return rep


def hist_words(rep: dict, root: str = "NQ") -> str:
    xs = [(n, r) for n, r in rep.items() if n.startswith(root + " ")]
    if not xs:
        return "nothing yet"
    got = [f"{n.split(' ')[1]} {r['bars']:,}" for n, r in xs if r["bars"]]
    zero = [n.split(" ")[1] for n, r in xs if r["csv"] + r["none"] == r["pieces"] and not r["bars"]]
    w = f"{root}: " + (", ".join(got) if got else "no bars yet")
    if zero:
        w += f"; NONE from NinjaTrader's server for {', '.join(zero)}"
    return w


def retry_nones(ctx, s) -> int:
    """A '.none' that said 'no bars' (perhaps a passing server hiccup) is asked ONCE more after 3 days; 'unknown contract' stays."""
    bd = os.path.join(ctx.nt, "le_chronos", "bulk")
    done = set(s.get("none_retried") or [])
    n = 0
    for p in glob.glob(os.path.join(bd, "*.none")):
        b = os.path.basename(p)
        try:
            if b in done or ctx.now() - os.path.getmtime(p) < 3 * 86400 or "no 1-minute bars" not in open(p, errors="replace").read():
                continue
            os.remove(p)
            done.add(b)
            n += 1
        except OSError:
            pass
    s["none_retried"] = sorted(done)
    return n


def stage_hist(ctx, s) -> tuple:
    if not ctx.nt:
        return "skip", "no NinjaTrader folder on this computer"
    if in_freeze(ctx.now()):
        return "queued", "trading hours (01:50-16:00 ET): queued for tonight"
    nt = (s["stages"].get("nt") or {}).get("st")
    lines = bulk_lines()
    if nt == "done":
        if retry_nones(ctx, s):
            _touch_bulk(ctx)
        if write_bulk(ctx, lines):
            ctx.say(f"  [OK]   1-minute history asked: {len(lines)} pieces (NQ newest first, then ES); NinjaTrader answers one at a "
                    "time outside 02:00-16:05 ET")
    rep = hist_collect(ctx, lines)
    s["hist"] = {k: {kk: vv for kk, vv in v.items()} for k, v in rep.items()}
    _write_json(os.path.join(ctx.work, "hist_report.json"), rep)
    total = sum(r["pieces"] for r in rep.values())
    back = sum(r["csv"] + r["none"] for r in rep.values())
    s["hist_pct"] = round(100.0 * back / max(1, total))
    words = f"{back} of {total} pieces back ({hist_words(rep, 'NQ')})"
    if back >= total:
        return "done", words
    if nt == "done" and s.get("hist_back_last") == back:
        _touch_bulk(ctx)                   # no progress since the last run: the add-on re-reads the file (timed-out pieces again)
    s["hist_back_last"] = back
    if nt != "done":
        return ("fail" if nt == "fail" else "queued"), "waits for the history add-on; " + words
    return "wait", words


# ------------------------------------------------------------------------------------------------ 4b. gold and crude oil (after NQ / ES)
def gold_contracts(root: str, today: dt.date) -> list:
    """[(NinjaTrader name, first day, last day)], newest first: the weeks a contract can lead the volume, with both contracts there
    around every roll. Gold leaves a contract at the end of the month before delivery; crude about the 14th-20th of that month."""
    out = []
    for y in range(int(GOLD_FROM[:4]), today.year + 2):
        for i, m in enumerate(GOLD_MONTHS[root]):
            back = lambda k: ((y * 12 + m - 1 - k) // 12, (y * 12 + m - 1 - k) % 12 + 1)
            if root == "GC":
                pm = GOLD_MONTHS[root][i - 1]
                a, b = dt.date(*back((m - pm) % 12 + 1), 15), dt.date(y, m, 3)
            else:
                a, b = dt.date(*back(2), 8), dt.date(*back(1), 22)
            a = max(a, dt.date.fromisoformat(GOLD_FROM))
            if a <= b and a < today:
                out.append((f"{root} {m:02d}-{y % 100:02d}", a.isoformat(), b.isoformat()))
    return out[::-1]


def gold_lines(root: str, today: dt.date) -> list:
    """Whole pieces that lie in the past only: their names stay the same on every later run (the newest days follow within 2 weeks)."""
    return [f"{n},{a},{b}" for n, x, y in gold_contracts(root, today) for a, b in chunks(x, y) if b < today.isoformat()]


def gold_probe(lines: list) -> list:
    """The last piece of each of the 3 newest contracts: the test whether the data plan has this market at all."""
    last = {}
    for ln in lines:
        last[ln.split(",")[0]] = ln
    return list(last.values())[:3]


def guard_knows(roots=tuple(GOLD)) -> bool:
    """Does the LE_HistoryGuard we ship take these markets? (stage_nt's proof says that exactly this build runs.)"""
    try:
        m = re.search(r"string\[\] BulkRoots\s*=[^{]*\{([^}]*)\}", open(GUARD_SRC, encoding="utf-8").read())
    except OSError:
        return False
    return bool(m) and all(f'"{r}"' in m.group(1) for r in roots)


def gold_words(root: str, rep: dict, asked: int, total: int, over: bool) -> str:
    name = GOLD[root]
    back, csv_ = sum(r["csv"] + r["none"] for r in rep.values()), sum(r["csv"] for r in rep.values())
    if csv_:
        w = f"{name}: {back} of {total} pieces back, {sum(r['bars'] for r in rep.values()):,} minutes"
        zero = [n.split(" ")[1] for n, r in rep.items() if r["none"] == r["pieces"]]
        if zero:
            w += f", nothing for {', '.join(zero[:6])}" + (f" and {len(zero) - 6} more" if len(zero) > 6 else "")
        return w + (", the rest was not answered: skipped" if over and back < total else "")
    if back >= asked:
        return f"{name}: not in your data plan (NinjaTrader has no bars for it)"
    return f"{name}: " + ("NinjaTrader gave no answer: perhaps not in your data plan, skipped" if over else "asked, waiting for the first answer")


def stage_gold(ctx, s) -> tuple:
    """GC, then CL, only once NQ / ES are answered. Never "fail": what does not come is said and left out."""
    from types import SimpleNamespace
    if not ctx.nt:
        return "skip", "no NinjaTrader folder on this computer"
    if not guard_knows():
        return "skip", "gold / oil: the NinjaTrader add-on takes only NQ / ES so far"
    if (s["stages"].get("hist") or {}).get("st") != "done":
        return "queued", "gold / oil: after the NQ / ES history"
    if in_freeze(ctx.now()):
        return "queued", "gold / oil: trading hours (01:50-16:00 ET): queued for tonight"
    ready = (s["stages"].get("nt") or {}).get("st") == "done"
    today = dt.datetime.fromtimestamp(ctx.now(), ET).date()
    g = s.setdefault("gold", {})
    ask, reps, total = [], {}, {}
    for root in GOLD:
        lines = gold_lines(root, today)
        total[root] = len(lines)
        probe = gold_probe(lines)
        bd = os.path.join(ctx.nt, "le_chronos", "bulk")
        want = lines if any(os.path.exists(os.path.join(bd, answer_base(x) + ".csv")) for x in lines) else probe
        d = ctx.hist_gold[root]
        reps[root] = (hist_collect(SimpleNamespace(nt=ctx.nt, hist_nq=d, hist_es=d), want), len(want))
        ask += want
    back = sum(_answered(ctx, x) for x in ask)
    if back != g.get("back") or len(ask) != g.get("asked"):
        g.update(back=back, asked=len(ask), idle=0, t=int(ctx.now()))
    elif ready and ctx.now() - float(g.get("t") or 0) >= 50 * 60:
        g.update(idle=int(g.get("idle") or 0) + 1, t=int(ctx.now()))
    over = int(g.get("idle") or 0) >= GOLD_GIVE_UP
    words = "; ".join(gold_words(r, rep, n, total[r], over) for r, (rep, n) in reps.items())
    if back >= len(ask) or over:
        return "done", words
    if not ready:
        return "queued", "waits for the history add-on; " + words
    if not write_bulk(ctx, ask) and int(g.get("idle") or 0):
        _touch_bulk(ctx)                   # no progress: the add-on re-reads the file (timed-out pieces again)
    return "wait", words


VERDICT_FILES = ("research/aegis/litbase/nt_check.json", "research/aegis/litbase/nt_verdict.json", "research/aegis/litbase/nt_NQNT",
                 "research/aegis/litbase/nt_NQNT_tol1", "data/ltf/NQNT_1m.csv")


def _run_verdict(ctx) -> tuple:
    """(rc, last lines) of tools/nt_hist_1m.py all on the PC (1 h cap). If a file it writes is TRACKED in the bot's git checkout (a
    changed tracked file could stop the PC's fast-forward auto-update), only `build` runs, into data/export_all/verdict."""
    try:
        from engine.heartbeat import _run_cmd
        tr = _run_cmd(["git", "ls-files", "--"] + list(VERDICT_FILES), cwd=ctx.root, timeout=60)
        cmd = [sys.executable, "-X", "utf8", os.path.join(ctx.root, "tools", "nt_hist_1m.py"), "all", "--src", ctx.hist_nq]
        if tr.returncode != 0 or (tr.stdout or b"").strip():
            vd = os.path.join(ctx.work, "verdict")
            os.makedirs(vd, exist_ok=True)
            cmd = cmd[:4] + ["build", "--src", ctx.hist_nq, "--out", os.path.join(vd, "NQNT_1m.csv"),
                             "--check", os.path.join(vd, "nt_check.json")]
        r = _run_cmd(cmd, cwd=ctx.root, timeout=3600)
        return r.returncode, (r.stdout or b"").decode("utf-8", "replace")[-4000:] + (r.stderr or b"").decode("utf-8", "replace")[-1500:]
    except Exception as e:  # noqa: BLE001
        return 1, e.__class__.__name__


def verdict_line(text: str) -> str:
    """The one-line verdict from nt_hist_1m's output."""
    m = re.search(r"VERDICT:\s*(\{.*\})", text, re.S)
    if m:
        try:
            v = json.loads(m.group(1))
            return str(v.get("verdict") or v.get("status") or "?")[:40]
        except ValueError:
            pass
    if "NO DATA" in text:
        return "NO DATA"
    m = re.search(r"GATE:\s*(\{.*?\})", text)
    if m and "INSUFFICIENT" in m.group(1):
        return "DATA INSUFFICIENT"
    return "no verdict (see the log)"


def stage_verdict(ctx, s) -> tuple:
    hs = (s["stages"].get("hist") or {}).get("st")
    files = sorted(glob.glob(os.path.join(ctx.hist_nq, "NQ_*_1m.csv")))
    if hs != "done" or not files:
        return "queued" if hs in ("wait", "queued") else "skip", "after the NQ 1-minute history is in"
    sig = hashlib.sha256(json.dumps([(os.path.basename(f), os.path.getsize(f)) for f in files]).encode()).hexdigest()[:16]
    if (s.get("verdict") or {}).get("sig") == sig:
        return "done", "verdict: " + s["verdict"]["line"]
    g = nt_gate(ctx, 3000)                 # heavy backtests: only while the market is closed
    if g:
        return "queued", g
    ctx.say("  [..]   Running the 1-minute check + verdict on this PC (nt_hist_1m.py all, a few minutes) ...")
    rc, text = ctx.run_verdict(ctx)
    line = verdict_line(text)
    os.makedirs(os.path.join(ctx.work, "out", "verdict"), exist_ok=True)
    _write_bytes(os.path.join(ctx.work, "out", "verdict", "nt_hist_1m_output.txt"), scrub(text).encode("utf-8"))
    for rel in ("nt_check.json", "nt_verdict.json", os.path.join("nt_NQNT", "results.json"), os.path.join("nt_NQNT_tol1", "results.json")):
        p = os.path.join(ctx.root, "research", "aegis", "litbase", rel)
        if os.path.exists(p) and os.path.getsize(p) < FILE_MAX:
            _write_bytes(os.path.join(ctx.work, "out", "verdict", rel.replace(os.sep, "_")),
                         scrub(open(p, encoding="utf-8", errors="replace").read()).encode("utf-8"))
    s["verdict"] = {"sig": sig, "line": line, "rc": rc, "t": int(ctx.now())}
    return ("done" if rc == 0 else "fail"), "verdict: " + line


# ------------------------------------------------------------------------------------------------ 5. order flow per minute
def _sig(paths) -> str:
    xs = []
    for p in paths:
        try:
            xs.append((os.path.basename(p), os.path.getsize(p), int(os.path.getmtime(p))))
        except OSError:
            pass
    return hashlib.sha256(json.dumps(xs).encode()).hexdigest()[:16]


def _store_files(d: str, day: str) -> list:
    return [p for p in (os.path.join(d, day + ".parquet"), os.path.join(d, day + ".csv.gz")) if os.path.exists(p)]


def trade_sources(ctx) -> dict:
    """{(root, ET day): [source paths]} with the best source per pair: data/ticks store > le_ticks raw > CHRONOS silver."""
    out = {}
    store_days = sorted({os.path.basename(p).split(".")[0] for p in glob.glob(os.path.join(ctx.tick_dir, "*.parquet"))
                         + glob.glob(os.path.join(ctx.tick_dir, "*.csv.gz"))})
    for day in store_days:
        for root in ROOTS:
            out[(root, day)] = ("store", _store_files(ctx.tick_dir, day))
    if ctx.nt:
        for p in glob.glob(os.path.join(ctx.nt, "le_ticks", "*.csv")):
            b = os.path.basename(p)[:-4].split("_")
            if b[0].lower() == "bf":
                b = b[1:]
            if len(b) == 2 and b[0].upper() in ROOTS and re.match(r"^\d{4}-\d{2}-\d{2}$", b[1]):
                k = (b[0].upper(), b[1])
                if k not in out or out[k][0] == "raw":
                    prev = out[k][1] if k in out else []
                    out[k] = ("raw", prev + [p])
    for p in glob.glob(os.path.join(ctx.chronos_dir, "silver", "ticks", "*", "*", "*")):
        root = os.path.basename(os.path.dirname(os.path.dirname(p)))
        d = os.path.basename(p).split(".")[0]
        if root not in ROOTS or not re.match(r"^\d{4}-\d{2}-\d{2}$", d):
            continue
        td = dt.date.fromisoformat(d)                     # trading date D = ET D-1 18:00 .. ET D 17:00
        for et_day in ((td - dt.timedelta(days=1)).isoformat(), d):
            k = (root, et_day)
            if k not in out or out[k][0] == "silver":
                prev = out[k][1] if k in out else []
                out[k] = ("silver", sorted(set(prev + [p])))
    return out


def load_trades(kind: str, paths: list, root: str, day: str):
    """-> frame t_ns, price, size, side (+ bid, ask) of one root and ET day; None when nothing."""
    import numpy as np
    import pandas as pd
    parts = []
    if kind == "store":
        for p in paths:
            x = pd.read_parquet(p) if p.endswith(".parquet") else pd.read_csv(p)
            parts.append(x[x["root"] == root])
    elif kind == "raw":
        from engine import tickrec
        for p in paths:
            parts.append(tickrec.read_rec_csv(p))
    else:
        for p in paths:
            x = pd.read_parquet(p) if p.endswith(".parquet") else pd.read_csv(p)
            parts.append(pd.DataFrame({"t_ns": x["ts_ns"].astype("int64"), "root": root, "price": x["px"].astype(float) * TICK,
                                       "size": x["size"].astype("int64"),
                                       "bid": x["bid"].astype(float) * TICK, "ask": x["ask"].astype(float) * TICK,   # whole ticks

                                       "side": x["side"].astype("int8")}))
    if not parts:
        return None
    x = pd.concat(parts, ignore_index=True)
    if x.empty:
        return None
    et = pd.to_datetime(x["t_ns"], utc=True).dt.tz_convert(ET).dt.strftime("%Y-%m-%d")
    x = x[et.values == day]
    if kind == "raw" and len(paths) > 1:
        x = x.drop_duplicates(subset=["t_ns", "price", "size", "bid", "ask"])
    x = x[(x["price"] > 0) & (x["size"] > 0)].sort_values("t_ns", kind="stable").reset_index(drop=True)
    for c in ("bid", "ask"):
        if c not in x:
            x[c] = 0.0
    x["side"] = x["side"].astype(np.int8)
    return x if len(x) else None


def m1_frame(x, root: str):
    """Per minute: t (open, unix s), o h l c, vol, buy, sell, unk, d (= buy - sell), n, nb, ns (buy / sell trades), vwap, mx (largest
    trade), b1b b1s (trades >= big size bought / sold), v1b v1s (their volume), b2b b2s (block-size trades), v2b v2s."""
    import numpy as np
    import pandas as pd
    t = (x["t_ns"].to_numpy(np.int64) // 1_000_000_000) // 60 * 60
    p, z, sd = x["price"].to_numpy(float), x["size"].to_numpy(np.int64), x["side"].to_numpy(np.int8)
    b1, b2 = BIG.get(root, (10, 50))
    f = pd.DataFrame({"t": t, "p": p, "z": z, "buy": z * (sd > 0), "sell": z * (sd < 0), "unk": z * (sd == 0),
                      "nb": (sd > 0).astype(int), "ns": (sd < 0).astype(int), "pz": p * z,
                      "b1b": ((z >= b1) & (sd > 0)).astype(int), "b1s": ((z >= b1) & (sd < 0)).astype(int),
                      "v1b": z * ((z >= b1) & (sd > 0)), "v1s": z * ((z >= b1) & (sd < 0)),
                      "b2b": ((z >= b2) & (sd > 0)).astype(int), "b2s": ((z >= b2) & (sd < 0)).astype(int),
                      "v2b": z * ((z >= b2) & (sd > 0)), "v2s": z * ((z >= b2) & (sd < 0))})
    g = f.groupby("t", sort=True)
    o = pd.DataFrame({"o": g.p.first(), "h": g.p.max(), "l": g.p.min(), "c": g.p.last(), "vol": g.z.sum(), "buy": g.buy.sum(),
                      "sell": g.sell.sum(), "unk": g.unk.sum(), "n": g.size(), "nb": g.nb.sum(), "ns": g.ns.sum(),
                      "vwap": (g.pz.sum() / g.z.sum()).round(2), "mx": g.z.max()})
    o.insert(5, "d", o["buy"] - o["sell"])
    for k in ("b1b", "b1s", "v1b", "v1s", "b2b", "b2s", "v2b", "v2s"):
        o[k] = g[k].sum()
    return o.reset_index()


def fp1_frame(x):
    """The footprint: per minute and price (k = price / 0.25, whole ticks): a = volume bought at the ask, b = sold at the bid,
    u = no side, n = trades."""
    import numpy as np
    import pandas as pd
    t = (x["t_ns"].to_numpy(np.int64) // 1_000_000_000) // 60 * 60
    k = np.round(x["price"].to_numpy(float) / TICK).astype(np.int64)
    z, sd = x["size"].to_numpy(np.int64), x["side"].to_numpy(np.int8)
    f = pd.DataFrame({"t": t, "k": k, "a": z * (sd > 0), "b": z * (sd < 0), "u": z * (sd == 0), "n": 1})
    return f.groupby(["t", "k"], sort=True).sum().reset_index()


def depth_sources(ctx, root: str, day: str) -> list:
    out = _store_files(ctx.depth_dir, f"{root}_{day}")
    if out:
        return out
    if ctx.nt:
        for p in (os.path.join(ctx.nt, "le_ticks", "depth", f"{root}_{day}.csv"), os.path.join(ctx.nt, "le_depth", f"{root}_{day}.csv")):
            if os.path.exists(p):
                return [p]
    return []


def bk1_frame(paths: list):
    import pandas as pd
    from engine import ofsum, tickrec
    p = paths[0]
    if p.endswith(".parquet"):
        dp = pd.read_parquet(p)
    elif p.endswith(".csv.gz"):
        dp = pd.read_csv(p)
    else:
        dp = tickrec.read_depth_csv(p)
    return ofsum.depth_summary(dp, secs=60)


def _csv_gz(df) -> bytes:
    return gz_bytes(df.to_csv(index=False, lineterminator="\n").encode("ascii"))


def complete_day(ctx, day: str) -> bool:
    e = dt.datetime.fromtimestamp(ctx.now(), ET)
    today = e.date().isoformat()
    return day < today or (day == today and e.hour >= 17 and e.weekday() < 5) or (day == today and e.weekday() >= 5)


def out_dir(ctx) -> str:
    return os.path.join(ctx.work, "out")


def can_write(ctx) -> str | None:
    if ctx.free(ctx.work) < MIN_FREE_GB:
        return f"under {MIN_FREE_GB:.0f} GB free on the drive: run tools/bat/MAKE_ROOM.bat (menu M) first"
    if _pushed_bytes(ctx) + dir_bytes(out_dir(ctx)) > TOTAL_BUDGET:
        return "the 1.5 GB budget is full"
    if dir_bytes(ctx.work) > TOTAL_BUDGET + 600 * 1024 * 1024:     # staging + caches: never more than this on the PC
        return "the local staging folder is full: it empties as the upload goes"
    return None


def stage_of(ctx, s) -> tuple:
    g = gate(ctx)
    if g:
        return "queued", g
    src = trade_sources(ctx)
    keys = sorted((k for k in src if complete_day(ctx, k[1])), key=lambda k: (k[1], -ROOTS.index(k[0])), reverse=True)
    built = skipped = 0
    for root, day in keys:
        if ctx.left() < 120:
            s["of_left"] = 1
            return "wait", f"{built} days built this run, more next run"
        kind, paths = src[(root, day)]
        dsrc = depth_sources(ctx, root, day)
        key = f"{root}|{day}"
        sig = _sig(paths + dsrc)
        if s["of"].get(key) == sig:
            skipped += 1
            continue
        w = can_write(ctx)
        if w:
            return "fail", w
        try:
            x = load_trades(kind, paths, root, day)
        except Exception as e:  # noqa: BLE001
            s["of"][key] = sig
            ctx.say(f"  [..]   {root} {day}: trades unreadable ({e.__class__.__name__}), skipped")
            continue
        base = os.path.join(out_dir(ctx), "ofx", root, day[:7])
        if x is not None:
            _write_bytes(os.path.join(base, f"{root}_{day}_m1.csv.gz"), _csv_gz(m1_frame(x, root)))
            fp = _csv_gz(fp1_frame(x))
            if len(fp) < FILE_MAX:
                _write_bytes(os.path.join(base, f"{root}_{day}_fp1.csv.gz"), fp)
        if dsrc:
            try:
                bk = bk1_frame(dsrc)
                if len(bk):
                    _write_bytes(os.path.join(base, f"{root}_{day}_bk1.csv.gz"), _csv_gz(bk))
            except Exception:  # noqa: BLE001
                pass
        s["of"][key] = sig
        built += 1
        if built % 10 == 0:
            save_state(ctx, s)
    # the existing day summaries the PC already makes (ofsum 5m, of1m, depth5m): copied as they are
    n5 = 0
    for p in glob.glob(os.path.join(ctx.pcdays_dir, "*", "of", "*")):
        day = os.path.basename(os.path.dirname(os.path.dirname(p)))
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", day) or not os.path.isfile(p) or p.endswith(".tmp"):
            continue
        dst = os.path.join(out_dir(ctx), "pc_days", day, "of", os.path.basename(p))
        key = "pcd|" + day + "|" + os.path.basename(p)
        sig = _sig([p])
        if s["of"].get(key) == sig:
            continue
        if os.path.getsize(p) < FILE_MAX:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(p, dst)
            n5 += 1
        s["of"][key] = sig
    days = len({k[1] for k in keys})
    return "done", f"{len(keys)} root-days from {days} days ({built} built now, {skipped} already done; {n5} day-summary files)"


def stage_raw(ctx, s) -> tuple:
    """Raw NQ trades (data/ticks layout, NQ rows only), newest first, inside RAW_BUDGET and the total budget."""
    g = gate(ctx)
    if g:
        return "queued", g
    if ctx.free(ctx.work) < RAW_MIN_FREE_GB:
        return "skip", f"raw trades need {RAW_MIN_FREE_GB:.0f} GB free (the summaries carry the order flow)"
    src = trade_sources(ctx)
    keys = sorted((k for k in src if k[0] == "NQ" and complete_day(ctx, k[1])), key=lambda k: k[1], reverse=True)
    used = int(s.get("raw_bytes") or 0)
    n = 0
    for root, day in keys:
        if ctx.left() < 120:
            return "wait", f"{n} days of raw trades this run"
        key = f"raw|{day}"
        kind, paths = src[(root, day)]
        sig = _sig(paths)
        if s["of"].get(key) == sig:
            continue
        if used >= RAW_BUDGET or dir_bytes(out_dir(ctx)) + _pushed_bytes(ctx) > TOTAL_BUDGET - 50 * 1024 * 1024:
            break
        try:
            x = load_trades(kind, paths, root, day)
        except Exception:  # noqa: BLE001
            x = None
        if x is not None:
            b = _csv_gz(x[["t_ns", "root", "price", "size", "bid", "ask", "side"]])
            if len(b) < FILE_MAX and used + len(b) <= RAW_BUDGET:
                _write_bytes(os.path.join(out_dir(ctx), "ticks", "NQ", day[:7], f"{day}.csv.gz"), b)
                used += len(b)
                n += 1
        s["of"][key] = sig
    s["raw_bytes"] = used
    return "done", f"raw NQ trades: {n} new days ({used / 1e6:.0f} MB of {RAW_BUDGET / 1e6:.0f} MB budget)"


def stage_bars(ctx, s) -> tuple:
    """The PC's bar files (small): CHRONOS export, data/nt_bars, le_feed 1m / 5m, data/xmkt bars. Never accounts.csv."""
    g = gate(ctx)
    if g:
        return "queued", g
    w = can_write(ctx)
    if w:
        return "fail", w
    srcs = []
    srcs += [("chronos", p) for p in glob.glob(os.path.join(ctx.chronos_dir, "export", "*.csv"))
             + glob.glob(os.path.join(ctx.chronos_dir, "export", "*_contracts.json"))]
    srcs += [("nt_bars", p) for p in glob.glob(os.path.join(ctx.root, "data", "nt_bars", "*.csv"))]
    if ctx.nt:
        srcs += [("le_feed", p) for p in glob.glob(os.path.join(ctx.nt, "le_feed", "*_1m.csv"))
                 + glob.glob(os.path.join(ctx.nt, "le_feed", "*_5m.csv"))]
    srcs += [("xmkt", p) for p in glob.glob(os.path.join(ctx.root, "data", "xmkt", "**", "*.csv"), recursive=True)]
    n = 0
    for tag, p in srcs:
        b = os.path.basename(p)
        if "account" in b.lower():
            continue
        key = f"bars|{tag}|{b}"
        sig = _sig([p])
        if s["of"].get(key) == sig:
            continue
        dst = os.path.join(out_dir(ctx), "bars", tag, b + ".gz")
        try:
            if os.path.getsize(p) > 400 * 1024 * 1024:
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if b.endswith(".json"):
                _write_bytes(dst, gz_bytes(scrub(open(p, encoding="utf-8", errors="replace").read()).encode("utf-8")))
            else:                          # streamed (no whole file in memory), level 6
                with open(p, "rb") as fi, gzip.GzipFile(dst + ".tmp", "wb", compresslevel=6, mtime=0) as fo:
                    shutil.copyfileobj(fi, fo, 1 << 20)
                from engine.fsutil import replace as _rep
                _rep(dst + ".tmp", dst)
        except OSError:
            continue
        if os.path.getsize(dst) >= FILE_MAX:
            os.remove(dst)
        else:
            n += 1
        s["of"][key] = sig
    return "done", f"{n} bar files new / changed ({len(srcs)} seen)"


# ------------------------------------------------------------------------------------------------ 6. upload (git, resumable)
def _pushed(ctx) -> dict:
    return _read_json(os.path.join(ctx.work, "pushed.json"), {}) or {}


def _pushed_bytes(ctx) -> int:
    m = _pushed(ctx).get("manifest") or {}
    return sum(int(e.get("bytes") or 0) for e in (m.get("files") or {}).values())


def _kind(path: str) -> dict:
    parts = path.split("/")
    d = {"kind": parts[0]}
    if parts[0] in ("ofx", "hist", "ticks") and len(parts) > 1:
        d["root"] = parts[1]
    m = re.search(r"(\d{4}-\d{2}-\d{2})", path)
    if m and parts[0] != "hist":
        d["day"] = m.group(1)
    m = re.search(r"_(\d{2}-\d{2})_1m", path)
    if parts[0] == "hist" and m:
        d["contract"] = parts[1] + " " + m.group(1)
    return d


def staged_files(ctx) -> list:
    """[(repo path, local path)] of everything waiting in out/ (and the history files), deterministic order."""
    out = []
    base = out_dir(ctx)
    for dp, _dn, fn in os.walk(base):
        for f in fn:
            if f.endswith(".tmp"):
                continue
            p = os.path.join(dp, f)
            out.append((os.path.relpath(p, base).replace(os.sep, "/"), p))
    for root, d in (("NQ", ctx.hist_nq), ("ES", ctx.hist_es)):
        for p in sorted(glob.glob(os.path.join(d, f"{root}_*_1m.csv"))):
            out.append((f"hist/{root}/{os.path.basename(p)}.gz", p))
    rp = os.path.join(ctx.work, "hist_report.json")
    if os.path.exists(rp):
        out.append(("hist/report.json", rp))
    gold = [(f"hist/{r}/{os.path.basename(p)}.gz", p) for r in GOLD for p in sorted(glob.glob(os.path.join(ctx.hist_gold[r], f"{r}_*_1m.csv")))]
    return sorted(out) + gold              # gold / oil goes up last


def _blob_path(ctx, rel: str, src: str) -> str:
    """A history .csv is gzip'd into out/.gz_cache first (deterministic bytes); everything else goes as it is."""
    if rel.endswith(".gz") and not src.endswith(".gz"):
        dst = os.path.join(ctx.work, "gz_cache", rel)
        try:
            if os.path.getmtime(dst) >= os.path.getmtime(src):
                return dst
        except OSError:
            pass
        _write_bytes(dst, gz_bytes(open(src, "rb").read()))
        return dst
    return src


def ensure_stage(ctx) -> bool:
    gd = os.path.join(ctx.work, "stage.git")
    if not os.path.isdir(gd):
        os.makedirs(ctx.work, exist_ok=True)
        rc, _o, _e = ctx.git("init", "--bare", "-q")
        if rc != 0:
            return False
        ctx.git("symbolic-ref", "HEAD", "refs/heads/main")
    ctx.git("config", "user.name", BOT_NAME)
    ctx.git("config", "user.email", BOT_MAIL)
    ctx.git("config", "core.autocrlf", "false")
    rc, url, _ = ctx.git("config", "--get", "remote.origin.url")
    if rc != 0:
        ctx.git("remote", "add", "origin", ctx.remote_url)
    elif url != ctx.remote_url:
        ctx.git("remote", "set-url", "origin", ctx.remote_url)
    return True


def reset_stage(ctx) -> None:
    """Delete the local staging repo (git marks its objects read-only on Windows: cleared first). pushed.json keeps the tip."""
    gd = os.path.join(ctx.work, "stage.git")

    def _rw(fn, path, _exc):
        try:
            os.chmod(path, 0o666)
            fn(path)
        except OSError:
            pass
    shutil.rmtree(gd, onerror=_rw)
    try:
        os.remove(os.path.join(ctx.work, "push.index"))
    except OSError:
        pass


def remote_head(ctx) -> tuple:
    """(ok, sha or None)."""
    rc, out, err = ctx.git("ls-remote", "origin", "refs/heads/main", timeout=120)
    if rc != 0:
        return False, None
    return True, (out.split()[0] if out.strip() else None)


def base_commit(ctx, head: str | None) -> tuple:
    """(ok, parent sha or None, remote manifest dict). Fetches the remote tip (trees only when the server allows it) when this PC's
    staging copy does not hold it (lost / cleaned): resume from what the remote holds."""
    if head is None:
        return True, None, {"v": 1, "files": {}}
    rc, _o, _e = ctx.git("cat-file", "-e", head + "^{commit}")
    if rc != 0:
        rc, _o, e = ctx.git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", "main", timeout=1800)
        if rc != 0:
            rc, _o, e = ctx.git("fetch", "-q", "--depth", "1", "origin", "main", timeout=3600)
        if rc != 0:
            return False, None, {}
    pm = _pushed(ctx)
    if pm.get("head") == head and isinstance(pm.get("manifest"), dict):
        return True, head, pm["manifest"]
    rc, txt, _e = ctx.git("cat-file", "blob", head + ":manifest.json", timeout=600)
    try:
        man = json.loads(txt) if rc == 0 else {"v": 1, "files": {}}
    except ValueError:
        man = {"v": 1, "files": {}}
    man.setdefault("files", {})
    return True, head, man


README = """# olympus-data (PRIVATE)

Market data exported by the Olympus PC (tools/export_all.py, docs/EXPORT_ALL.md). Futures market data only: no account, balance,
order or personal data. manifest.json lists every file with sha256, bytes and rows. Cloud: python tools/data_pull_private.py.

- hist/NQ, hist/ES: NinjaTrader 1-minute bars per contract (time = bar open, unix s UTC), hist/report.json per contract
- hist/GC, hist/CL: the same for gold and crude oil (raw contracts, no roll taken out), when the data plan has them
- ofx/<ROOT>/<YYYY-MM>/: per minute order flow m1 (bars + aggressor volume + big trades), fp1 (footprint), bk1 (book)
- pc_days/<day>/of/: the PC's 5m / 1m day summaries (engine/ofsum, engine/of1m)
- ticks/NQ/<YYYY-MM>/<day>.csv.gz: raw NQ trades (data/ticks layout), newest days, size-capped
- bars/: the PC's bar files; verdict/: tools/nt_hist_1m.py output on the PC
"""


def stage_push(ctx, s) -> tuple:
    g = gate(ctx)
    if g:
        return "queued", g
    if not ctx.token and ctx.real_remote:
        return "queued", "needs the GitHub sign-in (run tools/bat/EXPORT_ALL.bat at the PC)"
    if (s["stages"].get("repo") or {}).get("st") != "done":
        return "queued", "needs the private data repo"
    if not ensure_stage(ctx):
        return "fail", "git could not make the local staging copy"
    ok, head = remote_head(ctx)
    if not ok:
        return "fail", "the data repo did not answer (network / sign-in): retried next run"
    ok, parent, man = base_commit(ctx, head)
    if not ok:
        return "fail", "could not read the data repo's current files: retried next run"
    files = staged_files(ctx)
    todo = []
    for rel, src in files:
        if ctx.left() < 300:
            break
        bp = _blob_path(ctx, rel, src)
        sz = os.path.getsize(bp)
        if sz >= FILE_MAX:
            ctx.say(f"  [..]   {rel}: {sz / 1e6:.0f} MB is over the 45 MB file limit, not sent")
            continue
        sh = sha256_file(bp)
        if (man["files"].get(rel) or {}).get("sha256") == sh:
            _done_local(ctx, rel, src)
            continue
        todo.append((rel, src, bp, sz, sh))
    total = sum(x[3] for x in todo)
    s["push_total"] = total
    sent = 0
    idx = os.path.join(ctx.work, "push.index")
    while todo:
        if ctx.left() < 300:
            return "wait", f"{sent / 1e6:.0f} of {total / 1e6:.0f} MB sent this run; the rest next run"
        batch, size = [], 0
        while todo and (not batch or size + todo[0][3] <= BATCH_MAX):
            batch.append(todo.pop(0))
            size += batch[-1][3]
        if ctx.free(ctx.work) < MIN_FREE_GB + 2 * size / 1e9:     # the staging copy + the pack: never below 3 GB free
            return "fail", f"under {MIN_FREE_GB:.0f} GB free would be left: run tools/bat/MAKE_ROOM.bat (menu M), the upload continues after"
        if not os.path.isdir(os.path.join(ctx.work, "stage.git")):    # emptied after the last batch: the remote tip again (trees)
            if not ensure_stage(ctx):
                return "fail", "git could not make the local staging copy"
            ok, parent, man = base_commit(ctx, parent)
            if not ok:
                return "fail", "could not read the data repo's current files: retried next run"
        envx = {"GIT_INDEX_FILE": idx}
        try:
            os.remove(idx)
        except OSError:
            pass
        rc, _o, e = (ctx.git("read-tree", parent, env_extra=envx) if parent else ctx.git("read-tree", "--empty", env_extra=envx))
        if rc != 0:
            return "fail", "git read-tree failed: " + e[:120]
        lines = []
        for rel, src, bp, sz, sh in batch:
            rc, blob, e = ctx.git("hash-object", "-w", "--no-filters", bp)
            if rc != 0:
                return "fail", "git hash-object failed: " + e[:120]
            lines.append(f"100644 {blob}\t{rel}")
            ent = {"sha256": sh, "bytes": sz, "rows": rows_of(bp), **_kind(rel)}
            man["files"][rel] = {k: v for k, v in ent.items() if v is not None}
        man["v"] = 1
        man["updated"] = dt.datetime.fromtimestamp(ctx.now(), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        man["summary"] = _summary(man)
        mj = os.path.join(ctx.work, "manifest.json")
        _write_bytes(mj, json.dumps(man, indent=1, sort_keys=True).encode("utf-8"))
        rme = os.path.join(ctx.work, "README.md")
        _write_bytes(rme, README.encode("utf-8"))
        for rel, p in (("manifest.json", mj), ("README.md", rme)):
            rc, blob, e = ctx.git("hash-object", "-w", "--no-filters", p)
            if rc != 0:
                return "fail", "git hash-object failed"
            lines.append(f"100644 {blob}\t{rel}")
        rc, _o, e = ctx.git("update-index", "--add", "--index-info", inp=("\n".join(lines) + "\n").encode("utf-8"), env_extra=envx)
        if rc != 0:
            return "fail", "git update-index failed: " + e[:120]
        rc, tree, e = ctx.git("write-tree", "--missing-ok", env_extra=envx)
        if rc != 0:
            return "fail", "git write-tree failed: " + e[:120]
        msg = f"export {man['updated']}: {len(batch)} files, {size / 1e6:.1f} MB"
        args = ["commit-tree", tree, "-m", msg] + (["-p", parent] if parent else [])
        rc, commit, e = ctx.git(*args)
        if rc != 0:
            return "fail", "git commit-tree failed: " + e[:120]
        ok, why = ctx.visibility_ok()                     # PRIVATE + the owner's, checked right before EVERY push
        if not ok:
            s["refused_public"] = int(ctx.now())
            return "fail", why
        ctx.say(f"  [..]   Uploading {len(batch)} files ({size / 1e6:.1f} MB) ...")
        rc, _o, e = ctx.git("push", "-q", "origin", f"{commit}:refs/heads/main", timeout=max(300, min(3600, ctx.left())))
        if rc != 0:
            return "fail", "upload cut / refused (" + e[-160:] + "): it continues from here next run"
        parent = commit
        ctx.git("update-ref", "refs/heads/main", commit)
        _write_json(os.path.join(ctx.work, "pushed.json"), {"head": commit, "manifest": man, "t": int(ctx.now())})
        for rel, src, *_r in batch:
            _done_local(ctx, rel, src)
        reset_stage(ctx)                   # the pushed copies leave the PC's disk (red team: never a second 1.5 GB copy)
        sent += size
        s["push_sent"] = int(s.get("push_sent") or 0) + size
        save_state(ctx, s)
        write_tiny(ctx, s, stage="push")
    have = man.get("files") or {}
    mb = sum(int(e.get("bytes") or 0) for e in have.values()) / 1e6
    return "done", f"{len(have)} files ({mb:.0f} MB) in the private repo"


def _done_local(ctx, rel: str, src: str) -> None:
    """A file the remote holds: an out/ copy is deleted (the source data stays where it was); history csv files stay."""
    if os.path.abspath(src).startswith(os.path.abspath(out_dir(ctx)) + os.sep):
        try:
            os.remove(src)
        except OSError:
            pass


def _summary(man: dict) -> dict:
    out = {}
    for rel, e in (man.get("files") or {}).items():
        k = e.get("kind") or "?"
        o = out.setdefault(k, {"files": 0, "bytes": 0, "rows": 0, "days": set(), "roots": set()})
        o["files"] += 1
        o["bytes"] += int(e.get("bytes") or 0)
        o["rows"] += int(e.get("rows") or 0)
        if e.get("day"):
            o["days"].add(e["day"])
        if e.get("root"):
            o["roots"].add(e["root"])
    for o in out.values():
        o["first"], o["last"] = (min(o["days"]), max(o["days"])) if o["days"] else (None, None)
        o["days"] = len(o["days"])
        o["roots"] = sorted(o["roots"])
    return out


# ------------------------------------------------------------------------------------------------ status line + the run
STAGES = ("auth", "repo", "nt", "hist", "gold", "of", "bars", "raw", "push", "verdict")
TITLES = {"auth": "GitHub sign-in", "repo": "Private data repo", "nt": "History add-on (NinjaTrader)", "hist": "1-minute history",
          "gold": "Gold and oil history", "verdict": "1-minute verdict", "of": "Order flow per minute", "raw": "Raw NQ trades", "bars": "Bar files",
          "push": "Upload"}


def overall_pct(s) -> int:
    st = s.get("stages") or {}
    w = {"auth": 5, "repo": 5, "nt": 10, "hist": 30, "of": 15, "bars": 2, "raw": 3, "push": 20, "verdict": 10}
    got = 0.0
    for k, wt in w.items():
        x = (st.get(k) or {}).get("st")
        if x in ("done", "skip"):
            got += wt
        elif k == "hist":
            got += wt * float(s.get("hist_pct") or 0) / 100.0
        elif k == "push" and s.get("push_total"):
            got += wt * min(1.0, float(s.get("push_sent") or 0) / float(s["push_total"] or 1)) * 0.9
    return int(round(got))


def write_tiny(ctx, s, stage: str | None = None) -> dict:
    """data/export_all_tiny.json for the 15-minute status post ("ex", <= 120 B): s stage, p %, q queued, e error, v verdict."""
    st = s.get("stages") or {}
    cur = stage or next((k for k in STAGES if (st.get(k) or {}).get("st") not in ("done", "skip")), "done")
    fails = [k for k in STAGES if (st.get(k) or {}).get("st") == "fail"]
    d = {"t": int(ctx.now()), "s": cur, "p": overall_pct(s)}
    if any((st.get(k) or {}).get("st") in ("queued", "wait") for k in STAGES):
        d["q"] = 1
    if fails:
        d["e"] = (fails[0] + ": " + scrub((st[fails[0]] or {}).get("why", "")))[:40]
    if (s.get("verdict") or {}).get("line"):
        d["v"] = s["verdict"]["line"][:30]
    try:
        _write_json(tiny_path() if ctx.work == work_dir() else os.path.join(ctx.work, "tiny.json"), d)
    except Exception:  # noqa: BLE001
        pass
    return d


def run(ctx, from_hook: bool = False, wait_min: float = 0.0) -> dict:
    with Lock(ctx) as lk:
        if not lk.ok:
            ctx.say("  [..]   Another export run is busy (the PC's hourly run): nothing to do now, it keeps going by itself.")
            return {"busy": True}
        s = load_state(ctx)
        if ctx.interactive:
            s["clicked"] = int(ctx.now())
            if (s["stages"].get("nt") or {}).get("st") == "fail":
                s["stages"].pop("nt", None)
        if not s.get("clicked") and from_hook and os.path.abspath(ctx.work) == os.path.abspath(os.path.join(ctx.root, "data", "export_all")):
            from engine import export_hook as _hook
            if _hook.remote_go(ctx.root):            # owner 2026-12-21: the go from the cloud chat counts as the click
                s["clicked"] = int(ctx.now())
                s["clicked_by"] = "cloud go (config/export_all_go.json)"
        if not s.get("clicked"):
            return {"not_clicked": True}
        if from_hook:
            s["hook_last"] = int(ctx.now())
        res = {}

        def do(name, fn):
            try:
                st, why = fn(ctx, s)
            except Exception as e:  # noqa: BLE001
                st, why = "fail", f"{e.__class__.__name__}: {scrub(str(e))[:160]}"
            mark(s, name, st, why, ctx.now())
            res[name] = (st, why)
            save_state(ctx, s)
            write_tiny(ctx, s, stage=name)
            if not from_hook or st == "fail":
                ctx.say(f"  [{_tag(st)}] {TITLES[name]}: {scrub(why)}")
            return st

        if do("auth", stage_auth) == "done":
            do("repo", stage_repo)
        else:
            mark(s, "repo", "queued", "after the sign-in", ctx.now())
        do("nt", stage_nt)
        do("hist", stage_hist)
        do("gold", stage_gold)
        do("of", stage_of)
        do("bars", stage_bars)
        do("raw", stage_raw)
        do("push", stage_push)
        # the click may wait a while for the history pieces (the hook picks up the rest)
        end = ctx.now() + 60.0 * wait_min
        while ctx.interactive and (s["stages"].get("hist") or {}).get("st") == "wait" and ctx.now() < end and ctx.left() > 600:
            ctx.sleep(60)
            do("hist", stage_hist)
        if do("verdict", stage_verdict) == "done" or res.get("hist", ("",))[0] == "done":
            do("push", stage_push)
        s["last_run"] = int(ctx.now())
        pct = overall_pct(s)
        s["stale_runs"] = int(s.get("stale_runs") or 0) + 1 if (from_hook and pct == s.get("last_pct")) else 0
        s["last_pct"] = pct
        if all((s["stages"].get(k) or {}).get("st") in ("done", "skip") for k in STAGES):
            s["all_done"] = int(ctx.now())
        save_state(ctx, s)
        write_tiny(ctx, s)
        return res


def _tag(st: str) -> str:
    return {"done": "OK]  ", "skip": "--]  ", "queued": "LATER]", "wait": "..]  ", "fail": "FIX] "}.get(st, "..]  ")


def summary_words(s: dict) -> list:
    st = s.get("stages") or {}
    later = [TITLES[k] for k in STAGES if (st.get(k) or {}).get("st") in ("queued", "wait")]
    fails = [(TITLES[k], (st.get(k) or {}).get("why", "")) for k in STAGES if (st.get(k) or {}).get("st") == "fail"]
    out = ["", "  ==== EXPORT ALL: where it stands ====", f"  Overall: {overall_pct(s)}%"]
    for k in STAGES:
        x = st.get(k) or {}
        out.append(f"  [{_tag(x.get('st', '-'))}] {TITLES[k]}: {x.get('why', 'not started')}")
    if later:
        out.append("  Queued: " + ", ".join(later) + ". The PC finishes these by itself every hour (16:00-01:50 ET weekdays, all "
                   "weekend), only when flat. Your phone shows the % (status post 'ex').")
    if fails:
        out.append("  The one thing to do: " + fails[0][0] + ": " + fails[0][1])
    elif not later:
        out.append("  All done. Nothing to do.")
    else:
        out.append("  Nothing to do: leave the PC on with NinjaTrader open tonight.")
    return out


def _below_normal() -> None:
    """The click runs at below-normal priority too (the hook's child already does): the bot always comes first."""
    try:
        if os.name == "nt":
            import ctypes
            ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000)
        else:
            os.nice(5)
    except Exception:  # noqa: BLE001
        pass


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="tools/export_all.py", description="one-click market data export (docs/EXPORT_ALL.md)")
    ap.add_argument("cmd", choices=["run", "status", "plan", "clean"])
    ap.add_argument("--interactive", action="store_true")
    ap.add_argument("--from-hook", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--wait-min", type=float, default=None)
    ap.add_argument("--budget", type=float, default=None)
    a = ap.parse_args(argv)
    if a.cmd == "plan":
        ls = bulk_lines()
        print(f"{len(ls)} pieces of <= {CHUNK_DAYS} days ({sum(1 for x in ls if x.startswith('NQ '))} NQ, "
              f"{sum(1 for x in ls if x.startswith('ES '))} ES); first: {ls[0]}; last: {ls[-1]}")
        gl = {r: gold_lines(r, dt.datetime.now(ET).date()) for r in GOLD}
        print(f"then gold and oil, only after those: {len(gl['GC'])} GC + {len(gl['CL'])} CL pieces, about "
              f"{round(sum(map(len, gl.values())) / 4)} minutes more at one piece per 15 s" + ("" if guard_knows() else " (add-on not ready for them)"))
        return 0
    ctx = Ctx(interactive=a.interactive, budget_s=a.budget or (3000 if a.from_hook else 3 * 3600),
              say=(lambda t: None) if a.quiet else None)
    if a.cmd == "status":
        print("\n".join(summary_words(load_state(ctx))))
        return 0
    if a.cmd == "clean":
        s = load_state(ctx)
        if os.path.isdir(out_dir(ctx)) and any(fn for _d, _n, fn in os.walk(out_dir(ctx))):
            print("  [..]   Files still wait for the upload: nothing removed.")
            return 1
        for p in (os.path.join(ctx.work, "stage.git"), os.path.join(ctx.work, "gz_cache")):
            shutil.rmtree(p, ignore_errors=True)
        print("  [OK]   Local staging copy removed (the private repo keeps everything; a later run continues from it).")
        return 0
    _below_normal()
    if a.interactive:
        ctx.say("  EXPORT ALL: market data -> your PRIVATE GitHub repo " + DATA_REPO + ". It never touches an order or the bot.")
    res = run(ctx, from_hook=a.from_hook, wait_min=(a.wait_min if a.wait_min is not None else (30 if a.interactive else 0)))
    if a.from_hook:
        try:
            from engine import export_hook
            export_hook.finished(res, work=ctx.work)
        except Exception:  # noqa: BLE001
            pass
    if not a.quiet:
        print("\n".join(summary_words(load_state(ctx))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
