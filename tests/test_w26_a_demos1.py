"""The six sample sites (dentist, HVAC, barber, auto repair, landscaping, cafe): complete, honest, small, working links.

    python -X utf8 -m tests.test_w26_a_demos1        static, no browser, no network, a few seconds
"""
import colorsys
import gzip
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "tools" / "web_public" / "agency" / "demos"
SRC = ROOT / "agency" / "demos_six" / "sites"
SITES = ("dentist", "hvac", "barber", "autorepair", "landscaping", "cafe")
PASSED, FAILED = [], []


def check(name, ok, info=""):
    (PASSED if ok else FAILED).append(name)
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "\n    - " + str(info)[:900]))


def gold(h):
    if len(h) == 4:
        h = "#" + "".join(c * 2 for c in h[1:])
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    hue, l, s = colorsys.rgb_to_hls(r, g, b)
    return 36 <= hue * 360 <= 58 and s >= .30 and .32 <= l <= .82


def main():
    before = {p: p.read_bytes() for s in SITES for p in (WEB / s).glob("*") if p.suffix in (".html", ".css", ".js")}
    out = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "agency/demos_six/build.py"), *SITES], capture_output=True, text=True)
    after = {p: p.read_bytes() for p in before}
    check("the published pages are what build.py makes from the sources", out.returncode == 0 and before == after, out.stderr or [str(p) for p in before if before[p] != after[p]])
    texts = {}
    for s in SITES:
        d, cfg = WEB / s, json.loads((SRC / s / "site.json").read_text("utf-8"))
        pages = {f: (d / f).read_text("utf-8") for f, _ in cfg["pages"]}
        css, js = (d / "site.css").read_text("utf-8"), (d / "site.js").read_text("utf-8")
        bad = []
        for f, h in pages.items():
            ids = set(re.findall(r'\bid="([^"]+)"', h))
            if len(re.findall(r"<h1[ >]", h)) != 1: bad.append(f + ": needs one h1")
            if h.count('class="sample"') != 1: bad.append(f + ": the sample line shows once")
            if 'content="noindex"' not in h: bad.append(f + ": noindex")
            if "data-theme-btn" not in h: bad.append(f + ": light / dark button")
            if not re.search(r"<title>[^<]{8,}</title>", h) or not re.search(r'name="description" content="[^"]{40,}"', h): bad.append(f + ": title / description")
            for u in re.findall(r'(?:href|src|srcset)="([^"]+)"', h):
                if u.startswith(("tel:", "#", "data:")): continue
                if u.startswith(("http", "//")): bad.append(f + ": outside link " + u); continue
                p = u.split("?")[0].split("#")[0]
                if not (d / ("index.html" if p in ("", "./") else p)).is_file(): bad.append(f"{f}: missing {u}")
            for i in re.findall(r'<label[^>]*for="([^"]+)"', h):
                if i not in ids: bad.append(f"{f}: a label without its field {i}")
            for tel in re.findall(r"\(\d{3}\) \d{3}-\d{4}", h):
                if not re.fullmatch(r"\(555\) 010-01\d\d", tel): bad.append(f"{f}: not a sample phone number {tel}")
        check(f"{s}: 4 real pages, one h1 each, every link and file exists, 555 phones, the sample line once", len(pages) == 4 and not bad, bad)
        said = html.unescape(re.sub(r"<script.*?</script>|<[^>]+>", " ", " ".join(pages.values()), flags=re.S))
        texts[s] = said + js
        form = "".join(pages.values())
        check(f"{s}: the form says a sample sends nothing, and the code sends nothing", "This sample sent nothing" in form and not re.search(r"fetch\(|XMLHttpRequest|sendBeacon|WebSocket|https?://(?!www\.w3\.org)", js + css), "")
        first = sum(len(gzip.compress((d / n).read_bytes())) for n in ("index.html", "site.css", "site.js"))
        first += sum(p.stat().st_size for p in d.glob("*.woff2"))
        seen = set(re.findall(r'(?<!data-)(?:src|srcset|href)="([\w-]+\.webp)"', pages["index.html"])) - ({"cup.webp"} if s == "cafe" else set())
        seen |= {"landscaping": {"spring.webp"}, "autorepair": {p.name for p in d.glob("*.webp")}}.get(s, set())
        phone = first + sum((d / n).stat().st_size for n in seen)
        check(f"{s}: a phone's first view is {phone // 1024} KB (under 150)", phone < 150 * 1024, sorted(seen))
        heavy = max((p.stat().st_size for p in d.glob("*.webp")), default=0)
        check(f"{s}: page, styles, code and fonts {first // 1024} KB (under 90), biggest picture {heavy // 1024} KB (under 150)", first < 90 * 1024 and heavy < 150 * 1024)
        g = sorted({c for c in re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", css + js + form) if gold(c)})
        check(f"{s}: no gold", not g, g)
        check(f"{s}: a font with its licence next to it, a thumbnail", all((d / (p.stem + "-OFL.txt")).is_file() for p in d.glob("*.woff2")) and (d / "thumb.jpg").is_file())
        if shutil.which("node"):
            tmp = subprocess.run(["node", "--input-type=module", "--check"], input=js, capture_output=True, text=True)
            check(f"{s}: the script parses", tmp.returncode == 0, tmp.stderr)
    with tempfile.TemporaryDirectory() as t:                             # the same site for a real client
        run = lambda c, o: (Path(t, "c.json").write_text(json.dumps(c), "utf-8"), subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "agency/demos_six/build.py"), "dentist", "--client", t + "/c.json", "--out", o], capture_output=True, text=True))[1]
        c = {"name": "Test Dental", "phone": "(555) 010-0199", "street": "1 Test Road", "town": "Testville", "foot": "A test.", "approved": True, "replace": {"$120": "$140"}, "confirmed": ["$95"]}
        r = run(c, t + "/draft")
        page = Path(t, "draft/index.html").read_text("utf-8")
        check("for a client: with sample prices left it stays a marked, hidden draft even when approved, and lists them", "sample prices to ask" in r.stdout and "$1,150" in r.stdout and 'content="noindex"' in page and "Draft for Test Dental" in page, r.stdout + r.stderr)
        c["confirmed"] += re.findall(r"\$[\d,.]*\d", r.stdout.split("confirmed): ")[-1])
        r = run(c, t + "/live")
        every = "".join(p.read_text("utf-8") for p in Path(t, "live").glob("*.*") if p.suffix in (".html", ".js"))
        check("for a client: all settled = live, their name / phone / prices everywhere, nothing of the sample left", "LIVE" in r.stdout and not re.search(r"Harbor Street|010-?0142|noindex|made up|\(sample\)|\$120|, 120\]", every) and "$140" in every and ", 140]" in every and "maps/search" in every, r.stdout + r.stderr + str(re.findall(r".{30}(?:Harbor Street|010-?0142|noindex|made up|\(sample\)|\$120|, 120\]).{20}", every)))
        check("for a client: refuses to write private details inside this public repo", run(c, str(ROOT / "agency/x_client")).returncode == 2 and not (ROOT / "agency/x_client").exists())
    word = r"testimonial|\blicensed\b|award[- ]winning|\b5[- ]star|\btop[- ]rated|#1 |\bguarantee|happy customers|trading|\bbots?\b|olympus|seamless|elevate|unlock"
    hits = {s: re.findall(word, t, re.I) for s, t in texts.items() if re.search(word, t, re.I)}
    check("no made-up praise, no guarantee, no word about the owner's other business", not hits, hits)
    print(f"\n{len(PASSED)} passed, {len(FAILED)} failed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
