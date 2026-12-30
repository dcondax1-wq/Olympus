"""For tests/test_core_video_screen.cjs: the real core with a stand-in for Google, YouTube and the computer's safe place. Nothing leaves this machine."""
import http.server, os, pathlib, tempfile, threading, time
from tests import test_core_video as T
from core import server, tools_library as TL, tools_video as V, video_library as L
from tests import test_core_library as B
from core.adapters import vault
T.G.update(posts=[], gets=[], jobs={}, post={}, fail={T.vid(9): "private"}, say={}, gone=set(), closed=set(), running=False); safe = {}; vault.usable = lambda: True; vault.get = safe.get; vault.put = safe.__setitem__; vault.drop = lambda n: safe.pop(n, None)
os.environ["OLYMPUS_HOME"], os.environ["OLY_VAULT"] = tempfile.mkdtemp(), tempfile.mkdtemp(); os.environ["no_proxy"] = "127.0.0.1"
s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), T.H); threading.Thread(target=s.serve_forever, daemon=True).start(); V.GOOGLE = V.YT = f"http://127.0.0.1:{s.server_port}"; V.DATA = V.GOOGLE + "/data"
real = V.turn; V.turn = lambda now=None: (real(time.time()), [V.put(v, next=0) for v in V.rows("watching") + V.rows("waiting")], .2)[2]          # Google's stand-in is quick: ask at once
B.S.update(hits=[], bytes=0); b = http.server.ThreadingHTTPServer(("127.0.0.1", 0), B.H); threading.Thread(target=b.serve_forever, daemon=True).start(); L.URL, L.FILES = f"http://127.0.0.1:{b.server_port}/f_%d", 1; L.grow = lambda: L.ready()[0] < 1 and (L.read_file(0), False)[1]          # the library: one small made-up file
slow = TL.turn; TL.turn = lambda now=None: min(slow(now), 1)
c = server.serve(int(os.environ["OLYMPUS_PORT"])); print("up", os.environ["OLY_VAULT"], flush=True); c.serve_forever()
