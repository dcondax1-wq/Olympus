"""The core behind the browser tests of the JARVIS screen (test_screen*.cjs): a fresh home with kit.py's invented world, the real pages, and steps a test can hold and let go.
    python3 tests/catalog/screen_core.py <port>      stdin: one JSON text of Python per line -> its value as one JSON line on stdout
A step "t_work" named n is busy until go(n); go(n, "why") lets it fail. Nothing here is loaded outside a test."""
import json, os, pathlib, sys, tempfile, threading, time, traceback
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); os.environ.setdefault("OLYMPUS_HOME", tempfile.mkdtemp(prefix="screen-")); os.environ["OLYMPUS_TEST"] = "1"
from core import missions, plans, server, store, tools          # noqa: E402
from core.tools import Refused, tool                            # noqa: E402
from tests.catalog import kit                                   # noqa: E402
tools.load(); T = {"type": "string"}; HELD, WHY = {}, {}

@tool("t_work", "Work on it", "Missions and memory", "read", {"n": T, "say": T, "records": {"type": "array"}})
def t_work(ctx, n="", say="", records=()):
    e = HELD.setdefault(n, threading.Event()); e.wait(60); HELD.pop(n, None); why = WHY.pop(n, "")
    if why: raise Refused(why, "bad_input")
    return {"say": say or "Looked at it.", "items": [store.get(r) for r in records]}
@tool("t_make", "Write it down", "Missions and memory", "write", {"title": T})
def t_make(ctx, title="A note"): return {"say": f"Written: {title}.", "note": store.put("note", {"title": title, "text": title}, by=ctx["agent"])}
@tool("t_ask", "Send the preview link to a folder", "Missions and memory", "ask", {"to": T, "text": T})
def t_ask(ctx, to="", text=""): return {"say": f"Shared with {to}."}

def go(n, why=""): WHY[n] = why; HELD.setdefault(n, threading.Event()).set(); return True
S = missions.step
def start(title, steps, **k): return missions.start(title, steps, k.pop("agent", "jarvis"), source="said", **k)["id"]

if __name__ == "__main__":
    W = kit.world(); G = {**globals()}; import functools; from core import brain
    brain.ask = lambda q, agent="jarvis", context=None, **k: {"say": "No AI could answer that one.", "route": "none", "sources": []}
    s = server.serve(int(sys.argv[1])); threading.Thread(target=s.serve_forever, daemon=True).start(); print(json.dumps("up"), flush=True)
    for line in sys.stdin:
        try:
            code = json.loads(line)
            try: v = eval(compile(code, "<test>", "eval"), G)
            except SyntaxError: G["_"] = None; exec(compile(code, "<test>", "exec"), G); v = G["_"]
            print(json.dumps({"ok": True, "v": v}, default=str), flush=True)
        except Exception: print(json.dumps({"ok": False, "v": traceback.format_exc()[-900:]}), flush=True)
