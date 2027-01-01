"""CALLS on this computer: his own Discord app, one call, for the sentence he just said (the page: jarvis/calls/index.js; the steps and both scripts: jarvis/calls/steps.json; facts: docs/CALLS.md).

What comes in are values, each one checked here and again inside the script: the address of one chat, a Discord name, the names its title may show. Never a command, never words to type into a chat.
The tool waits for his yes like everything that reaches another person. The page gives that yes only for his own sentence; an agent or a model that asks for it is shown to him first."""
import json, os, pathlib, re, subprocess, threading
from . import tools_mac as M
from .tools import Refused, tool

STEPS = pathlib.Path(__file__).resolve().parent.parent / "tools/web_public/jarvis/calls/steps.json"; T, ONE = {"type": "string", "maxLength": 120}, threading.Lock()
JOBS = ["call", "video", "open", "hangup", "answer", "decline", "mute", "deafen"]; KEYS = ["ctrl+'", "cmd+'", "ctrl+["]          # the three keys Discord has been seen to use; no other key can be asked for
def steps():
    try: return json.loads(STEPS.read_text("utf-8"))
    except (OSError, ValueError): raise Refused("The Olympus on this computer came without the steps for Discord. Paste its one line there again.", "not_ready") from None
def here(): return True if M.MAC or M.WIN else "Discord is called from your Mac or your PC, not from this " + ("phone." if os.environ.get("OLYMPUS_PHONE") else "computer.")


def run(where, d, ask):
    """the fixed script with the values -> its one line of JSON"""
    env = {**os.environ, **{k: json.dumps(ask) for k in d.get("env") or {}}}; cmd = [json.dumps(ask) if x == "<ask as JSON>" else d["script"] if x == "<script>" else x for x in d["run"]]
    try: r = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", timeout=d["limit_ms"] / 1000, stdin=subprocess.DEVNULL, env=env, **({"creationflags": 0x08000000} if where == "win" else {}))
    except (OSError, subprocess.TimeoutExpired): return {"ok": False, "why": "unsure"}
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError): return {"ok": False, "why": "permission" if re.search(r"-1719|-25211|-1743|assistive|not authori[sz]ed|not allowed to send keystrokes", r.stderr or "", re.I) else "failed"}


@tool("discord_hands", "Call somebody in your own Discord app, or hang up", "Mac and Olympus", "ask", {"job": {"type": "string", "enum": JOBS}, "url": T, "find": T, "expect": {"type": "array", "items": T, "maxItems": 4}, "name": T, "anyway": {"type": "boolean"}, "key": {"type": "string", "enum": KEYS}}, ready=here, need=["job"])
def discord_hands(ctx, job, url="", find="", expect=None, name="", anyway=False, key=""):
    chat = job in ("call", "video", "open"); S = steps(); says = S["says"]
    if url and not re.fullmatch(r"discord://-/channels/@me/[0-9]{15,22}", url) or find and not re.fullmatch(r"[\w.# -]{2,40}", find, re.ASCII) or chat and not (url or find): raise Refused(says["address"], "bad_input")
    where = "mac" if M.MAC else "win"; d = S["discord"][where]; keys = {**d["keys"], **({"call": key} if key else {})}
    if not ONE.acquire(blocking=False): raise Refused("I am still on the last call.", "limit")
    try: r = run(where, d, {"job": job, "url": url, "find": find, "expect": [x for x in expect or [] if x][:4], "anyway": bool(anyway and url), "keys": keys, "buttons": d["buttons"], "wait": d["wait"]})
    finally: ONE.release()
    title = re.sub(r"[\x00-\x1f<>]", "", str(r.get("title") or ""))[:80]; k = r.get("state") if r.get("ok") else r.get("why") or "failed"
    line = {"unsure": "Discord did not answer in time, so I cannot tell whether it rang. Look there before you say it again."}.get(k) or says.get("who_blank" if k == "who" and not title else k) or says["failed"]
    if r.get("ok") and not chat and job != "hangup": line = {"answer": "I pressed answer. Look at Discord.", "decline": "I pressed decline. Look at Discord.", "mute": "Done. Discord shows whether your mic is on.", "deafen": "Done. Discord shows whether you hear them."}[job]
    return {"ok": bool(r.get("ok")), "say": line.replace("{name}", name or title or "them").replace("{title}", title), "kind": "done" if r.get("ok") else "failed", "state": k if r.get("ok") else "", "why": "" if r.get("ok") else k, "title": title, "private": True}
