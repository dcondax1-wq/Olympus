"""One harmless look each at the things that need no reading in: is it there, does it answer. check(conn) only."""
import json, os, pathlib, shutil, subprocess, sys, time
from .. import store, tools
from . import Refused, http

ROOT = pathlib.Path(__file__).resolve().parents[2]


def _run(*cmd, **env): return subprocess.run(cmd, capture_output=True, text=True, timeout=25, stdin=subprocess.DEVNULL, env={**os.environ, **env})


def weather(conn):
    http("https://api.open-meteo.com/v1/forecast?latitude=0&longitude=0&current=temperature_2m"); return {"account": "No account needed", "missing": ""}


def kalshi(conn):
    d = http("https://api.elections.kalshi.com/trade-api/v2/exchange/status")
    return {"account": "Public market data", "missing": "Your own balance and orders are not read here." + ("" if d.get("trading_active") else " The exchange is closed right now.")}


def github(conn):
    if not shutil.which("git"): raise Refused("Git is not installed on this computer.", "not_ready")
    r = _run("git", "-C", str(ROOT), "ls-remote", "--heads", "origin", "pc", GIT_TERMINAL_PROMPT="0")
    if r.returncode or not r.stdout.strip(): raise Refused("The project's home on GitHub did not answer.")
    return {"account": "The Olympus project", "missing": ""}


def page(path):
    from ..tools_org import site
    d = site(path)
    if d is None: raise Refused("The Olympus pages did not answer.")
    return d


def trading_pc(conn):
    """the PC's own status post; the topic is the one the public status page already uses"""
    f = page("status_feed.json"); import urllib.request
    try:
        with urllib.request.urlopen(f"{f['ntfy'].rstrip('/')}/{f['topic']}/json?poll=1&since=12h", timeout=20) as r: at = [json.loads(x).get("time", 0) for x in r.read(3_000_000).splitlines() if b'"message"' in x]
    except (OSError, ValueError): raise Refused("The PC's status feed did not answer.") from None
    if not at: raise Refused("The trading PC has not reported in 12 hours. Check that it is on.")
    old = (time.time() - max(at)) / 60
    return {"account": "Trading PC", "missing": "" if old < 30 else f"The newest report is {old:.0f} minutes old."}


def props(conn):
    d = page("board/board.json"); old = (time.time() - d["t"]) / 3600
    return {"account": f"{len(d['accounts'])} accounts on the board", "missing": f"Read from the board, {old:.0f} hours old. The firm has no sign-in for other apps."}


def claude_code(conn):
    exe = shutil.which("claude")
    if not exe: raise Refused("Claude Code is not installed on this computer.", "not_ready")
    r = _run(exe, "--version")
    if r.returncode: raise Refused("Claude Code is installed but does not start.")
    return {"account": r.stdout.strip()[:60], "missing": "Installed. Whether it is signed in shows with the first question."}


def gpt(conn):
    if "connector_status" not in tools.TOOLS: raise Refused("The GPT link is not part of this build yet.", "not_ready")
    r = tools.call("connector_status", {})
    if not r["ok"]: raise Refused(r["say"], r["kind"])
    if not (r.get("installed") and r.get("configured")): raise Refused(r["say"], "not_ready")
    return {"account": "GPT link", "missing": "" if r.get("end_to_end_verified") else "Set up, but no question has been answered yet."}


def obsidian(conn):
    base = pathlib.Path.home(); f = next((p for p in (base / "Library/Application Support/obsidian/obsidian.json", base / "AppData/Roaming/obsidian/obsidian.json") if p.exists()), None)
    dirs = [v["path"] for v in json.loads(f.read_text()).get("vaults", {}).values() if os.path.isdir(v.get("path", ""))] if f else []
    if not dirs: raise Refused("I found no Obsidian vault on this computer. Open Obsidian here once.", "not_ready")
    return {"account": f"{len(dirs)} vault" + "s" * (len(dirs) > 1), "missing": ""}


def spotify(conn):
    if not any(os.path.isdir(p) for p in ("/Applications/Spotify.app", os.path.expanduser("~/Applications/Spotify.app"))): raise Refused("The Spotify app is not on this computer.", "not_ready")
    return {"account": "The app on this computer", "missing": "Play controls only. Playlists and listening history are not read."}


def folders(conn):
    ok, no = [], []; icloud = pathlib.Path.home() / "Library/Mobile Documents/com~apple~CloudDocs"
    for n, p in [(n, pathlib.Path.home() / n) for n in ("Desktop", "Documents", "Downloads")] + [("iCloud Drive", icloud)] * (sys.platform == "darwin"):
        try: next(os.scandir(p), None); ok.append(n)
        except FileNotFoundError: pass
        except PermissionError: no.append(n)
    if not ok: raise Refused("I may not look into your folders. System Settings, Privacy & Security, Files and Folders, switch them on for Terminal.", "not_ready")
    return {"account": ", ".join(ok), "missing": f"No permission for {', '.join(no)}." if no else ""}


def leads(conn):
    n = len(store.find("lead", scope="real", limit=100000)); return {"account": f"{n} leads in Olympus", "missing": "No outside CRM is connected; Olympus keeps the list itself."}


def calls(conn):
    n = len(store.find("call", scope="real", limit=100000)); return {"account": f"{n} calls written down", "missing": "Calls are written down by hand; no phone service is connected."}
