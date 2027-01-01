"""The first picture of the Data home screen (renaissance/assets/hs-data-still.webp, 1206 px wide): the page's own field of threads
(renaissance/data-field.js, the look of data.py's last frame) taken once at rest at an iPhone's full sharpness. The phone shows it for the
moment before the live field draws, and keeps it where WebGL is off. Needs Playwright (already in the cloud container).

    python -X utf8 tools/films/intros/hs_data_still.py
"""
import base64, functools, http.server, io, os, threading
from PIL import Image
from playwright.sync_api import sync_playwright
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "web_public")
OUT = os.path.join(WEB, "renaissance", "assets", "hs-data-still.webp")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=WEB))
threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]); c = b.new_context(viewport={"width": 402, "height": 874}, device_scale_factor=3, reduced_motion="reduce"); c.add_init_script("localStorage.setItem('oly.motion', 'still')"); p = c.new_page()
    p.goto(f"http://127.0.0.1:{srv.server_port}/renaissance/data.html?intro=0&oly-tier=off"); p.wait_for_function("window.DATAPAGE && DATAPAGE.field() && DATAPAGE.field().gl"); p.wait_for_timeout(800)
    url = p.evaluate("""async () => { const { field } = await import('./data-field.js?v=3'), d = await (await fetch('../nq/threads.json')).json(), box = document.createElement('div'), cv = document.createElement('canvas'), v = document.getElementById('dtView').getBoundingClientRect();
      box.style.cssText = `position:fixed;left:0;top:0;width:${v.width}px;height:${v.height}px`; box.append(cv); document.body.append(box); const F = await field(cv, d, { base: () => document.getElementById('dtSay').offsetTop - 6, still: true }); F.redraw(); return cv.toDataURL('image/png'); }""")
    b.close()
srv.shutdown()
im = Image.open(io.BytesIO(base64.b64decode(url.split(",")[1]))).convert("RGB")
for q in range(94, 60, -4):
    im.save(OUT, quality=q, method=6)
    if os.path.getsize(OUT) < 250_000: break
print(im.size, "quality", q, os.path.getsize(OUT) // 1000, "KB")
