"""python -m core                      start (open http://127.0.0.1:4870)
python -m core say "find paid work"   talk to JARVIS from a terminal      status | stop | go | export FILE | back"""
import json, sys, urllib.error, urllib.request
from . import server, store, tools_copies as copies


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
        copies.save(a[1])
        print(f"Everything is saved in {a[1]}. It is private: keep it on this computer.")
    elif a[0] == "back":                                  # the version before this one, when a new one misbehaves; his records stay as they are
        import os, subprocess; from .mac import fetch
        fetch.back(store.home())
        if sys.platform == "darwin": subprocess.run(["launchctl", "kickstart", "-k", f"gui/{os.getuid()}/io.github.dcondax1-wq.olympus"], capture_output=True); print("Olympus started again with it.")
        else: print("Sign out of this computer and in again, then Olympus runs with it.")
    else: sys.exit(__doc__)


main(sys.argv[1:])
