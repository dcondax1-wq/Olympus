"""The Mac's side of tests/test_remote_page.cjs: a pretend GitHub and a real core with an invented home, on two free ports. It stops when its input closes."""
import http.server, json, os, sys, tempfile, threading
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.environ.update(OLYMPUS_HOME=tempfile.mkdtemp(), OLYMPUS_TEST="1", OLYMPUS_DEVICE="Mac")
from core import remote, server, store, tools
from tests.test_core_remote import Hub

h = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Hub); h.files, h.past, h.calls, h.branch, h.private, h.skew, h.lock, h.phone = {}, [], [], False, True, 0, threading.RLock(), tempfile.mkdtemp(); threading.Thread(target=h.serve_forever, daemon=True).start()
remote.API, remote.hub = f"http://127.0.0.1:{h.server_port}", lambda: ("me/notes", "key"); server.PORT = 0; s = server.serve(0); threading.Thread(target=s.serve_forever, daemon=True).start()
@tools.tool("t_big", "Tidy the garden folder", "Agency", "ask", {}, hear=[r"^tidy the garden folder$"])
def t_big(ctx): return {"say": "The garden folder is tidy."}
print(json.dumps({"hub": h.server_port, "core": s.server_address[1]}), flush=True); sys.stdin.read(); s.halt.set(); os._exit(0)
