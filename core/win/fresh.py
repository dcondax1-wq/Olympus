"""JARVIS on the PC brings itself up to date: the same one line he pasted to put it there (scripts/desk/core.ps1), started by his word. Fixed address, no input. It stops and starts only its own
Python; his records, the bot and NinjaTrader are not touched, and when the new version does not start the one he has goes on."""
import json, os, pathlib, re, subprocess, time, urllib.request
from .. import store, tools_mac as M
from ..tools import Refused, tool

REPO = "dcondax1-wq/Olympus"; RAW, API = f"https://raw.githubusercontent.com/{REPO}", f"https://api.github.com/repos/{REPO}"; LINE = f"irm {RAW}/pc/scripts/desk/core.ps1 | iex"
APP = pathlib.Path(__file__).resolve().parents[2]
def here(): from ..tools_win import here as h; return h()
def version():
    """(branch, commit) of this copy, or None when it runs out of the repo itself"""
    try: a = (APP / "VERSION").read_text().split(); return (a[0], a[1]) if len(a) == 2 and re.fullmatch(r"[0-9a-f]{40}", a[1]) and re.fullmatch(r"[\w./-]+", a[0]) else None
    except OSError: return None
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "olympus-core"}), timeout=20) as r: return r.read(2_000_000)
def newer(v):
    """has the engine changed since this copy was made? (the site changes all day, that does not count)"""
    L = json.loads(get(f"{API}/commits?path=core&sha={v[0]}&per_page=1")); c = L[0]["sha"] if L else v[1]
    return c != v[1] and json.loads(get(f"{API}/compare/{v[1]}...{c}")).get("ahead_by", 0) > 0
def go(v):
    b = get(f"{RAW}/{v[0]}/scripts/desk/core.ps1")
    if b"OLYMPUS ON THIS PC" not in b[:400]: raise Refused("What came back was not Olympus, so I changed nothing.", "failed")
    f, log = store.home() / "update.ps1", store.home() / "update.log"; f.write_bytes(b); store.meta("pc_update", {"at": time.time(), "was": v[1]})
    with open(log, "wb") as o: subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(f), "-NoBrowser"], stdin=subprocess.DEVNULL, stdout=o, stderr=o, cwd=str(store.home()), env={**os.environ, "OLY_REF": v[0]}, creationflags=0x08000200 if M.WIN else 0)          # no window, a group of its own: it lives on while I stop


@tool("pc_update", "Bring JARVIS on the Windows PC up to date, say whether it is, or let it do that by itself at night", "Mac and Olympus", "write", {"do": {"type": "string", "enum": ["now", "look", "nights", "never"]}}, ready=here, need=["do"])
def pc_update(ctx, do):
    if ctx["mission"]: raise Refused("That one only when you ask me yourself.", "denied")
    if do in ("nights", "never"): store.meta("pc_nights", True if do == "nights" else None); return {"say": "From now on I update myself here at night, between 3 and 5." if do == "nights" else "I update myself only when you say so."}
    v = version()
    if not v: raise Refused("This copy runs straight from the code, there is nothing to load.", "not_ready")
    try: new = newer(v)
    except (OSError, ValueError, KeyError): raise Refused("GitHub did not answer, so I cannot tell. Try again in a minute.", "no_connection")
    if not new: return {"say": "JARVIS on the PC is up to date.", "version": v[1][:8]}
    if do == "look": return {"say": "There is a newer JARVIS for the PC. Say: update yourself on my PC.", "version": v[1][:8]}
    go(v); return {"say": "I am updating myself on the PC. Back in about two minutes. The bot is not touched.", "version": v[1][:8]}


def start(stop):
    """once, when the engine starts on the PC: say that an update went well, or did not; and the nights, if he wants them"""
    import threading
    def run():
        if (u := store.meta("pc_update")) and (v := version()) and time.time() - u["at"] < 86400:
            store.meta("pc_update", None); store.log("jarvis", "JARVIS on the PC is up to date again." if v[1] != u["was"] else "The update on the PC did not go through. The version before it goes on.", level="tell")
        while not stop.wait(1500):
            try:
                if store.meta("pc_nights") and time.localtime().tm_hour in (3, 4) and not store.meta("stop") and (v := version()) and time.time() - (store.meta("pc_night_at") or 0) > 72000 and newer(v): store.meta("pc_night_at", time.time()); go(v)
            except Exception as e: store.log("jarvis", f"The PC's own update could not look: {type(e).__name__}", level="warn")
    t = threading.Thread(target=run, daemon=True, name="pc-fresh"); t.start(); return t
