"""The video page (tools/web_public/videos/): Google watches the LIT videos from the owner's own browser. Driven in Chromium at iPhone width against a
stand-in for Google: wrong key, normal run, a video that fails, a short limit, the day's limit, a page closed half way, copy.
python -X utf8 -m tests.test_videos_page"""
import functools, http.server, json, os, re, sys, threading
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WEB = os.path.join(ROOT, "tools", "web_public"); SHOTS = os.environ.get("VIDEO_SHOTS")
sys.path.insert(0, os.path.join(ROOT, "research", "lit", "taught")); import watch
D = json.load(open(os.path.join(WEB, "videos", "videos.json"), encoding="utf8")); IDS = [v["id"] for v in D["videos"]]; good = bad = 0
G = dict(jobs={}, polls={}, posts=[], day_limit_after=None, short=set(), fail=set(), hold=False)


def check(name, ok, extra=""):
    global good, bad; good += bool(ok); bad += not ok; print(("ok  " if ok else "BAD "), name, extra if not ok else "")


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, code, x): b = json.dumps(x).encode(); self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def key_ok(self): return self.headers.get("x-goog-api-key") == "GOOD-KEY" or self.out(400, {"error": {"message": "API key not valid. Please pass a valid API key."}})
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if not self.key_ok(): return
        v = b["input"][0]["uri"][-11:]; G["posts"].append((v, b["model"], b))
        if G["day_limit_after"] is not None and len([p for p in G["posts"]]) > G["day_limit_after"]: return self.out(429, {"error": {"message": "Quota exceeded: requests per day"}})
        i = f"job{len(G['jobs'])}"; G["jobs"][i] = v; self.out(200, {"id": i, "status": "in_progress"})
    def do_GET(self):
        if not self.path.startswith("/mock"): return super().do_GET()
        if not self.key_ok(): return
        if "/models" in self.path: return self.out(200, {"models": []})
        i = self.path.rsplit("/", 1)[1]; v = G["jobs"].get(i); n = G["polls"][i] = G["polls"].get(i, 0) + 1
        if v is None: return self.out(404, {"error": {"message": "not found"}})
        if n < 2 or G["hold"]: return self.out(200, {"id": i, "status": "in_progress"})
        if v in G["short"]: G["short"].discard(v); return self.out(200, {"id": i, "status": "failed", "errors": [{"code": "RESOURCE_EXHAUSTED", "message": "per minute"}]})
        if v in G["fail"]: return self.out(200, {"id": i, "status": "failed", "errors": [{"message": "private video"}]})
        a = {k: f"{k} of {v} <img src=x onerror=window.HACK=1>" for k in D["fields"][:-1]}; a["examples"] = [{"side": "short", "entry": 1.5}]
        self.out(200, {"id": i, "status": "completed", "steps": [{"type": "thought", "content": [{"type": "text", "text": "{no"}]}, {"type": "model_output", "content": [{"type": "text", "text": "```json\n" + json.dumps(a) + "\n```"}]}]})


