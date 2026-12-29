"""Remote control of the PC bot from the phone, free, through GitHub (docs/REMOTE_CONTROL.md).

The owner edits ONE file, control/command.json on the branch `control` of this repo, in the GitHub app or on github.com
(the phone app's Remote page builds the exact JSON and opens the editor). Which repo (2026-11-20, control_source): the one
the PC updates from. With update_source.json (the backup repo since 2026-11-14: remote "olympus" = dcondax1-wq/olympus) the
branch `control` of THAT repo, so https://github.com/dcondax1-wq/olympus/edit/control/control/command.json; without the
file (or LE_UPDATE_SOURCE=origin) origin as before. GitHub-free mode (engine/nogithub.py) only turns it off when that
would be origin (the lost account), exactly like the auto-update. The PC server (a daemon thread, like the
auto-update one; on only with LE_REMOTE=1, which scripts/run_bot.ps1 sets) fetches that branch every ~60 s with the PC's
own git credentials (the same ones the heartbeat pushes with), reads the file and runs each new command once:

  {"id": "k-1760983320-ab12", "ts": 1760983320, "cmd": "kill"}
  {"id": "...", "ts": ..., "cmd": "stop", "now": false}        "now": true = flatten first, then stop
  or several at once: {"commands": [{...}, {...}]}

  kill      = HOLD TO KILL: flatten everything (NinjaTrader FLATTENEVERYTHING), stop, auto-resume OFF, autostart cleared
  stop      stop the bot once it is flat (a position / an armed setup finishes first); "now": true flattens and stops now
  flatten   close the open position now; the bot keeps running, no new entry until the next trading day
  update    the auto-update now (engine/autoupdate.run_update: flat, outside 01:50-16:00 ET on a weekday, the update
            source only (the backup's pc branch), fast-forward only, self-tests, roll back on failure), then a restart when
            it updated
  restart   restart the server (exit 75; run_bot.ps1 starts it again) when flat, supervised, and (while the bot runs)
            outside 01:50-16:00 ET on a weekday; the auto-resume brings an opted-in eval back
  status    push a fresh heartbeat now + a phone notice with the bot's status
  start     Sim / paper ONLY: {"cmd": "start", "account": "Sim101"}. A real account is always refused (MFFU: live trading
            only with the owner present). The start body is built here from scratch: no other field of the command is used.
  pause     {"cmd": "pause", "until": "HH:MM" | "tomorrow" | "YYYY-MM-DD", "keepalive": true (optional)}: no NEW entries
            until then (engine/entry_pause.py, checked in engine/guards.entry_problems); an open trade keeps its stop / target.
            Only ever blocks. "keepalive": true (the JSON bool; "true" as a string or anything else = false) lets ONLY the
            7-day keep-alive (engine/keepalive.py, 1 MNQ on an account whose MFFU clock is due) through; LIT, ATLAS, the
            extra accounts, BLITZ and the OF lane stay blocked.
  resume_entries   lift the pause (it does not undo a remote flatten's "no new entry today", nor start a stopped bot)
  present   "I'm at the desk" check-in from the phone ({"hours": N} optional, default 4): one line in data/presence.jsonl
            (engine/presence.py). With the optional presence_required guard (OFF) it lets entries through again.
  remove    {"cmd": "remove", "slot": "rapid3"}: switch ONE Rapid EOD slot off (rapid / rapid2 / rapid3: data/<slot>.json
            enabled + armed false, engine/account_cli's own Rapid off switch; owner 2026-12-13, the never-bought Rapid 50K).
            Only when flat, and only a slot NinjaTrader has NEVER seen (not in its fresh account list, no position file;
            unknown = refused): a real account is removed on the PC's Start page. It only ever takes an account AWAY (like
            stop): never arms, never sends or cancels an order. The running bot read its accounts at its start: the slot
            leaves at the next start; send "restart" right after it.
kill / stop / flatten / pause are also logged for the weekly hands-off score (engine/handsoff.py).

Never accepted: a start on a real account, any change of config / strategy / sizing / switches (no such command exists);
the one account change is remove, which only switches a Rapid EOD slot OFF.

Rules: each command needs a unique `id` (1-64 of A-Z a-z 0-9 . _ : -) and a `ts` (unix seconds, ms, or an ISO time);
anything older than 15 min (or > 5 min in the future: a wrong clock) is ignored, and every id is handled once: done ids
are kept in data/remote_done.json (gitignored), written BEFORE the command runs (a restart never runs it twice).
Every command gets a phone notice with its result (engine/push.py pc notices) and the heartbeat line
"remote: last cmd X done at HH:MM ET" (hb_field, engine/heartbeat.py "remote").

Security: anyone with write access to the repo can write the file. kill / stop / flatten / status only reduce risk or
read; update and restart are gated to flat + the auto-update checks; nothing here can open a trade on a real account.
remove is the one account change: a Rapid slot OFF only, refused for any account NinjaTrader lists or ever traded on.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import re
import subprocess
import threading
import time
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRANCH = "control"
CMD_FILE = "control/command.json"
LOCAL_REF = "refs/le/control"                      # a private ref: never touches FETCH_HEAD, the index or the work tree
DONE_PATH = os.path.join(ROOT, "data", "remote_done.json")     # gitignored
MAX_AGE_S = 15 * 60
PENDING_MAX_S = 18 * 3600                          # a 'stop once flat' older than this is dropped (a session is 02:00-15:55)
FUTURE_S = 5 * 60
EVERY_S = 60.0
KEEP_IDS = 300
TG_WAIT_S = 90.0                                   # a Telegram command waits this long for a running control pass
MAX_FILE = 16 * 1024
# day-zerotouch2 (owner 2026-11-24: "from my phone in under 30 seconds"): the phone's PC page (tools/web_public/pc/) opens GitHub's
# NEW-file page with the command already filled in (control/inbox/<id>.json): one tap on Commit, no copy / paste / select-all. The
# same rules hold for each inbox file (fresh id, 15-minute ts, each id once). Only the newest INBOX_MAX names are read; an inbox
# command older than INBOX_QUIET_S is skipped silently (old files stay on the branch: no notice storm after the PC was off).
INBOX_DIR = "control/inbox/"
INBOX_MAX = 12
INBOX_QUIET_S = 3600
TS_IN_NAME = re.compile(r"(?:^|[-_.])(\d{10})(?:[-_.]|$)")     # the epoch seconds in an inbox file name (pccore.build ids)
COMMANDS = ("kill", "stop", "flatten", "update", "restart", "status", "start", "pause", "resume_entries", "present",
            "add_account", "switch", "remove", "autoupdate")
REMOVE_SLOTS = ("rapid", "rapid2", "rapid3")      # remove: the Rapid EOD slots only (other accounts: the PC's Start page)
# day-zerotouch2: add_account = engine/account_cli.add (TRADE_HOME 4's own path): the account is added HELD (never armed; it joins the
# next START + phrase). switch = engine/pending_switch.request: only QUEUES a switch for the next START's phrase. Neither arms.
ADD_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._-]{2,59}$")
SAFE_CMDS = ("kill", "stop", "flatten", "pause", "status")      # run even when their id cannot be saved: they only lower the risk
HANDSOFF_CMDS = ("kill", "stop", "flatten", "pause")
ID_RE = re.compile(r"^[A-Za-z0-9._:\-]{1,64}$")


def control_source(cwd: str = ROOT, env=None, remote: str = "origin") -> dict:
    """Where the control branch is fetched from: {"remote", "url", "label"}. The default "origin" follows the update source
    (engine/autoupdate.source: update_source.json names the backup repo, remote "olympus"), so the phone's command reaches
    the PC through the repo it really updates from; origin is the lost account since 2026-11-14. Without the file, or with
    LE_UPDATE_SOURCE=origin: origin. Any other remote passed in is used as given. url: the fallback when that remote is not
    in the PC's git config yet (None for origin). label: "olympus (control)" (no account name). Never raises."""
    if remote and remote != "origin":
        return {"remote": remote, "url": None, "label": f"{remote} ({BRANCH})"}
    try:
        from .autoupdate import source
        s = source(cwd, env)
        if s.get("remote") and s["remote"] != "origin":
            # the label rides in the heartbeat to the public site: the remote's name only, never the account in the URL
            return {"remote": s["remote"], "url": s.get("url") or None, "label": f"{s['remote']} ({BRANCH})"}
    except Exception:
        pass
    return {"remote": "origin", "url": None, "label": f"origin ({BRANCH})"}


