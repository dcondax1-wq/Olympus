"""The site worker opens every page NEWEST FIRST (12-18; the owner's phone opened Home as the copy saved before an update: the old page
asked for deck.css, deleted that night, and drew unstyled at 12:51 AM). Browser, about 20 s (tests/run_area.py takes the lock):

    python -X utf8 -m tests.test_sw_pages

a. static: tools/web_public/sw.js answers a navigation network first (PAGE_WAIT_MS, then the saved copy; a late answer refreshes it),
   before the cache-first rule for ?v= files.
b. Chromium with the REAL sw.js on a local https site (a throwaway certificate, as on GitHub Pages; no-cache answers so only the worker
   can keep a copy): a page opened once is saved; the page changes on the site -> the next open shows the NEW page (the old rule showed
   the saved one); the site hangs -> the saved copy within ~3 s; offline -> the saved copy; a ?v= file stays cache first.
"""
from __future__ import annotations

import http.server
import os
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
RES = []


def check(name, cond, detail=""):
    RES.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({str(detail)[:300]})" if detail and not cond else ""))


def static():
    sw = open(os.path.join(WEB, "sw.js"), encoding="utf-8").read()
    nav, ver = sw.find("if (req.mode === 'navigate')"), sw.find("if (url.search.includes('v='))")
    block = sw[nav:ver] if 0 <= nav < ver else ""
    check("a. sw.js: a navigation is network first (PAGE_WAIT_MS race, then the saved copy; the late answer refreshes it), before the ?v= rule",
          "PAGE_WAIT_MS" in block and "Promise.race([net" in block and "put(req, r)" in block and "e.waitUntil(net" in block
          and "return copy" in block and "offlinePage()" in block and "const PAGE_WAIT_MS = " in sw)


PAGE = "<!doctype html><html><head><meta charset='utf-8'><title>t</title></head><body><p id='v'>{v}</p></body></html>"
INDEX = ("<!doctype html><html><head><meta charset='utf-8'><title>start</title></head><body><p>start</p>"
         "<script>navigator.serviceWorker.register('sw.js').then(() => navigator.serviceWorker.ready).then(() => { window.__ready = 1; });</script>"
         "</body></html>")


def site():
    d = tempfile.mkdtemp(prefix="le_swpages_")
    shutil.copy(os.path.join(WEB, "sw.js"), os.path.join(d, "sw.js"))
    os.makedirs(os.path.join(d, "renaissance"))
    open(os.path.join(d, "index.html"), "w").write(INDEX)
    open(os.path.join(d, "renaissance", "page.html"), "w").write(PAGE.format(v="V1"))
    open(os.path.join(d, "renaissance", "kit.js"), "w").write("window.__kit = 'K1';")
    return d


def serve(folder, state):
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=folder, **k)

        def end_headers(self):
            self.send_header("Cache-Control", "no-cache")
            super().end_headers()

        def do_GET(self):
            if state.get("hang") and "page.html" in self.path:
                time.sleep(6)
            return super().do_GET()

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    d = tempfile.mkdtemp(prefix="le_swcert_")
    key, crt = os.path.join(d, "k.pem"), os.path.join(d, "c.pem")
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", key, "-out", crt, "-days", "1",
                    "-subj", "/CN=127.0.0.1"], capture_output=True, check=True, timeout=60)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(crt, key)
    srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"https://127.0.0.1:{srv.server_port}"


def browser():
    from playwright.sync_api import sync_playwright
    folder, state = site(), {}
    srv, base = serve(folder, state)
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(args=["--ignore-certificate-errors"])
            ctx = br.new_context(ignore_https_errors=True)
            p = ctx.new_page()
            p.goto(base + "/index.html")
            p.wait_for_function("() => window.__ready === 1", timeout=15000)
            p.reload()
            p.wait_for_function("() => !!navigator.serviceWorker.controller", timeout=15000)
            p.goto(base + "/renaissance/page.html")
            first = p.text_content("#v")
            p.evaluate("() => new Promise((ok) => { const s = document.createElement('script'); s.src = 'kit.js?v=1'; s.onload = ok; document.head.appendChild(s); })")
            p.wait_for_timeout(400)                                   # the worker's put() lands
            check("b. the worker controls the page; the first open is the site's page", first == "V1" and p.evaluate("!!navigator.serviceWorker.controller"), first)

            open(os.path.join(folder, "renaissance", "page.html"), "w").write(PAGE.format(v="V2"))
            open(os.path.join(folder, "renaissance", "kit.js"), "w").write("window.__kit = 'K2';")
            p.goto(base + "/renaissance/page.html")
            second = p.text_content("#v")
            check("b. the page changed on the site: the next open shows the NEW page (not the saved one)", second == "V2", second)
            kit = p.evaluate("() => new Promise((ok) => { const s = document.createElement('script'); s.src = 'kit.js?v=1'; s.onload = () => ok(window.__kit); document.head.appendChild(s); })")
            check("b. a ?v= file stays cache first (same tag = the saved copy; a new tag fetches it)", kit == "K1", kit)
            p.wait_for_timeout(400)

            state["hang"] = True
            t0 = time.time()
            p.goto(base + "/renaissance/page.html", timeout=15000)
            took, third = time.time() - t0, p.text_content("#v")
            check("b. the site hangs: the saved copy within ~3 s (PAGE_WAIT_MS 2 s)", third == "V2" and took < 3.5, (third, round(took, 2)))
            state["hang"] = False

            ctx.set_offline(True)
            p.goto(base + "/renaissance/page.html")
            check("b. offline: the saved copy opens", p.text_content("#v") == "V2", p.text_content("#v"))
            ctx.set_offline(False)
            br.close()
    finally:
        srv.shutdown()
        shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    static()
    if "--static" not in sys.argv:
        browser()
    print(f"\n{sum(RES)}/{len(RES)} passed" + ("" if all(RES) else "  FAILURES"))
    sys.exit(0 if all(RES) else 1)