def main():
    from playwright.sync_api import sync_playwright
    check("the page asks what watch.py asks, about the same videos", D["ask"] == watch.ASK and D["fields"] == list(watch.FIELDS) and [(v["title"], v["id"]) for v in D["videos"]] == watch.videos())
    check("the site builder copies the folder (a folder it does not name never goes live)", '"videos"' in open(os.path.join(ROOT, "tools", "build_web_dashboard.py"), encoding="utf8").read())
    src = "".join(open(os.path.join(WEB, "videos", f), encoding="utf8").read() for f in ("videos.js", "index.html"))
    check("answers are never put in as HTML", not re.search(r"innerHTML|insertAdjacentHTML|document\.write", src))
    check("only Google is called", set(re.findall(r"https://([\w.-]+)", src)) <= {"generativelanguage.googleapis.com", "www.youtube.com", "aistudio.google.com"})
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=WEB)); threading.Thread(target=s.serve_forever, daemon=True).start()
    U = f"http://127.0.0.1:{s.server_port}/videos/index.html?mock=1"
    with sync_playwright() as p:
        b = p.chromium.launch(); c = b.new_context(viewport={"width": 402, "height": 874}, has_touch=True, permissions=["clipboard-read", "clipboard-write"], device_scale_factor=2); g = c.new_page(); errs = []
        g.on("pageerror", lambda e: errs.append(str(e))); shot = lambda n: SHOTS and g.screenshot(path=os.path.join(SHOTS, n + ".png")); say = lambda: g.inner_text("#say"); idle = lambda: g.wait_for_function("document.querySelector('#go').disabled===false", timeout=60000)
        g.goto(U); g.wait_for_selector("#list li"); shot("1-start")
        check("34 videos listed, no answers yet", g.locator("#list li").count() == 34 and g.locator("#done").is_hidden() and g.locator("#go").is_hidden())
        g.fill("#key", "WRONG"); g.click("#save"); idle(); check("a wrong key is said in plain words", "not right" in say(), say()); shot("2-wrong"); check("nothing was sent with a wrong key", not G["posts"])
        g.click("#forget"); check("the key box comes back", g.locator("#key").is_visible() and g.evaluate("localStorage.getItem('lit.videos.key')") is None)
        G["fail"] = {IDS[3]}; G["short"] = {IDS[1]}; G["day_limit_after"] = 14; g.fill("#key", " GOOD-KEY\n"); g.click("#save"); idle()
        n = g.locator("#list li.ok").count(); check("the day's limit stops it kindly and keeps what is done", 8 <= n < 34 and "3 AM ET" in say(), f"{n} {say()}"); shot("3-limit")
        check("a short limit was tried again", g.evaluate("JSON.parse(localStorage.getItem('lit.videos.v1')).answers")[IDS[1]]["model"] == watch.MODELS[0])
        check("a failed video was tried on both models", {m for v, m, _ in G["posts"] if v == IDS[3]} == set(watch.MODELS))
        check("copy so far", str(n) in g.inner_text("#copy"))
        G["day_limit_after"] = None; G["hold"] = True; before = len(G["posts"]); g.click("#go"); g.wait_for_function("Object.keys(JSON.parse(localStorage.getItem('lit.videos.v1')).jobs).length===2"); shot("4-running")
        g.goto("about:blank"); G["hold"] = False; g.goto(U); g.wait_for_selector("#list li"); g.wait_for_function("document.querySelector('#say').textContent.includes('of 34 done')", timeout=60000)
        again = [v for v, _, _ in G["posts"][before:]]; check("after a closed page Google's running jobs are picked up, not started twice", all(again.count(v) == 1 for v in again if v != IDS[3]), again)
        check("33 done, one said plainly", g.locator("#list li.ok").count() == 33 and g.locator("#list li.no").count() == 1, say())
        G["fail"] = set(); g.click("#go"); g.wait_for_function("document.querySelector('#say').textContent.includes('All 34')", timeout=60000); shot("5-done"); check("all done, one button left", g.locator("#go").is_hidden() and g.inner_text("#copy") == "Copy the answers")
        g.click("#copy"); g.wait_for_function("document.querySelector('#say').textContent.includes('Copied')"); t = g.evaluate("navigator.clipboard.readText()")
        check("the copy holds every video and every field", t.count("\n### ") == 34 and all(t.count(f"\n{k}: ") == 34 for k in D["fields"]) and '"entry":1.5' in t); check("the key is not in the copy", "GOOD-KEY" not in t); check("nothing Google wrote ran", g.evaluate("window.HACK") is None)
        check("no sideways scroll", g.evaluate("document.documentElement.scrollWidth<=innerWidth")); g.evaluate("OlyTheme.set('light')"); g.wait_for_timeout(300); shot("6-light"); check("no page errors", not errs, errs)
        c2 = b.new_context(); q = c2.new_page(); q.goto(U); q.evaluate("localStorage.setItem('jarvis.smart', JSON.stringify({on:true,provider:'gemini',keys:{gemini:'GOOD-KEY'}}))"); q.reload(); q.wait_for_selector("#list li"); check("a key already in JARVIS is used", q.locator("#go").is_visible() and q.locator("#keyform").is_hidden()); b.close()
    s.shutdown(); print(f"{good}/{good + bad}"); return bad == 0


if __name__ == "__main__": sys.exit(0 if main() else 1)