def enabled(env=None, root: str = ROOT) -> bool:
    env = os.environ if env is None else env
    try:
        from . import nogithub
        # GitHub-free mode (engine/nogithub.py) blocks origin only (the lost account); the backup repo still carries commands
        if nogithub.active(env, root) and control_source(root, env)["remote"] == "origin":
            return False
    except Exception:
        pass
    return env.get("LE_REMOTE", "0") == "1"


def _hm(t) -> str:
    return dt.datetime.fromtimestamp(float(t), ET).strftime("%H:%M")


# ---------------------------------------------------------------------- reading the command file
def fetch(cwd: str = ROOT, remote: str = "origin", branch: str = BRANCH, timeout=60, url: str | None = None) -> dict:
    """git fetch the control branch into LOCAL_REF and read control/command.json. {"ok", "text" | "error", "commit"}.
    url (control_source): used instead when `remote` is not in this checkout's git config (a PC not connected yet)."""
    try:
        # (2026-11-03) the network step goes through heartbeat.run_cmd: on Windows subprocess.run(timeout=) waits without a
        # limit for its pipes while git-remote-https / the credential manager hang, which would stall this thread and with
        # it every phone command (kill included). run_cmd uses temp files, kills the whole tree at the timeout, never prompts.
        from .heartbeat import _NET_CFG, _git_env, run_cmd

        def _go(where):
            return run_cmd(["git", *_NET_CFG, "fetch", "-q", "--no-tags", where, f"+refs/heads/{branch}:{LOCAL_REF}"], cwd=cwd,
                           timeout=timeout, env=_git_env())
        # security 2026-12-15 (night-1215-security): commands (kill / flatten / stop / update) only from the trusted backup repo,
        # never from whatever origin is (on an old PC: the retired account, whose name someone else could register)
        from .autoupdate import trusted_url
        g = subprocess.run(["git", "remote", "get-url", remote], cwd=cwd, capture_output=True, text=True, timeout=30)
        have = g.stdout.strip() if g.returncode == 0 else ""
        if (have and not trusted_url(have)) or (not have and not trusted_url(url or remote)):
            return {"ok": False, "error": "the control branch source is not the trusted backup repo: commands ignored"}
        r = _go(remote)
        if r.returncode and url and "does not appear to be a git repository" in (r.err or "").lower():
            r = _go(url)
        if r.returncode:
            # the error rides in the heartbeat to the public site: never the repo URL (it carries the account name)
            err = re.sub(r"(?i)\b(https?|ssh|git)://\S+|[\w.-]+@github\.com[:/]\S+", "<the repo>", r.err or "")
            return {"ok": False, "error": f"no control branch yet on {remote} (python tools/init_control_branch.py makes it)"
                    if "couldn't find remote ref" in err.lower() else (err[-200:] or "git fetch failed")}
        c = subprocess.run(["git", "rev-parse", LOCAL_REF], cwd=cwd, capture_output=True, text=True, timeout=30)
        s = subprocess.run(["git", "show", f"{LOCAL_REF}:{CMD_FILE}"], cwd=cwd, capture_output=True, timeout=30)
        # q-engine 12-26: a missing / oversized command.json never hides the one-tap files in control/inbox/ (a kill there)
        inbox = read_inbox(cwd) if s.returncode or len(s.stdout) > MAX_FILE else []
        if inbox:
            return {"ok": True, "text": "", "commit": c.stdout.strip()[:10], "inbox": inbox}
        if s.returncode:
            return {"ok": False, "error": f"no {CMD_FILE} on the control branch", "commit": c.stdout.strip()[:10]}
        if len(s.stdout) > MAX_FILE:
            return {"ok": False, "error": f"{CMD_FILE} is larger than {MAX_FILE // 1024} KB: ignored"}
        return {"ok": True, "text": s.stdout.decode("utf-8", errors="replace"), "commit": c.stdout.strip()[:10],
                "inbox": read_inbox(cwd)}
    except Exception as e:
        return {"ok": False, "error": f"{e.__class__.__name__}: {e}"}


def read_inbox(cwd: str = ROOT, ref: str = LOCAL_REF) -> list:
    """The newest INBOX_MAX files of control/inbox/ at the fetched control commit -> [text]. [] when there is none. Never raises."""
    try:
        ls = subprocess.run(["git", "ls-tree", "--name-only", f"{ref}:{INBOX_DIR.rstrip('/')}"], cwd=cwd, capture_output=True,
                            text=True, timeout=30)
        if ls.returncode:
            return []
        # red team 2026-11-24: newest by the time IN the name (the phone's ids are <cmd>-<ts>-<rnd>), never by the name itself:
        # sorted by name, a pile of old status-* / update-* files sorted after every new pause-* / restart-* / resume_* file, so
        # once 12 of them were on the branch a new Pause tap was never read
        def _ts(n):
            m = TS_IN_NAME.search(n)
            return (int(m.group(1)) if m else 0, n)
        names = sorted((n.strip() for n in ls.stdout.splitlines() if n.strip().endswith(".json")), key=_ts)
        out = []
        for n in names[-INBOX_MAX:]:
            r = subprocess.run(["git", "show", f"{ref}:{INBOX_DIR}{n}"], cwd=cwd, capture_output=True, timeout=30)
            if r.returncode == 0 and len(r.stdout) <= MAX_FILE:
                out.append(r.stdout.decode("utf-8", errors="replace"))
        return out
    except Exception:  # noqa: BLE001
        return []


def parse(text: str) -> list:
    """The command objects of the file: one object, or {"commands": [...]}. Bad JSON -> []."""
    try:
        d = json.loads(text or "")
    except Exception:
        return []
    if isinstance(d, dict) and isinstance(d.get("commands"), list):
        return [c for c in d["commands"] if isinstance(c, dict)][:20]
    return [d] if isinstance(d, dict) else []


