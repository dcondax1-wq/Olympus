"""python -m core                      start (open http://127.0.0.1:4870)
python -m core say "find paid work"   talk to JARVIS from a terminal      status | stop | go | export FILE"""
import json, sys, urllib.error, urllib.request
from . import server, store


def ask(path, body=None):
    r = urllib.request.Request(f"http://127.0.0.1:{server.PORT}/api/{path}", json.dumps(body).encode() if body is not None else None, {"X-Olympus": (store.home() / "token").read_text() if body is not None else ""})
    try: return json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=300))
    except urllib.error.HTTPError as e: return json.load(e)
    except (urllib.error.URLError, FileNotFoundError): sys.exit("Olympus is not running. Start it with: python -m core")


def main(a):
    if not a:
        try: s = server.serve()
        except OSError: sys.exit(f"Olympus is already running at http://127.0.0.1:{server.PORT}")
        print(f"Olympus is on: http://127.0.0.1:{server.PORT}   (Ctrl+C stops it)", flush=True)
        try: s.serve_forever()
        except KeyboardInterrupt: s.halt.set()
    elif a[0] == "say": print(ask("say", {"text": " ".join(a[1:])})["say"])
    elif a[0] in ("stop", "go"): print("Everything is stopped." if ask("stop", {"on": a[0] == "stop"})["stopped"] else "Going again.")
    elif a[0] == "status": s = ask("status"); print(f"{'STOPPED. ' if s['stopped'] else ''}Missions: {s['missions']}. Waiting for you: {len(s['waiting'])}. Tools ready: {s['tools']['ready']}.")
    elif a[0] == "export" and len(a) == 2:
        with store.db() as c: d = {t: [dict(r) for r in c.execute(f"SELECT * FROM {t}")] for t in ("records", "revisions", "links", "log", "meta")}
        open(a[1], "x").write(json.dumps(d)); print(f"Everything is saved in {a[1]}. It is private: keep it on this computer.")
    else: sys.exit(__doc__)


main(sys.argv[1:])
