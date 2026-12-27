"""THE SAMPLE GALLERY'S BUILDER (agency wave 12-26, lane showcase): tools/web_public/agency/demos/ -> summary.json + the cards in index.html.

    python tools/agency_demos_build.py              reads every demos/<name>/ and writes summary.json and the cards (no browser, a second)
    python tools/agency_demos_build.py --check      says whether that would change anything (exit 1 = run it)
    python tools/agency_demos_build.py --film       first films every sample in the gallery that has no moving picture yet (Chromium + ffmpeg)
    python tools/agency_demos_build.py --film chair storm        films just these again

A NEW SAMPLE NEEDS NOTHING BUT ITS FOLDER: demos/<name>/index.html + demo.json {name, trade, line, picture_phone, picture_wide}
(may also hold: say = the ten-second line, chip = one word for the row of trades, order, setup / monthly, film_phone / film_wide,
gesture = [[x, y], ...] in parts of the screen, 0 to 1, for the filmed finger). Pictures are paths inside its folder.
Samples listed in ORDER come first, in that order; a new folder nobody listed comes right after the flagships. A sample in OUT has left
the gallery (its files stay and its link still works); one in REPLACED leaves by itself the day the better one lands.
The Agency tab (renaissance/agency-show.js) and the gallery both read what this writes. Prices: agency/pricebook.json, nowhere else.
"""
from __future__ import annotations

import html
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "tools" / "web_public"
DEMOS = WEB / "agency" / "demos"
CARDS = DEMOS / "cards"          # <id>-phone.webp / -wide.webp (stills) and .mp4 (the same, moving)

FLAGSHIPS = ["storm", "gloss", "climate", "decks", "garage", "chair", "skin", "smile", "power", "pipes"]
ORDER = FLAGSHIPS + ["*", "cafe", "hvac", "roofer", "detailer", "landscaping", "dentist", "barber", "autorepair", "restaurant", "gym", "groomer", "contractor", "medspa", "bakery"]
REPLACED = {"roofer": "storm", "detailer": "gloss"}
OUT = {"estate", "shed", "law"}  # the oldest template, and one that is words only

# the samples from before demo.json: id -> (name, trade, chip, line, say)
OLD = {
    "cafe": ("Blue Tile Coffee", "Cafe or coffee shop", "Cafe", "Pour your own latte art, then order ahead.", "They play with the cup, then they come in to show you. No chain gives them that."),
    "hvac": ("Cold Creek Heating & Air", "Heating and cooling", "Heating", "Turn the thermostat and see why one room stays cold.", "Everyone has one cold room. This shows them why, with your number right under it."),
    "landscaping": ("Long Meadow Gardens", "Landscaper", "Landscaping", "Slide through the year and watch one garden change.", "They see the whole year in one slide, so you are not selling one cut, you are selling the year."),
    "dentist": ("Harbor Street Dental", "Dentist", "Dentist", "Tap the tooth that hurts and see what happens next.", "People with a sore tooth look at night. This lets them point at it and ask for a visit before you open."),
    "barber": ("Fourth Chair", "Barber shop", "Barber", "Drag the clippers and shave the headline clean.", "They pick the cut on the bus and book the chair before they get off."),
    "autorepair": ("Bay Four Auto", "Auto repair shop", "Auto repair", "Pull a brake apart and see what each part costs.", "People fear the garage bill. This shows them what they pay for, so they call you and not the chain."),
    "restaurant": ("Lantern & Thyme", "Restaurant", "Restaurant", "Carry a lantern across the table and light up dinner.", "Your customers decide on their phone. This lets them see the dish and book before they've left the sofa."),
    "gym": ("Ironfold Strength", "Gym or trainer", "Gym", "Load the bar and watch it bend.", "People decide on a gym at night, on the phone. This books the first session before you are awake."),
    "groomer": ("Suds & Scruff", "Pet groomer", "Pet groomer", "Rub the mud off the dog, then dry and trim him.", "Nobody closes a page with a muddy dog on it. By the time he is clean, they have your prices."),
    "contractor": ("Oxbow Build", "Contractor or remodeler", "Contractor", "Slide week by week and watch the addition go up.", "They see week nine before week one. That is the question every homeowner asks you first."),
    "medspa": ("Halden", "Med spa", "Med spa", "See how deep each treatment works.", "It answers the scary question first, calmly. Then they talk to your nurse."),
    "bakery": ("Third Rise", "Bakery", "Bakery", "Bake a loaf, then see what is still warm.", "Saturday sells out by noon. Let people reserve on Friday night, and you know how much to bake."),
    "roofer": ("Northgable Roofing", "Roofer", "Roofer", "Drag the storm off the roof.", "One extra roof can pay for this. Homeowners drag the storm off, pick their shingle here, then call you."),
    "detailer": ("Glossworks Detail Studio", "Car detailer", "Detailer", "Rub the dull paint until it shines.", "Your Instagram shows the shine. This turns that shine into bookings, with the price on the page."),
}