def parse_ts(v):
    """Unix seconds, unix ms or an ISO time (Z / offset; no offset = UTC) -> seconds, else None."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        try:
            x = float(v)
        except OverflowError:                        # an integer with hundreds of digits
            return None
        if not math.isfinite(x):                     # JSON NaN / Infinity: NaN never expired, Infinity broke the whole pass
            return None
        return x / 1000.0 if x > 1e12 else x
    if isinstance(v, str) and v.strip():
        s = v.strip()
        if re.fullmatch(r"\d+(\.\d+)?", s):
            return parse_ts(float(s))
        try:
            d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
            if d.tzinfo is None:
                d = d.replace(tzinfo=dt.timezone.utc)
            return d.timestamp()
        except ValueError:
            return None
    return None


def screen(c: dict, now: float, done: dict) -> str | None:
    """None when the command may run, else why it is ignored: 'blank' (the template: silent), 'duplicate' (silent),
    or a reason the owner is told about."""
    cid = c.get("id")
    cmd = str(c.get("cmd") or "").strip().lower()
    if not cid and cmd in ("", "none"):
        return "blank"
    if cmd in ("", "none"):
        return "blank"
    if not isinstance(cid, str) or not ID_RE.match(cid):
        return "bad id (1-64 letters, digits . _ : -)"
    if cid in done:
        return "duplicate"
    if cmd not in COMMANDS:
        return f"unknown command {cmd[:20]!r} (allowed: {', '.join(COMMANDS)}); config / strategy changes are never accepted"
    ts = parse_ts(c.get("ts"))
    if ts is None:
        return "no valid ts"
    if now - ts > MAX_AGE_S:
        return f"too old (sent {int((now - ts) // 60)} min ago; commands expire after {MAX_AGE_S // 60} min)"
    if ts - now > FUTURE_S:
        return "ts is in the future (check the phone's clock)"
    return None


# ---------------------------------------------------------------------- done ids (data/remote_done.json)
def load_done(path: str = DONE_PATH) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


_DONE_MX = threading.RLock()                       # remote_done.json: the control pass and the phone notice's receipt thread


def save_done(d: dict, path: str = DONE_PATH):
    with _DONE_MX:
        _save_done(d, path)


def _save_done(d: dict, path: str):
    ids = d.get("done") or {}
    if len(ids) > KEEP_IDS:                         # keep the newest KEEP_IDS
        d["done"] = dict(sorted(ids.items(), key=lambda kv: float((kv[1] or {}).get("t") or 0))[-KEEP_IDS:])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1)
    from .fsutil import replace as _fs_replace   # retried: Windows / OneDrive lock the target a moment
    _fs_replace(tmp, path)


def hb_field(path: str | None = None, env=None, now=None) -> dict:
    """The heartbeat's "remote" block: {"on", "last": "remote: last cmd kill done at 14:02 ET", "pending_stop", "error"}."""
    d = load_done(path or DONE_PATH)
    last = d.get("last") or {}
    line = None
    if last.get("cmd"):
        line = f"remote: last cmd {last['cmd']} {last.get('status') or 'done'} at {_hm(last.get('t') or 0)} ET"
    out = {"on": enabled(env), "via": control_source(ROOT, env)["label"], "last": line, "status": last.get("status"), "t": last.get("t"),
           "pending_stop": bool(d.get("pending_stop")), "error": (d.get("fetch") or {}).get("error"),
           # day-notifyfix: which command, where its phone notice went, and the control commit the PC last read (the cloud's proof)
           "id": str(last.get("id") or "")[:64] or None, "notice": last.get("notice"), "seen": d.get("seen")}
    out.update(_extras(os.path.dirname(path or DONE_PATH), now))
    return out


def _extras(folder: str, now=None) -> dict:
    """The pause, presence and hands-off blocks that ride with "remote" to the cloud and the phone's live.json (small).
    Never raises."""
    out = {}
    try:
        from . import entry_pause
        p = entry_pause.active(now, path=os.path.join(folder, entry_pause.NAME))
        out["pause"] = ({"until": p["until"], "label": p.get("label"), "src": p.get("src"), "keepalive": p.get("keepalive") is True}
                        if p else None)
    except Exception:
        pass
    try:
        from . import presence, guards
        cfg = guards.config(None)
        out["presence"] = presence.compact(path=os.path.join(folder, "presence.jsonl"), cfg=cfg)
    except Exception:
        pass
    try:
        from . import handsoff
        out["handsoff"] = handsoff.compact(path=os.path.join(folder, "handsoff.jsonl"),
                                           presence_path=os.path.join(folder, "presence.jsonl"))
    except Exception:
        pass
    try:                                         # manual steps this week (engine/autopilot.py, docs/AUTOPILOT.md)
        from . import autopilot
        out["autopilot"] = autopilot.compact(folder, now)
    except Exception:
        pass
    return out


# ---------------------------------------------------------------------- the controller
def default_notify(title: str, body: str, key: str, on_done=None) -> str:
    """The phone notice of a remote command. day-notifyfix 2026-11-23 (the owner's 'status' at 17:35 ET reached no phone, and
    the cloud could not even see why): the owner ASKED for this answer, so it goes through EVERY channel the PC has (Telegram,
    Discord, the private ntfy topic AND the Olympus app; need = all), it is never dropped by a notify_settings type switch or
    the bus being off (kind "remote": no notify_type), and on_done gets the per-channel receipt (recorded in remote_done.json
    "last.notice" and posted in the public status feed's "rc" block). Falls back to engine/autoupdate.notify (old path) when
    no channel exists. Returns the bus result."""
    r = "bad"
    try:
        from . import alert_bus as AB
        ev = {"kind": "remote", "key": key, "title": title, "body": body, "need": 9, "report": True}
        r = AB.send_critical(ev, on_done=on_done)      # bus on: every channel; else the private ntfy topic + the Olympus app
    except Exception:
        r = "bad"
    if r in ("sent", "queued", "dup"):
        return r
    try:
        from . import autoupdate
        autoupdate.notify(title, body, key=key)
    except Exception:
        pass
    if on_done:
        try:
            on_done({"ok": False, "receipts": {}, "failed": {"bus": r}})
        except Exception:
            pass
    return r


def notice_line(res: dict) -> str:
    """'ntfy ok, the Olympus app ok' / 'ntfy FAILED (no private ntfy topic)': where a remote answer went. No ids, no topics."""
    try:
        from .alert_bus import NAMES
    except Exception:
        NAMES = {}
    res = res if isinstance(res, dict) else {}
    parts = [f"{NAMES.get(c, c)} ok" for c in (res.get("receipts") or {})]
    parts += [f"{NAMES.get(c, c)} FAILED ({str(w)[:40]})" for c, w in (res.get("failed") or {}).items()]
    return (", ".join(parts) or "no channel")[:200]


def _held(bot) -> tuple:
    """(the LIT position really on the account or None, '' or what another account holds) for the status answer (q-engine 12-26):
    the model also shows a trade that was never sent (entries paused), and ATLAS's open trade was answered as 'flat'. No account Names."""
    pos = (getattr(bot, "state", None) or {}).get("position")
    if getattr(bot, "_open_routed", 0) is None and not (getattr(getattr(bot, "adapter", None), "legs", None) or []):
        pos = None
    from .autoupdate import extra_flat_reason
    o = extra_flat_reason(bot)
    who = "" if not o else "other accounts unknown" if o.startswith("cannot tell") else \
        ("ATLAS" if o.startswith("ATLAS") else "another account") + " has a trade open"
    pos = pos if isinstance(pos, dict) and pos else None
    if pos is None and not who and getattr(bot, "_open_routed", None) is not None:       # ATLAS on this account, or one the model lost
        who = "a trade is open"
    return pos, who


