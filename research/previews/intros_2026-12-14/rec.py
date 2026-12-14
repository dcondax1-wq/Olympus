# rec.py <page> <out.mp4> <port>: 60 fps frame capture of render(t) at 390x844 @2x, piped into ffmpeg (H.264)
import sys, subprocess, time
from playwright.sync_api import sync_playwright
page, out, port = sys.argv[1], sys.argv[2], sys.argv[3]
FPS, HOLD = 60, .45
srv = subprocess.Popen([sys.executable, "-m", "http.server", port], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(.8)
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "slow", "-tune", "animation", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.goto(f"http://127.0.0.1:{port}/{page}"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(400)
        T = pg.evaluate("window.T"); n = int(round((T + HOLD) * FPS))
        for f in range(n + 1):
            pg.evaluate(f"render({min(f / FPS, T)})")
            ff.stdin.write(pg.screenshot(type="png"))
        b.close()
    ff.stdin.close(); ff.wait()
    print(page, "frames", n + 1, "errors", errs)
finally:
    srv.terminate()