def _s(v, n):
    return re.sub(r"\s+", " ", str(v or "")).strip()[:n]


def _file(d, rel):
    """a picture path from a demo.json -> its path from demos/, only when it is a real file inside that demo's own folder"""
    if not isinstance(rel, str) or not rel.strip():
        return ""
    base = (DEMOS / d).resolve()
    rel = rel.strip().split("?")[0]
    for cand in (base / rel, DEMOS / rel, ROOT / rel):
        p = cand.resolve()
        if p.is_file() and base in p.parents:
            return p.relative_to(DEMOS.resolve()).as_posix()
    return ""


def _pic(i, d, key, ext):
    own = CARDS / f"{i}-{key}.{ext}"
    if own.is_file():
        return f"cards/{own.name}"
    return _file(i, d.get(("film_" if ext == "mp4" else "picture_") + key))


def price():
    p = next(x for x in json.loads((ROOT / "agency/pricebook.json").read_text("utf-8"))["packages"] if x["id"] == "starter")
    return int(p["setup"]), int(p["monthly"])


def collect():
    """(samples in the gallery, notes): the best first"""
    setup, monthly = price()
    ids = sorted(p.parent.name for p in DEMOS.glob("*/index.html") if re.fullmatch(r"[a-z0-9-]+", p.parent.name))
    shown, notes = [], []
    for i in ids:
        if i in OUT or REPLACED.get(i) in ids:
            continue
        f, d = DEMOS / i / "demo.json", {}
        if f.is_file():
            try:
                d = json.loads(f.read_text("utf-8"))
                d = d if isinstance(d, dict) else {}
            except ValueError as e:
                notes.append(f"{i}: demo.json cannot be read ({e}); left out")
                continue
        elif i in OLD:
            d = dict(zip(("name", "trade", "chip", "line", "say"), OLD[i]))
        else:
            notes.append(f"{i}: no demo.json; left out")
            continue
        x = {"id": i, "name": _s(d.get("name"), 48), "trade": _s(d.get("trade"), 40), "line": _s(d.get("line"), 120), "say": _s(d.get("say"), 200),
             "phone": _pic(i, d, "phone", "webp"), "wide": _pic(i, d, "wide", "webp"), "film_phone": _pic(i, d, "phone", "mp4"), "film_wide": _pic(i, d, "wide", "mp4"),
             "setup": int(d.get("setup") or setup), "monthly": int(d.get("monthly") or monthly)}
        x["trade"] = x["trade"][:1].upper() + x["trade"][1:]
        x["chip"] = _s(d.get("chip"), 18) or (x["trade"] if len(x["trade"]) <= 18 else re.split(r"[,&]| and | or ", x["trade"])[0].strip()[:22])
        x["phone"], x["wide"] = x["phone"] or x["wide"], x["wide"] or x["phone"]
        if not (x["name"] and x["trade"] and x["line"]):
            notes.append(f"{i}: demo.json needs name, trade and line; left out")
            continue
        if not x["phone"]:
            notes.append(f"{i}: no picture yet; run with --film {i}")
            continue
        o = d.get("order")
        x["_o"] = (o if isinstance(o, (int, float)) and not isinstance(o, bool) else ORDER.index(i) if i in ORDER else ORDER.index("*"), i)
        x["_g"] = d.get("gesture")
        shown.append(x)
    return sorted(shown, key=lambda x: x["_o"]), notes


def card(x, n):
    e = lambda v: html.escape(str(v), quote=True)
    film = "".join(f' data-film-{k}="{e(x["film_" + k])}"' for k in ("phone", "wide") if x["film_" + k])
    say = f'\n        <p class="pitch owner-only"><em>Say in ten seconds</em>{e(x["say"])}</p>' if x["say"] else ""
    return f'''    <article class="demo" id="s-{x["id"]}">
      <a class="shot" href="{x["id"]}/" data-show="{x["id"]}"{film} aria-label="Open {e(x["name"])}, the {e(x["trade"].lower())} sample"><picture><source media="(min-width: 760px)" srcset="{e(x["wide"])}"><img src="{e(x["phone"])}" alt="" {'fetchpriority="high"' if not n else 'loading="lazy"'} decoding="async"></picture></a>
      <div class="in">
        <h2>{e(x["trade"])}</h2>
        <p class="what">{e(x["line"])}</p>
        <p class="cost owner-only"><span data-price="{x["id"]}.setup">${x["setup"]:,}</span> to build, <span data-price="{x["id"]}.month">${x["monthly"]}</span> a month</p>{say}
      </div>
    </article>'''


