# overview card: one key frame of each intro, numbered + named
import subprocess, sys, time, io
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont
KEY = [("i1.html", 1.7, "1  Summit Light", "gold light climbs the ridge, the star ignites"),
       ("i2.html", 1.2, "2  Into the Icon", "the icon you tap opens and dives into the star"),
       ("i3.html", 1.65, "3  Alpenglow", "night sky, first light on the peak, bot status"),
       ("i4.html", 1.0, "4  Contours", "a map's contour lines lift into the mountain"),
       ("i5.html", 2.4, "5  Your Climb", "your real 50K climb + ATLAS payout, then Home")]
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8850"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(.8)
shots = []
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        for page, t, *_ in KEY:
            pg.goto(f"http://127.0.0.1:8850/{page}"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(300)
            pg.evaluate(f"render({t})"); shots.append(Image.open(io.BytesIO(pg.screenshot())).convert("RGB"))
        b.close()
finally: srv.terminate()
W, H, G, M, TOPH, LAB = 520, 1126, 36, 60, 170, 150
card = Image.new("RGB", (M * 2 + 5 * W + 4 * G, TOPH + H + LAB + 40), "#000")
d = ImageDraw.Draw(card)
F = "/usr/share/fonts/opentype/inter/"
t1 = ImageFont.truetype("/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/intros/cinzel.ttf", 64) if False else ImageFont.truetype(F + "Inter-SemiBold.otf", 30)
d.text((M, 62), "OLYMPUS  ·  5 OPENING INTROS", font=ImageFont.truetype(F + "Inter-Bold.otf", 46), fill="#f1c14b")
d.text((M, 122), "Each plays once when you open the app (about 3 seconds, tap to skip), then lands on Home.", font=ImageFont.truetype(F + "Inter-Medium.otf", 28), fill="#b9a6d8")
for i, (im, (_, _, name, line)) in enumerate(zip(shots, KEY)):
    x = M + i * (W + G); im = im.resize((W, H), Image.LANCZOS)
    mask = Image.new("L", (W, H), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, W - 1, H - 1), 44, fill=255)
    card.paste(im, (x, TOPH), mask)
    d.rounded_rectangle((x - 2, TOPH - 2, x + W + 1, TOPH + H + 1), 46, outline="#4d2e76", width=3)
    d.text((x + 6, TOPH + H + 30), name, font=ImageFont.truetype(F + "Inter-Bold.otf", 36), fill="#ffffff")
    d.text((x + 6, TOPH + H + 82), line, font=ImageFont.truetype(F + "Inter-Medium.otf", 22), fill="#9c92ad")
card.save("intros_overview.png", optimize=True); print(card.size)
