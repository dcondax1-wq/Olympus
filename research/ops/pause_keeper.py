"""Owner 12-22 ~21:20 ET (pause commands by Claude, after hours + flat) + 12-27 ~22:00 ET (nothing but the keep-alives). Waits for the PC's
post, then renews ITS OWN pause (keepalive true) and exits when the PC's post shows it. Sends nothing while the PC is silent, in market
hours (01:45-16:05 ET weekdays) or with a position open. It can only block entries. Usage: pause_keeper3.py YYYY-MM-DD [--once]"""
import datetime as dt, json, os, subprocess, sys, tempfile, time
from zoneinfo import ZoneInfo
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, R + "/tools"); sys.path.insert(0, R)
import board
ET, UNTIL, D = ZoneInfo("America/New_York"), sys.argv[1], os.path.join(tempfile.gettempdir(), "oly_control")
ID = f"pause-ka-{UNTIL.replace('-', '')}-claude"
def sh(*a, cwd=D): return subprocess.run(a, cwd=cwd, capture_output=True, text=True, timeout=120)
def say(*a): print(dt.datetime.now(ET).strftime("%H:%M"), *a, flush=True)
def quiet(now):
    e = dt.datetime.fromtimestamp(now, ET); m = e.hour * 60 + e.minute
    return e.weekday() >= 5 or not 105 <= m < 965
def is_open(p):
    if p.get("pos"): return True
    return any(isinstance(b, dict) and b.get("pos") for k in ("accounts", "bots") for b in (p.get(k) or []) if isinstance(p.get(k), list))
def push(now):
    if not os.path.isdir(D):
        r = sh("git", "clone", "-q", "--depth", "1", "--branch", "control", "https://github.com/dcondax1-wq/Olympus", D, cwd="/tmp")
        if r.returncode: say("clone failed", r.stderr[:200]); return
    sh("git", "fetch", "-q", "origin", "control"); sh("git", "reset", "-q", "--hard", "FETCH_HEAD")
    doc = {"commands": [{"id": ID, "ts": int(now), "cmd": "pause", "until": UNTIL, "keepalive": True}]}
    with open(D + "/control/command.json", "w") as f: f.write(json.dumps(doc) + "\n")
    sh("git", "add", "control/command.json")
    sh("git", "-c", "user.name=Claude", "-c", "user.email=noreply@anthropic.com", "commit", "-q", "-m",
       f"control: pause to {UNTIL} with keepalive true (owner 12-27 22:00 ET: only the keep-alives)\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\n"
       "Claude-Session: https://claude.ai/code/session_0157vZy9yroQd2RyVxNCbDwo")
    say("pushed", ID, "rc", sh("git", "push", "-q", "origin", "HEAD:control").returncode)
end, sent = time.time() + (0 if "--once" in sys.argv else 115 * 60), 0
while True:
    now = time.time(); p = board.fetch_lite() or {}; age = now - (p.get("t") or 0); ep = p.get("ep") or {}
    if age < 25 * 60 and ep.get("until") == UNTIL: say("PC CONFIRMED: paused until", UNTIL, "keep-alive", ep.get("ka")); break
    if age < 25 * 60 and quiet(now) and not is_open(p) and now - sent > 12 * 60: push(now); sent = now
    else: say("waiting:", "PC silent" if age >= 25 * 60 else "market hours" if not quiet(now) else "position open" if is_open(p) else "sent, no word yet")
    if now >= end: say("not renewed yet: run me again"); break
    time.sleep(300)