def between(text, name, body):
    a, b = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    i, j = text.index(a) + len(a), text.index(b)
    return text[:i] + "\n" + body + "\n" + text[j:]


def build():
    """{path: text} of what should be on disk, and the notes"""
    xs, notes = collect()
    e = html.escape
    page = (DEMOS / "index.html").read_text("utf-8")
    page = between(page, "samples", "\n".join(card(x, n) for n, x in enumerate(xs)))
    page = between(page, "trades", "\n".join(f'      <a href="#s-{x["id"]}">{e(x["chip"])}</a>' for x in xs))
    old = {}
    try:
        old = json.loads((DEMOS / "summary.json").read_text("utf-8"))
    except (OSError, ValueError):
        pass
    top = [x["chip"].lower() for x in xs[:3]]
    new = {"n": len(xs), "label": f"{len(xs)} sample sites to show", "next": "Open one on your phone: " + (", ".join(top[:-1]) + " or " + top[-1] if len(top) > 1 else "".join(top)), "t": 0,
           "demos": [{k: v for k, v in x.items() if k[0] != "_" and v != ""} for x in xs]}
    same = {k: v for k, v in old.items() if k != "t"} == {k: v for k, v in new.items() if k != "t"}
    new["t"] = old["t"] if same and isinstance(old.get("t"), int) else int(time.time())
    return {DEMOS / "index.html": page, DEMOS / "summary.json": json.dumps(new, ensure_ascii=False, indent=1) + "\n"}, notes, xs


# ------------------------------------------------------------------------------------------------ the filming
KEYS = ("phone", "wide")


def film(ids, base):
    """tools/agency_demos_film.js opens each sample, plays its one gesture and saves the pictures; ffmpeg makes the loop, Pillow the still"""
    from PIL import Image
    CARDS.mkdir(exist_ok=True)

    def one(job):
        i, key = job
        with tempfile.TemporaryDirectory() as t:
            r = subprocess.run(["node", str(ROOT / "tools/agency_demos_film.js"), base, str(DEMOS), i, key, t], capture_output=True, text=True, timeout=240)
            if r.returncode:
                return f"  {i} {key}: FAILED {(r.stderr or r.stdout).strip()[-300:]}"
            m = json.loads(r.stdout.strip().splitlines()[-1])
            out, width = CARDS / f"{i}-{key}", 640 if key == "phone" else 1280
            # a drag cannot be undone: melt the end back into the first picture instead (a slider goes there and back by itself)
            melt = "" if m["loops"] else f",split[a][b];[b]trim=0:0.5,setpts=PTS-STARTPTS[s];[a]trim=0.5,setpts=PTS-STARTPTS[m];[m][s]xfade=transition=fade:duration=0.5:offset={m['n'] / m['fps'] - 1:.2f}"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(m["fps"]), "-i", f"{t}/%03d.jpg", "-vf", f"scale={width}:-2:flags=lanczos,format=yuv420p{melt}",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "30", "-movflags", "+faststart", "-an", f"{out}.mp4"], check=True)
            im = Image.open(f"{t}/{m['still']:03d}.jpg")
            im.resize((width, round(im.height * width / im.width)), Image.LANCZOS).save(f"{out}.webp", quality=80, method=6)
        return f"  {i} {key}: film {out.with_suffix('.mp4').stat().st_size // 1024} KB, still {out.with_suffix('.webp').stat().st_size // 1024} KB"
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as ex:
        for line in ex.map(one, [(i, k) for i in ids for k in KEYS]):
            print(line, flush=True)


def films_wanted(names):
    if names:
        return names
    ids = sorted(p.parent.name for p in DEMOS.glob("*/index.html"))
    return [i for i in ids if i not in OUT and REPLACED.get(i) not in ids and (i in OLD or (DEMOS / i / "demo.json").is_file())
            and not all((CARDS / f"{i}-{k}.mp4").is_file() for k in KEYS)]


def serve():
    import functools
    import http.server
    import threading

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(WEB)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main(argv):
    if "--film" in argv:
        ids = films_wanted([a for a in argv if not a.startswith("-")])
        srv = serve()
        film(ids, f"http://127.0.0.1:{srv.server_port}/agency/demos/")
        srv.shutdown()
        if "--only" in argv:
            return 0
    files, notes, xs = build()
    stale = [p for p, t in files.items() if not p.is_file() or p.read_text("utf-8") != t]
    for n in notes:
        print("  note:", n)
    if "--check" in argv:
        print("sample gallery: " + ("run python tools/agency_demos_build.py" if stale else f"up to date, {len(xs)} samples"))
        return 1 if stale else 0
    for p in stale:
        p.write_text(files[p], "utf-8", newline="\n")
    print(f"sample gallery: {len(xs)} samples, best first: {', '.join(x['id'] for x in xs)}" + ("" if stale else " (nothing changed)"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
