"""A free brain on this computer: a small model in a model server that runs here (Ollama, or anything that speaks the same /v1 words). Nothing is installed or started by this file; without a server it says so and he goes on as before.
ready() -> True | why not      ask(prompt, system) -> {say, route "local", model, cost None}      status() -> {on, model, models, line}
Kept strict: only 127.0.0.1, no proxy, no redirect, no model that lives in somebody's cloud, nothing larger than fits beside his other work. docs/os/brief/night-1231/brain.md has the line that would install it (his yes first)."""
import http.client, json, os, re, sys, time

PORTS = (11434, 8080, 1234)                                                       # Ollama, llama.cpp's llama-server, LM Studio
MOST = 6.5e9                                                                     # bytes on disk: a model larger than this does not fit beside the rest of an 8 to 16 GB MacBook
WAIT, KEEP, _seen = 90, "5m", {"at": 0, "found": None}
BEST = ("qwen3.5:4b", "gemma3:4b", "qwen3.5:2b", "ministral-3:3b", "llama3.2:3b", "qwen3:4b")
INSTALL = "mkdir -p ~/.ollama && { [ -f ~/.ollama/server.json ] || echo '{\"disable_ollama_cloud\": true}' > ~/.ollama/server.json; } && curl -fsSL https://ollama.com/install.sh | sh && sleep 8 && ollama pull qwen3.5:4b"      # shown, never run: his yes first
NONE = "There is no local model on this computer."


def _call(port, method, path, body=None, wait=2):
    """one request to this computer itself; an answer that points elsewhere is no answer"""
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=wait)               # http.client never reads HTTP_PROXY and never follows a redirect
    try:
        c.request(method, path, json.dumps(body) if body is not None else None, {"content-type": "application/json"}); r = c.getresponse(); b = r.read(4_000_000)
        return json.loads(b) if r.status == 200 else None
    except (OSError, ValueError, http.client.HTTPException): return None
    finally: c.close()


def far(m):
    """a model that is only a name here and answers from somebody's cloud"""
    return bool(m.get("remote_host") or m.get("remote_model") or re.search(r"[:\-]cloud\b", str(m.get("name") or m.get("id") or m.get("model") or ""), re.I))


def find(fresh=False):
    """{port, kind, models [names, best first]} | None; looked up at most once a minute"""
    if sys.platform == "emscripten" or os.environ.get("OLYMPUS_NO_LOCAL"): return None              # inside the phone there is no such server
    if not fresh and time.time() - _seen["at"] < 60: return _seen["found"]
    found, ports = None, [int(p) for p in os.environ.get("OLYMPUS_LOCAL_PORT", "").split(",") if p.isdigit()] or PORTS
    for p in ports:
        if (d := _call(p, "GET", "/api/tags")) and isinstance(d.get("models"), list):
            L = [m for m in d["models"] if isinstance(m, dict) and m.get("name") and not far(m) and 0 < (m.get("size") or 0) <= MOST and "embed" not in m["name"]]; kind = "ollama"; names = [m["name"] for m in sorted(L, key=lambda m: -m["size"])]
        elif (d := _call(p, "GET", "/v1/models")) and isinstance(d.get("data"), list): kind = "v1"; names = [m["id"] for m in d["data"] if isinstance(m, dict) and m.get("id") and not far(m) and "embed" not in m["id"]]
        else: continue
        if names: found = {"port": p, "kind": kind, "models": sorted(names, key=lambda n: BEST.index(n) if n in BEST else 99)}; break
    _seen.update(at=time.time(), found=found); return found


def ready(): return True if find() else NONE


def ask(prompt, system="", words=400):
    f = find()
    if not f: from ..tools import Refused; raise Refused(NONE, "not_ready")
    m, msgs = f["models"][0], [{"role": "system", "content": system}, {"role": "user", "content": prompt[:24000]}]
    if f["kind"] == "ollama": d = _call(f["port"], "POST", "/api/chat", {"model": m, "messages": msgs, "stream": False, "think": False, "keep_alive": KEEP, "options": {"num_predict": words * 2, "num_ctx": 8192, "temperature": .4}}, WAIT); say = ((d or {}).get("message") or {}).get("content")
    else: d = _call(f["port"], "POST", "/v1/chat/completions", {"model": m, "messages": msgs, "stream": False, "max_tokens": words * 2, "temperature": .4}, WAIT); say = (((d or {}).get("choices") or [{}])[0].get("message") or {}).get("content")
    say = re.sub(r"<think>.*?(?:</think>|\Z)", "", str(say or ""), flags=re.S); say = re.sub(r"\*\*|__|^#+ *", "", say, flags=re.M).strip()
    if not say: _seen["at"] = 0; from ..tools import Refused; raise Refused("The model on this computer did not answer.", "not_ready")
    return {"say": say, "sources": [], "route": "local", "model": m, "cost": None, "private": True}


def status():
    f = find(True); return {"on": bool(f), "model": f["models"][0] if f else "", "models": f["models"] if f else [], "line": "" if f else INSTALL}
