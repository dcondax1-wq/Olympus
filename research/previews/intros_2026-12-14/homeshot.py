import subprocess, sys, time
from playwright.sync_api import sync_playwright
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8830", "-d", "/home/user/olympus/tools/web_public"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        ctx = b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        p = ctx.new_page(); errs=[]
        p.on("pageerror", lambda e: errs.append(str(e)[:120]))
        p.goto("http://127.0.0.1:8830/renaissance/home.html?intro=0", wait_until="load"); p.wait_for_timeout(6000)
        p.screenshot(path="home.png"); print("errors", errs[:3]); b.close()
finally: srv.terminate()