def bot_status_text(bot) -> str:
    """One-line status for the phone: running, adapter / account, position, kill, LIT stage, version."""
    st = getattr(bot, "state", None) or {}
    cfg = getattr(bot, "cfg", None) or {}
    parts = ["RUNNING" if getattr(bot, "running", False) else "STOPPED"]
    if cfg:
        acct = getattr(getattr(bot, "adapter", None), "account", None) or cfg.get("nt_account")
        parts.append(f"{cfg.get('adapter', 'paper')}{(' ' + str(acct)) if acct else ''}")
    pos, other = _held(bot)
    parts.append(f"{'LONG' if pos.get('dir') == 1 else 'SHORT'} {pos.get('qty')} open" if pos else other or "flat")
    if pos and other:
        parts.append(other)
    if getattr(bot, "kill", False):
        parts.append("KILL flag on")
    try:
        from .accounts import _lit_stage
        stg = _lit_stage(st).get("stage")
        if stg:
            parts.append(f"LIT stage {stg}")
    except Exception:
        pass
    h = getattr(bot, "health", None) or {}
    if h.get("data_age_s") is not None:
        parts.append(f"feed age {int(h['data_age_s'])} s")
    if h.get("entries_blocked"):
        parts.append("entries blocked (feed stale)")
    try:
        from .autoupdate import version
        v = version().get("sha")
        if v:
            parts.append(f"version {v}")
    except Exception:
        pass
    return " · ".join(parts)


def status_sentence(bot) -> str:
    """day-notify-fix: the bot's status as ONE plain sentence for the phone (Telegram /status, 'PC is back up'): no account id, no
    'ninjatrader', 'LIT stage' or version code. 'ℹ️ Bot status: running, flat, data 4 s old.' Never raises."""
    try:
        from .msg_style import E, one
        if not getattr(bot, "running", False):
            return one(f"{E['alarm']} Bot status: stopped, press START BOT on the PC.")
        bits = []
        pos, other = _held(bot)
        if pos:
            bits.append(f"in a {'Long' if pos.get('dir') == 1 else 'Short'} {pos.get('qty') or ''} MNQ".replace("  ", " "))
        elif not other:
            bits.append("flat")
        if other:
            bits.append(other)
        h = getattr(bot, "health", None) or {}
        if h.get("entries_blocked"):
            bits.append("data stale, no new entries")
        elif h.get("data_age_s") is not None:
            bits.append(f"data {int(h['data_age_s'])} s old")
        if getattr(bot, "kill", False):
            return one(f"{E['warn']} Bot status: running with the kill switch on, {', '.join(bits)}.")
        return one(f"{E['info']} Bot status: running, {', '.join(bits)}.")
    except Exception:
        return "ℹ️ Bot status: unknown."


def extras_failed(r: dict) -> str:
    """'' or 'account_b, rapid_atlas NOT closed': the other accounts of BOT.flatten_now whose close was refused. The slot ids
    only, never an account Name or its error text (the line reaches the public status feed)."""
    bad = [str(x.get("id") or "?") for x in (r.get("extras") or []) if isinstance(x, dict) and x.get("ok") is False and x.get("id") != "of_lane"]
    return f"{', '.join(bad[:6])} NOT closed" if bad else ""


def extras_closed(r: dict) -> bool:
    """An account other than the main one was closed by this flatten (the paper lane's own note is not a trade)."""
    return any(isinstance(x, dict) and x.get("ok") and x.get("id") != "of_lane" for x in r.get("extras") or [])


LAST = None                          # the running RemoteControl (engine/nocmd.py: the phone page's Control list)


def _quiet(log):
    """log that never raises: a closed console between a kill and its notice left the owner without an answer, and one between
    'restart' and the exit left the bot not restarted."""
    def go(text):
        try:
            log(text)
        except Exception:  # noqa: BLE001
            pass
    return go


