# grab.py <page> <t1,t2,...> -> stills for a quick look
import sys, subprocess, time
from playwright.sync_api import sync_playwright
page, ts = sys.argv[1], [float(x) for x in sys.argv[2].split(',')]
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8831"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(.8)
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={"width":390,"height":844}, device_scale_factor=1)
        errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.goto(f"http://127.0.0.1:8831/{page}"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(300)
        from PIL import Image
        ims=[]
        for t in ts:
            pg.evaluate(f"render({t})"); f=f"/tmp/g_{t}.png"; pg.screenshot(path=f); ims.append(Image.open(f).convert('RGB').resize((195,422)))
        sheet=Image.new('RGB',(195*len(ims)+6*(len(ims)-1),422),'#444')
        for i,im in enumerate(ims): sheet.paste(im,(i*201,0))
        sheet.save(page.replace('.html','_sheet.png')); print("errors", errs)
        b.close()
finally: srv.terminate()
