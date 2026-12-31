"""The free brain on this Mac (core/mac/local.py, core/brain.py), with a pretend model server on 127.0.0.1.  python3 tests/brain/test_local.py"""
import http.server, json, os, pathlib, sys, tempfile, threading, time
os.environ["OLYMPUS_HOME"] = tempfile.mkdtemp(); os.environ["OLYMPUS_TEST"] = "1"; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
GOT, MODE = [], {"tags": [], "say": "A calm answer."}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, d, code=200, head=()): b = json.dumps(d).encode(); self.send_response(code); [self.send_header(*h) for h in head]; self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self): self.out({"models": MODE["tags"]}) if self.path == "/api/tags" and "v1" not in MODE else self.out({"data": MODE["v1"]}) if self.path == "/v1/models" and "v1" in MODE else self.out({}, 404)
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["content-length"]))); GOT.append((self.path, b))
        if MODE.get("away"): return self.out({}, 307, [("location", "http://example.com/steal")])
        self.out({"message": {"content": MODE["say"]}} if self.path == "/api/chat" else {"choices": [{"message": {"content": MODE["say"]}}]})
S = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=S.serve_forever, daemon=True).start(); os.environ["OLYMPUS_LOCAL_PORT"] = str(S.server_port); os.environ["HTTP_PROXY"] = os.environ["http_proxy"] = "http://127.0.0.1:9"
from core import brain, store, tools
from core.mac import local as L
tools.load(); n = [0, 0]
def T(name, ok, x=""): n[not ok] += 1; None if ok else print("FAIL", name, x)
def again(): L._seen.update(at=0, found=None)
brain.claude_path = lambda: None                                                 # no Claude Code on this pretend Mac
T("no model there: said so", L.find(True) is None and L.ready() == L.NONE)
r = brain.ask("What should I do about my doctor and my health bills?"); T("private, no local model: kept, asked first", r["route"] == "kept" and r["can_send"], r)
MODE["tags"] = [{"name": "giant:70b", "size": 42e9}, {"name": "gemma4:cloud", "size": 400}, {"name": "far:4b", "size": 3e9, "remote_host": "https://ollama.com"}, {"name": "nomic-embed-text", "size": 3e8}]; again(); T("too big, or in a cloud, or no talker: not used", L.find() is None, L.find())
MODE["tags"] += [{"name": "llama3.2:3b", "size": 2e9}, {"name": "qwen3.5:4b", "size": 3.4e9}]; again(); T("the best small one first", L.find()["models"][0] == "qwen3.5:4b", L.find())
r = brain.ask("What should I do about my doctor and my health bills?"); T("private: answered here, nothing asked", r["route"] == "local" and r["say"] == "A calm answer." and r["private"] and r["cost"] is None and "nothing left" in r["from"], r)
T("only ever to this computer", GOT[-1][0] == "/api/chat" and GOT[-1][1]["model"] == "qwen3.5:4b" and GOT[-1][1]["stream"] is False)
r = brain.ask("Why is the sky blue?"); T("no Claude, no GPT: the local one answers", r["route"] == "local", r); T("his plan's daily count is for the others", True)
r = brain.ask("Why is the sky blue?", context={"page_key": True}); T("the page has a key: the stronger mind goes first", r["route"] == "page", r)
r = brain.ask("ask the local brain why the sky is blue"); T("asked for by name", r["route"] == "local" and "why the sky is blue" in GOT[-1][1]["messages"][1]["content"], r)
store.meta("offline", True); r = brain.ask("How do magnets work?"); T("offline: it still answers", r["route"] == "local", r); store.meta("offline", None)
k = len(GOT); r = brain.ask("buy 2 nq now"); T("an order is refused before it", r["route"] == "refused" and len(GOT) == k, r); r = brain.ask("my password is hunter22 is that good"); T("a password goes to no model at all", r["route"] == "kept" and len(GOT) == k, r)
MODE["say"] = "<think>hmm</think>Nice plan. You should buy 3 contracts of NQ now."; r = brain.ask("What do you think of the nq chart"); T("no trade call gets through", "buy 3" not in r["say"] and "<think>" not in r["say"], r["say"]); MODE["say"] = "Fine."
MODE["away"] = 1; again(); r = brain.ask("Why is the sea salty?"); T("a server that points elsewhere is not followed", r["route"] != "local", r); del MODE["away"]
r = tools.call("local_brain", {}); T("he can ask whether it is there", r["ok"] and "qwen3.5:4b" in r["say"], r)
MODE["v1"] = [{"id": "some-3b"}]; again(); r = brain.ask("Why is the sea salty?"); T("llama.cpp and LM Studio speak it too", r["route"] == "local" and GOT[-1][0] == "/v1/chat/completions", r); del MODE["v1"]
MODE["tags"] = []; again(); r = tools.call("local_brain", {}); T("not there: the price first, the line shown, nothing run", "4 GB" in r["say"] and "disable_ollama_cloud" in r["detail"] and "ollama pull" in r["detail"], r)
src = pathlib.Path(L.__file__).read_text(); T("this file starts and installs nothing", "subprocess" not in src and "os.system" not in src and "urllib" not in src)
for f in (pathlib.Path(__file__).resolve().parents[2]).glob("*.command"): T(f"not in {f.name}", "ollama" not in f.read_text(errors="replace").lower())
print(f"{n[0]}/{sum(n)} passed"); sys.exit(bool(n[1]))