class RemoteControl:
    """Daemon thread in server.py. hooks (server.py fills them; tests pass fakes):
      kill()      -> dict   the HOLD TO KILL path (auto-resume off, BOT.kill_switch, autostart cleared)
      stop()      -> dict   POST /api/live/stop (BOT.stop + autostart cleared)
      flatten()   -> dict   BOT.flatten_now
      start(body) -> dict   the start hook (BOT.start + autostart record); remote = Sim / paper only
      beat()      -> dict   one heartbeat push now
      exit(code)            leave the server with that code (75: run_bot.ps1 restarts it)
      update()    -> dict   engine/autoupdate run_update + record (optional: the default runs the real one)
    """

    def __init__(self, bot, hooks: dict | None = None, cwd: str = ROOT, remote: str = "origin", branch: str = BRANCH,
                 done_path: str = DONE_PATH, clock=time.time, notify=None, log=print, every_s: float = EVERY_S, env=None):
        self.bot, self.hooks, self.cwd, self.remote, self.branch = bot, dict(hooks or {}), cwd, remote, branch
        self.done_path, self.clock, self.notify, self.log, self.every_s = done_path, clock, notify or default_notify, _quiet(log), every_s
        self.env = env
        folder = os.path.dirname(done_path)            # data/ on the PC: presence.jsonl, handsoff.jsonl
        self.presence_path = os.path.join(folder, "presence.jsonl")
        sp = getattr(bot, "state_path", None)
        from . import entry_pause, handsoff
        self.pause_path = entry_pause.path_for(bot) if sp else os.path.join(folder, entry_pause.NAME)
        self.handsoff_path = handsoff.path_for(bot) if sp else os.path.join(folder, "handsoff.jsonl")
        self._stop = threading.Event()
        self._thread = None
        self._tg_thread = None
        self.tg = None
        self._via_tg = False
        self._err_at = 0.0
        self.busy = False
        self._cut_checked = False
        self._ran = {}                                 # ids handled by THIS process: never twice even when remote_done.json cannot be saved
        global LAST
        LAST = self

    # ---- helpers
    def _env(self):
        return os.environ if self.env is None else self.env

    def _save(self, d: dict) -> bool:
        """save_done that never raises: a full disk / a locked file must not stop a kill, a flatten or a stop."""
        try:
            save_done(d, self.done_path)
            return True
        except Exception as e:  # noqa: BLE001
            try:
                self.log(f"[remote] remote_done.json not saved: {e.__class__.__name__}: {e}")
            except Exception:  # noqa: BLE001
                pass
            return False

    def _flat(self) -> str | None:
        from .autoupdate import bot_flat_reason
        return bot_flat_reason(self.bot)

    def _hook(self, name, *a):
        fn = self.hooks.get(name)
        if not callable(fn):
            return {"ok": False, "error": f"no {name} hook"}
        try:
            return dict(fn(*a) or {"ok": True})
        except Exception as e:
            return {"ok": False, "error": f"{e.__class__.__name__}: {e}"}

    def _finish(self, d: dict, cid: str, cmd: str, status: str, msg: str, now: float, title: str | None = None, reply=None,
                tg: dict | None = None):
        rec = {"cmd": cmd, "t": int(now), "status": status, "msg": str(msg)[:300]}
        if tg:
            rec["tg"] = {k: v for k, v in tg.items() if k == "mid"}
        d.setdefault("done", {})[cid] = rec
        d["last"] = {"id": cid, **rec}
        self._ran[cid] = rec
        self._save(d)
        self.log(f"[remote] {cmd} ({cid}): {status}: {msg}")
        if cmd in HANDSOFF_CMDS and status == "done" and not re.search(r"already stopped|never started", str(msg)):
            try:                                       # the journal line only: never in the way of the owner's answer
                from . import handsoff
                handsoff.record(cmd, "phone", str(msg)[:160], now=now, path=self.handsoff_path)
            except Exception as e:  # noqa: BLE001
                self.log(f"[remote] hands-off journal not written: {e.__class__.__name__}: {e}")
        t, b, k = title or f"Remote {cmd}: {status}", str(msg)[:500], f"remote:{cid}:{status}"
        if reply is not None:                          # Telegram (engine/tg_cmd.py): the receipt is the reply to the owner's message
            ok = False
            txt = f"{t}\n{b}"
            try:                                       # day-notify-fix: ONE plain sentence (was "RUNNING · ninjatrader <account> · LIT stage ...")
                if str(os.environ.get("LE_TG_PRETTY", "1")).strip() != "0":
                    from . import msg_style
                    txt = status_sentence(self.bot) if cmd == "status" and status == "done" else \
                        msg_style.sentence({"kind": "remote", "key": k, "report": True}, t, b)
            except Exception:  # noqa: BLE001
                pass
            try:
                ok = bool(reply(txt))
            except Exception:  # noqa: BLE001
                ok = False
            self._noticed(cid, {"ok": ok, "receipts": {"telegram": 1} if ok else {}, "failed": {} if ok else {"telegram": "reply"}})
            return
        if self.notify is default_notify:
            self.notify(t, b, k, on_done=lambda res, _c=cid: self._noticed(_c, res))
        else:
            self.notify(t, b, k)

    def _noticed(self, cid: str, res: dict):
        """Where the phone notice of command cid went (alert_bus result), kept in remote_done.json "last.notice". Never raises."""
        try:
            with _DONE_MX:                           # read + write in one piece: else it wrote an old copy over a newer command's id
                d = load_done(self.done_path)
                last = d.get("last") or {}
                if last.get("id") == cid:
                    last["notice"] = {"ok": bool((res or {}).get("ok")), "line": notice_line(res), "t": int(self.clock())}
                    d["last"] = last
                    save_done(d, self.done_path)
        except Exception:
            pass

    # ---- the commands
    def run_cmd(self, c: dict, d: dict, now: float) -> tuple:
        """(status, message). status: done | refused | failed | pending."""
        cmd = str(c.get("cmd")).strip().lower()
        bot = self.bot
        if cmd == "kill":
            r = self._hook("kill")
            return ("done", "KILL: flattened everything, bot stopped, auto-resume OFF. Start it again at the PC.") if r.get("ok") \
                else ("failed", f"kill NOT confirmed ({r.get('error')}): flatten in NinjaTrader / the MFFU app NOW")
        if cmd == "flatten":
            if not (getattr(bot, "cfg", None) or {}):
                return "done", "the bot was never started: nothing to flatten"
            r = self._hook("flatten")
            bad = extras_failed(r)
            if not r.get("ok") or bad:
                why = "; ".join(x for x in ((None if r.get("ok") else str(r.get("error") or (r.get("result") or {}).get("error"))), bad) if x)
                return "failed", f"flatten NOT confirmed ({why}): check NinjaTrader"
            return "done", ("position closed" if r.get("had_position") or extras_closed(r) else "no open position") + \
                "; the bot keeps running, no new entry until the next trading day"
        if cmd == "stop":
            if not getattr(bot, "running", False):
                self._hook("stop")                   # clears a left-over autostart record too
                return "done", "the bot was already stopped"
            if c.get("now") is True:
                fr = self._hook("flatten")
                r = self._hook("stop")
                bad = extras_failed(fr)
                ok = fr.get("ok") and r.get("ok") and not bad
                return ("done" if ok else "failed"), ("flattened and stopped" if ok else
                                                      f"flatten {fr.get('ok')} / stop {r.get('ok')}{' / ' + bad if bad else ''}: check NinjaTrader")
            why = self._flat()
            if why:
                d["pending_stop"] = {"id": c.get("id"), "t": int(now)}
                return "pending", f"will stop once flat ({why})"
            r = self._hook("stop")
            return ("done", "bot stopped (it was flat)") if r.get("ok") else ("failed", f"stop failed: {r.get('error')}")
        if cmd == "status":
            return "done", bot_status_text(bot)          # the fresh heartbeat goes out right after (tick)
        if cmd == "start":
            return self._start(c)
        if cmd in ("pause", "resume_entries", "present"):
            return self._owner(cmd, c, now)
        if cmd == "add_account":
            return self._add_account(c)
        if cmd == "switch":
            return self._switch(c, now)
        if cmd == "remove":
            return self._remove(c)
        if cmd == "autoupdate":
            return self._autoupdate(c, now)
        if cmd in ("update", "restart"):
            # day-handsfree: 'force' (also park strategy / account / rule files: git stash) only from the owner's own Telegram chat
            return self._gated(cmd, now, force=c.get("force") is True and getattr(self, "_via_tg", False))
        return "refused", "unknown command"

    def _start(self, c: dict) -> tuple:
        from .ninjatrader import is_sim
        acct = str(c.get("account") or "Sim101").strip()
        if getattr(self.bot, "running", False):
            return "refused", "the bot is already running"
        if acct.lower() == "paper":
            body = {"sym": "NQ", "tf": "5m", "adapter": "paper", "poll_sec": 60, "data_source": "ninjatrader"}
        elif is_sim(acct):
            body = {"sym": "NQ", "tf": "5m", "adapter": "ninjatrader", "armed": True, "poll_sec": 60,
                    "data_source": "ninjatrader", "nt_account": acct}
            folder = (getattr(self.bot, "cfg", None) or {}).get("nt_folder")
            if folder:
                body["nt_folder"] = folder
        else:
            return "refused", (f"{acct[:40]} is a REAL account: a remote start is never allowed (MFFU: live trading only with "
                               "you at the PC). Remote start works on Sim accounts only.")
        r = self._hook("start", body)
        return ("done", f"started on {acct}") if r.get("ok") else ("failed", f"start failed: {r.get('error')}")

    def _add_account(self, c: dict) -> tuple:
        """{"cmd": "add_account", "plan": "builder25k", "name": "<NinjaTrader Name>", "funded": false, "bots": "lit"}: every field
        checked, idempotent (a Name already added = done, nothing changed), added HELD (account_cli.add never arms)."""
        from . import account_cli as AC
        plan = str(c.get("plan") or "").strip().lower()
        name = str(c.get("name") or "").strip()
        bots = c.get("bots")
        funded = c.get("funded", False)
        if plan not in AC.PLANS:
            return "refused", f"plan must be one of {', '.join(AC.PLANS)}"
        if not ADD_NAME_RE.match(name):
            return "refused", "name: the account Name exactly as NinjaTrader's Accounts tab shows it (3-60 letters, digits, space . _ -)"
        if not isinstance(funded, bool):
            return "refused", "funded must be true or false"
        if bots is not None and (not isinstance(bots, str) or bots.strip().lower() not in AC.PLANS[plan]["ok"]):
            return "refused", f"bots for {AC.PLANS[plan]['label']}: {', '.join(AC.PLANS[plan]['ok'])}"
        short = ".." + name[-4:]
        try:
            rows = AC.inventory()
        except Exception:  # noqa: BLE001
            rows = []
        if any(r.get("name") == name for r in rows):
            return "done", f"[OK] {short} is already added (nothing changed); arm it at the PC with START + the phrase"
        fn = self.hooks.get("add_account") or (lambda **kw: AC.add(**kw))
        try:
            r = fn(plan=plan, name=name, bots=bots.strip().lower() if isinstance(bots, str) else None, funded=funded)
        except Exception as e:  # noqa: BLE001
            r = {"ok": False, "error": f"{e.__class__.__name__}: {e}"}
        if not r.get("ok"):
            return "refused", f"not added: {str(r.get('error'))[:200]}"
        return "done", (f"[OK] added {short} ({AC.PLANS[plan]['label']}{' funded' if funded else ''}), held: arm it at the PC "
                        "with START + the phrase (it joins the next START by itself)")

    def _remove(self, c: dict) -> tuple:
        """{"cmd": "remove", "slot": "rapid3"} (owner 2026-12-13: "you need to remove it on your own", the Rapid EOD 50K slot that
        was never bought). The same off switch as account_cli.remove's Rapid branch, by SLOT (never by Name: a Name could match
        another row): data/<slot>.json enabled + armed false, the Name leaves the allowlist when no other row uses it. Refused
        while not flat (an open trade there keeps being managed until it is closed). Idempotent: an off slot = done, nothing
        changed. The message never carries the account Name (the heartbeat line reaches the public site)."""
        slot = str(c.get("slot") or "").strip().lower()
        if slot not in REMOVE_SLOTS:
            return "refused", f"slot must be one of {', '.join(REMOVE_SLOTS)} (a Rapid EOD slot); other accounts: the PC's Start page"
        why = self._flat()
        if why:
            return "refused", f"not flat ({why}): send it again after the trade"
        from . import account_cli as AC
        fn = self.hooks.get("remove_slot")
        if not callable(fn):
            try:
                row = next((x for x in AC.inventory() if x.get("role") == "rapid" and x.get("id") == slot), None)
            except Exception as e:  # noqa: BLE001
                return "failed", f"{slot} NOT removed (accounts unreadable: {e.__class__.__name__}): use the PC's Start page"
            if row is not None:
                real = self._real_account(str(row.get("name") or ""))
                if real:
                    return "refused", f"{slot} NOT removed: {real}. Only a slot NinjaTrader has never seen can go from the phone; " \
                                      "a real account: the PC's Start page"
        try:
            if callable(fn):
                r = dict(fn(slot) or {})
            else:
                rows = AC.inventory()
                row = next((x for x in rows if x.get("role") == "rapid" and x.get("id") == slot), None)
                if row is None:
                    return "done", f"the {slot} slot is already off (nothing changed)"
                rp = AC._rapid()
                rp.off(None if slot == "rapid" else rp.slot_path(slot))
                nm = str(row.get("name") or "")
                if nm and not any(x.get("name") == nm for x in AC.inventory()):
                    AC._allow(nm, remove=True)
                r = {"ok": rp.read(None if slot == "rapid" else rp.slot_path(slot)) is None}
        except Exception as e:  # noqa: BLE001
            return "failed", f"{slot} NOT removed ({e.__class__.__name__}): use the PC's Start page"
        if r.get("already"):
            return "done", f"the {slot} slot is already off (nothing changed)"
        if not r.get("ok"):
            return "failed", f"{slot} NOT removed ({str(r.get('error') or 'still on')[:120]}): use the PC's Start page"
        tail = (" The running bot still has it until it restarts: send restart." if getattr(self.bot, "running", False)
                else " It is gone at the next start.")
        return "done", f"{slot} switched off (disarmed, no new trades on it).{tail}"

    def _real_account(self, name: str) -> str | None:
        """Red team 2026-12-13 (a typo "rapid" for "rapid3" would switch a bought account off with no alarm, and re-adding it
        restarts the eval): why this Name is (or may be) a real NinjaTrader account, None only when NinjaTrader is up, lists its
        accounts (le_feed accounts.csv fresh) WITHOUT this one, and has no position file for it (it never traded there).
        Unknown = refused (fails closed). Never raises."""
        try:
            if not name:
                return "the slot has no account Name"
            from .broker_balance import read as _bb_read
            from .ninjatrader import default_folder
            folder = (getattr(self.bot, "cfg", None) or {}).get("nt_folder") or default_folder()
            r = _bb_read(folder)
            if not r.get("ok"):
                return f"cannot check NinjaTrader's account list ({str(r.get('why') or 'not fresh')[:80]})"
            low = name.strip().lower()
            if any(n.strip().lower() == low and x.get("fresh") for n, x in (r.get("rows") or {}).items()):
                return "NinjaTrader lists this account right now (it exists)"
            try:
                files = os.listdir(os.path.join(folder, "outgoing"))
            except OSError:
                files = []
            suffix = f"_{low}_position.txt"
            if any(f.lower().endswith(suffix) for f in files):
                return "NinjaTrader has a position file for this account (it traded there)"
            return None
        except Exception as e:  # noqa: BLE001
            return f"cannot check NinjaTrader ({e.__class__.__name__})"

    def _switch(self, c: dict, now: float) -> tuple:
        from . import pending_switch
        try:
            from .go import _ps_path
            path = self.hooks.get("ps_path") or _ps_path()
        except Exception:  # noqa: BLE001
            path = None
        r = pending_switch.request(str(c.get("key") or ""), via="phone", cid=str(c.get("id")), path=path, now=now)
        return ("done", r["say"]) if r.get("ok") else ("refused", r.get("error") or "not queued")

    def _autoupdate(self, c: dict, now: float) -> tuple:
        """{"cmd": "autoupdate", "on": true|false} (owner 2026-12-15: "update without messing with trading"): the daily
        auto-update switch (the same file as the PC dashboard's toggle / python -m engine.autoupdate --enable). It only says
        WHEN the PC may install code from the update source (olympus/pc, which a repo writer can already send with 'update'):
        17:02 ET + hourly outside trading time, flat only, self-tests and rollback, and a real account without auto-resume
        still waits for Friday/Saturday. Nothing about the strategy, the size or arming changes."""
        from . import autoupdate as au
        on = c.get("on")
        if not isinstance(on, bool):
            return "refused", 'send "on": true or "on": false'
        path = self.hooks.get("autoupdate_path") or au.STATE_PATH
        s = au.load_state(path)
        s["enabled"] = on
        s["changed_at"] = int(now)
        au.save_state(s, path)
        try:
            au.file_log(f"auto-update turned {'ON' if on else 'OFF'} by the owner (phone)")
        except Exception:  # noqa: BLE001
            pass
        if not on:
            return "done", "daily auto-update OFF: new code installs only when you send update"
        if self._env().get("LE_AUTOUPDATE") == "0":
            return "done", "switch saved ON, but LE_AUTOUPDATE=0 on this PC still blocks it (remove it from .env.local.ps1)"
        why = au.restart_safe_reason(self.bot)
        if why:
            return "done", ("daily auto-update ON, but " + why + ": with no auto-resume an update still waits for Friday or "
                            "Saturday 17:02 ET")
        return "done", ("daily auto-update ON: new code installs at 17:02 ET (or later in the evening) only when flat, "
                        "self-tests first, and the bot comes back armed by itself (auto-resume)")

    def _owner(self, cmd: str, c: dict, now: float) -> tuple:
        """pause / resume_entries / present: files only (engine/entry_pause.py, engine/presence.py); no order is sent."""
        from . import entry_pause, presence
        if cmd == "pause":
            ka = c.get("keepalive") is True              # strict: only the JSON bool true
            r = entry_pause.set_pause(c.get("until"), now, self.pause_path, src="phone", cid=str(c.get("id")), keepalive=ka)
            if not r.get("ok"):
                return "refused", f"pause not set: {r.get('error')}"
            open_ = isinstance((getattr(self.bot, "state", None) or {}).get("position"), dict)
            return "done", (f"no new entries until {r['label']}" + ("; the 7-day keep-alive still runs" if ka else "")
                            + ("; the open trade keeps its stop and target" if open_ else "")
                            + ". Send resume_entries to lift it.")
        if cmd == "resume_entries":
            was = entry_pause.clear(self.pause_path, now)
            if not was and entry_pause.active(now, self.pause_path):
                return "failed", "the pause is NOT lifted (the PC could not write its data folder): no new entries still. Send it again"
            extra = ""
            if getattr(self.bot, "_no_entries_day", None):
                extra = " (a remote flatten earlier today still holds new entries until the next trading day)"
            if not getattr(self.bot, "running", False):
                extra += " The bot is stopped: start it at the PC."
            return "done", ("pause lifted: new entries allowed again" if was else "no pause was running") + extra
        row = presence.check_in("phone", c.get("hours"), now, self.presence_path)
        return "done", f"checked in from the phone: present until {presence._hm(row['t'] + int(row['hours'] * 3600))} ET"

    def _gated(self, cmd: str, now: float, force: bool = False) -> tuple:
        from . import autoupdate as au
        env = self._env()
        if env.get("LE_SUPERVISED") != "1":
            return "refused", "this server is not run by scripts\\run_bot.ps1, so it would not come back after a restart"
        why = self._flat()
        if why:
            return "refused", f"not flat ({why}): send it again after the trade / setup"
        if cmd == "restart":
            if getattr(self.bot, "running", False) and au.in_blackout(now):
                return "refused", "trading hours (no restart 01:50-16:00 ET on a weekday while the bot runs)"
            return "restart", "server restarting: back in ~10 s (Sim resumes by itself; the eval only with auto-resume on)"
        w = au.window_reason(now, "manual")
        if w:
            return "refused", w
        fn = self.hooks.get("update")
        try:
            res = (fn(force=True) if force else fn()) if callable(fn) else self._real_update(now, force=force)
        except Exception as e:
            return "failed", f"update error: {e.__class__.__name__}: {e}"
        st = res.get("status")
        pk = parked_line(res.get("parked"))
        if res.get("restart"):
            return "restart", f"updated {str(res.get('old') or '')[:7]} -> {str(res.get('new') or '')[:7]}, self-tests passed: restarting{pk}"
        return ("done" if st in ("up_to_date",) else "refused" if st in ("skipped", "off") else "failed"), \
            f"update {st}: {res.get('reason')}"

    def _real_update(self, now, force: bool = False):
        from . import autoupdate as au
        state = au.load_state()
        sh = au.Shell(log=au.file_log)
        au.file_log("remote update (owner, " + ("Telegram, force" if force else "phone") + ")")
        # the owner asked for it: the opt-in toggle is not needed, every other rule stays (LE_AUTOUPDATE=0 still blocks it)
        res = au.run_update(sh, "manual", now, None, state={**state, "enabled": True}, park=True,   # a blocking hand edit is parked
                            park_force=force)
        au.record(res)
        return res

    def _one(self, c: dict, now: float, quiet_old: bool = False, reply=None, tg: dict | None = None):
        """Screen + run ONE command (the control branch, an inbox file, or Telegram). Returns (id, cmd, status, msg) or None
        (silent). A restart/update that restarts exits the process here (hooks["exit"] in tests: row status "restarting")."""
        d = load_done(self.done_path)
        done = {**(d.get("done") or {}), **self._ran}
        why = screen(c, now, done)
        cid, cmd = c.get("id"), str(c.get("cmd") or "").strip().lower()
        if why in ("blank", "duplicate"):
            return None
        ts = parse_ts(c.get("ts"))
        if quiet_old and why and (ts is None or now - ts > INBOX_QUIET_S):
            return None                               # an old one-tap file left on the branch: silent
        if why:
            if isinstance(cid, str) and ID_RE.match(cid):
                self._finish(d, cid, cmd or "?", "ignored", why, now, title=f"Remote {cmd or 'command'} ignored", reply=reply, tg=tg)
            return (cid, cmd, "ignored", why)
        # marked BEFORE it runs: a crash or the restart itself never runs it twice
        d.setdefault("done", {})[cid] = {"cmd": cmd, "t": int(now), "status": "running", "msg": ""}
        self._ran[cid] = d["done"][cid]
        if not self._save(d) and cmd not in SAFE_CMDS:       # an id that is not on disk would run again after a restart
            self._finish(d, cid, cmd, "failed", "not run: the PC cannot save data/remote_done.json (disk full or locked)", now,
                         reply=reply, tg=tg)
            return (cid, cmd, "failed", "not run: remote_done.json cannot be saved")
        self._via_tg = reply is not None
        try:
            status, msg = self.run_cmd(c, d, now)
        except Exception as e:  # noqa: BLE001           a command that broke is told, never left "running" without a word
            status, msg = "failed", f"{cmd} NOT done ({e.__class__.__name__}: {str(e)[:120]}): send it again or do it at the PC"
        finally:
            self._via_tg = False
        if status == "restart":
            self._finish(d, cid, cmd, "done", msg, now, reply=reply, tg=tg)
            try:
                self.bot._save_state()
            except Exception:
                pass
            if cmd == "restart":         # the owner's own restart is not a crash: engine/autoupdate.crash_check skips it
                try:
                    from .autoupdate import mark_deliberate_restart
                    (self.hooks.get("deliberate") or mark_deliberate_restart)("the phone's restart")
                except Exception:  # noqa: BLE001
                    pass
            self._hook("beat")
            time.sleep(0 if self.hooks.get("exit") else 2)
            fn = self.hooks.get("exit") or (lambda code: os._exit(code))
            from .autoupdate import RESTART_CODE
            fn(RESTART_CODE)
            return (cid, cmd, "restarting", msg)
        self._finish(d, cid, cmd, status, msg, now, reply=reply, tg=tg)
        return (cid, cmd, status, msg)

    def run_external(self, cmds, now=None, reply=None, tg: dict | None = None) -> list:
        """Commands from Telegram (engine/tg_cmd.py): the SAME screen / gates / done ids as the control branch; the receipt goes
        to reply(text) instead of the phone notice. Returns [(id, cmd, status, msg)]; [] while the control pass runs."""
        now = self.clock() if now is None else now
        out = []
        t0 = time.monotonic()
        while self.busy and time.monotonic() - t0 < TG_WAIT_S:       # Telegram's offset is already saved: a command dropped here
            time.sleep(0.05)                                         # would never be read again
        if self.busy:
            if cmds and reply is not None:
                try:
                    reply("Not run: the PC is busy with another command. Send it again in a minute.")
                except Exception:  # noqa: BLE001
                    pass
            return out
        self.busy = True
        try:
            for c in cmds or []:
                row = self._one(c, now, quiet_old=True, reply=reply, tg=tg)
                if row is None:
                    continue
                out.append((row[0], row[1], "done" if row[2] == "restarting" else row[2], row[3]))
                if row[2] == "restarting":
                    return out
            if out:
                self._hook("beat")
            return out
        finally:
            self.busy = False

    # ---- one pass
    def _cut_off(self, now):
        """Once per process: a command the last server was still running when it died is never run again (it may have half worked),
        and nobody was told (q-engine 12-26): told now, "failed"."""
        if self._cut_checked:
            return
        self._cut_checked = True
        for cid, rec in list((load_done(self.done_path).get("done") or {}).items()):
            if isinstance(rec, dict) and rec.get("status") == "running" and cid not in self._ran \
                    and 0 <= float(now) - float(rec.get("t") or 0) <= PENDING_MAX_S:
                cmd = str(rec.get("cmd") or "?")
                self._finish(load_done(self.done_path), cid, cmd, "failed", f"{cmd} was cut off: the PC program went down while doing it. "
                             "It does not run again by itself: check NinjaTrader, then send it again if you still want it", now)

    def pending_tick(self, now=None):
        """A 'stop after flat' waits here: stop as soon as the bot is flat (or already stopped)."""
        now = self.clock() if now is None else now
        d = load_done(self.done_path)
        p = d.get("pending_stop")
        if not p:
            return None
        try:
            age = float(now) - float(p.get("t") or 0)
        except (TypeError, ValueError):
            age = PENDING_MAX_S + 1
        if age > PENDING_MAX_S:
            # redteam 2026-11-20: remote control was OFF on the GitHub-free PC since 2026-11-08 and comes back ON with the
            # backup repo (control_source): a 'stop once flat' left in data/remote_done.json from then must never stop
            # today's bot at its first flat moment. One session (02:00-15:55) fits in PENDING_MAX_S; anything older is dropped.
            d.pop("pending_stop", None)
            cid = str(p.get("id") or "stop")
            self._finish(d, cid, "stop", "ignored", f"expired: a stop-once-flat from {int(age // 3600)} h ago was dropped, the bot "
                                                    "keeps running (send a new stop if you still want it)", now)
            return None
        if getattr(self.bot, "running", False) and self._flat():
            return None
        d.pop("pending_stop", None)
        r = self._hook("stop")
        cid = str(p.get("id") or "stop")
        self._finish(d, cid, "stop", "done" if r.get("ok") else "failed",
                     "bot stopped (now flat)" if r.get("ok") else f"stop failed: {r.get('error')}", now)
        return r

    def tick(self, now=None) -> list:
        """Fetch, then run each new command once. Returns [(id, cmd, status, msg)]."""
        now = self.clock() if now is None else now
        out = []
        if self.busy:
            return out
        self.busy = True
        try:
            for fn in (self._cut_off, self.pending_tick):
                try:
                    fn(now)
                except Exception as e:  # noqa: BLE001    an old 'stop once flat' that breaks never keeps a new KILL from being read
                    self.log(f"[remote] {fn.__name__} failed: {e.__class__.__name__}: {e}")
            src = control_source(self.cwd, self._env(), self.remote)     # the backup repo when update_source.json names it
            f = fetch(self.cwd, src["remote"], self.branch, url=src["url"])
            d = load_done(self.done_path)
            if not f["ok"]:
                if (d.get("fetch") or {}).get("error") != f["error"]:
                    d["fetch"] = {"error": f["error"], "t": int(now)}
                    self._save(d)
                if time.time() - self._err_at > 3600:
                    self._err_at = time.time()
                    self.log(f"[remote] {f['error']}")
                return out
            seen = {"commit": str(f.get("commit") or "")[:10], "t": int(now)}
            if d.get("fetch") or (d.get("seen") or {}).get("commit") != seen["commit"]:
                d.pop("fetch", None)
                d["seen"] = seen                      # written only when the control commit changes (not every minute)
                self._save(d)
            inbox = [(c, True) for t in f.get("inbox") or [] for c in parse(t)[:1]]     # one command per inbox file
            for c, from_inbox in [(c, False) for c in parse(f["text"])] + inbox:
                row = self._one(c, now, quiet_old=from_inbox)
                if row is None:
                    continue
                out.append((row[0], row[1], "done" if row[2] == "restarting" else row[2], row[3]))
                if row[2] == "restarting":
                    return out
            if any(isinstance(o[0], str) and ID_RE.match(o[0]) for o in out):       # a bad id is met every minute: no push for it
                self._hook("beat")                   # a fresh heartbeat now: its "remote" line shows the result
            return out
        finally:
            self.busy = False

    # ---- thread
    def _run(self):
        while not self._stop.is_set():
            try:
                self.tick()
            except Exception as e:
                try:                                 # a failing log (closed console) must not end the remote thread
                    self.log(f"[remote] error: {e.__class__.__name__}: {e}")
                except Exception:
                    pass
            self._stop.wait(self.every_s)

    def _run_tg(self):
        from . import tg_cmd
        poller = tg_cmd.TgCommands(self, env=self.env, clock=self.clock)
        self.tg = poller
        while not self._stop.is_set():
            try:
                poller.tick()
            except Exception as e:  # noqa: BLE001
                try:
                    self.log(f"[telegram] error: {e.__class__.__name__}: {e}")
                except Exception:
                    pass
            self._stop.wait(tg_cmd.POLL_S)

    def start_tg(self) -> bool:
        """Telegram commands (engine/tg_cmd.py): on the supervised PC server (LE_REMOTE=1, run_bot.ps1) unless LE_TG_CMD=0. It
        does not need GitHub, so it runs even when the control branch is off."""
        from . import tg_cmd
        env = self._env()
        if env.get("LE_REMOTE", "0") != "1" or not tg_cmd.enabled(env):
            return False
        if self._tg_thread is None or not self._tg_thread.is_alive():
            self._tg_thread = threading.Thread(target=self._run_tg, name="remote-telegram", daemon=True)
            self._tg_thread.start()
            self.log("[telegram] on: replies /status /update /restart /pause /resume from the owner's chat (every ~15 s)")
        return True

    def start(self) -> bool:
        try:
            self.start_tg()
        except Exception as e:  # noqa: BLE001
            self.log(f"[telegram] off: {e.__class__.__name__}: {e}")
        if not enabled(self._env(), self.cwd):
            self.log("[remote] off (scripts/run_bot.ps1 sets LE_REMOTE=1)")
            return False
        self.log(f"[remote] on: reads control/command.json from {control_source(self.cwd, self._env(), self.remote)['label']} "
                 f"every ~{int(self.every_s)} s")
        if self._thread is None or not self._thread.is_alive():
            self._thread = threading.Thread(target=self._run, name="remote", daemon=True)
            self._thread.start()
        return True

    def stop(self):
        self._stop.set()

    def status(self) -> dict:
        out = {**hb_field(self.done_path, self._env(), self.clock()), "thread_alive": bool(self._thread and self._thread.is_alive())}
        if self.tg is not None:
            out["telegram"] = {**self.tg.status(), "alive": bool(self._tg_thread and self._tg_thread.is_alive())}
        return out


# red team 2026-11-25 (day-handsfree): '/update force' may park the strategy / account / rule files; the receipt must SAY so, or a
# parked live_model*.json would change what the bot trades without a word (the repo's version runs from the restart on)
_RULE_FILES = ("live_model", "second_model", "mffu_rules", "firm_rules", "combo_50k", "notify_settings", "update_source")


def parked_line(parked) -> str:
    """'' or '. Parked (git stash): ... ; STRATEGY / RULE FILES now run the repo's version: ...'. Never raises."""
    try:
        ps = [str(p) for p in (parked or []) if p]
        if not ps:
            return ""
        rules = [p for p in ps if any(k in p for k in _RULE_FILES)]
        line = f". Parked your local edit (git stash, 'git stash pop' brings it back): {', '.join(ps[:4])}" + \
               (f" +{len(ps) - 4}" if len(ps) > 4 else "")
        if rules:
            line += f". STRATEGY / RULE FILES now run the repo's approved version: {', '.join(rules[:4])}"
        return line
    except Exception:  # noqa: BLE001
        return ""
