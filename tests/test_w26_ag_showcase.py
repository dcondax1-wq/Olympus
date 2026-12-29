"""The sample gallery that fills itself (tools/agency_demos_build.py) and the Agency tab's first screen (agency wave 12-26, lane showcase).

    python -X utf8 -m tests.test_w26_ag_showcase        static, no browser, no network, about a second
"""
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import agency_demos_build as B  # noqa: E402

WEB = ROOT / "tools" / "web_public"
RES = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:500]}"))


def main():
    real = B.DEMOS
    with tempfile.TemporaryDirectory() as t:
        B.DEMOS, B.CARDS = Path(t), Path(t) / "cards"
        B.CARDS.mkdir()
        shutil.copy(real / "index.html", t)
        for i in ("cafe", "roofer", "law"):
            (B.DEMOS / i).mkdir()
            (B.DEMOS / i / "index.html").write_text("x", "utf-8")
            (B.CARDS / f"{i}-phone.webp").write_bytes(b"x")
        first = [x["id"] for x in B.collect()[0]]
        for i, d in (("storm", {"name": "Hail & <b>Sons</b>", "trade": "storm roofer", "line": "Watch the storm pass.", "picture_phone": "p.jpg", "picture_wide": "w.jpg"}),
                     ("newone", {"name": "New", "trade": "Florist", "line": "A line.", "picture_phone": "../../../secret.jpg", "picture_wide": "w.jpg"}),
                     ("broken", {"name": "No line", "trade": "x", "picture_phone": "p.jpg"}), ("nopic", {"name": "A", "trade": "B", "line": "C"})):
            (B.DEMOS / i).mkdir()
            for f in ("index.html", "p.jpg", "w.jpg") if i != "nopic" else ("index.html",):
                (B.DEMOS / i / f).write_text("x", "utf-8")
            (B.DEMOS / i / "demo.json").write_text(json.dumps(d), "utf-8")
        files, notes, xs = B.build()
        page, summary = files[B.DEMOS / "index.html"], json.loads(files[B.DEMOS / "summary.json"])
        check("a new folder with a demo.json comes in by itself, the flagship first, an unknown one next; the old roofer leaves the day storm lands",
              first == ["cafe", "roofer"] and [x["id"] for x in xs] == ["storm", "newone", "cafe"] and summary["n"] == 3, (first, [x["id"] for x in xs]))
        check("its pictures: only files inside its own folder", summary["demos"][0]["phone"] == "storm/p.jpg" and summary["demos"][1]["phone"] == "newone/w.jpg", summary["demos"][:2])
        check("its words are text, never markup", "<b>Sons" not in page and "Hail &amp; &lt;b&gt;Sons" in page)
        check("a demo.json without its words, a sample without a picture: left out, and said", len(notes) == 2 and "broken" in " ".join(notes) and "nopic" in " ".join(notes), notes)
        for p, x in files.items():
            p.write_text(x, "utf-8")
        again = B.build()[0]
        check("a second run changes nothing", all(p.read_text("utf-8") == x for p, x in again.items()))
        B.DEMOS, B.CARDS = real, real / "cards"
    setup, monthly = B.price()
    book = json.loads((ROOT / "agency/pricebook.json").read_text("utf-8"))["packages"][0]
    check("prices come from the price book", (setup, monthly) == (book["setup"], book["monthly"]))
    html = (WEB / "renaissance/agency-all.html").read_text("utf-8")
    at = [html.find(s) for s in ('id="ab-road"', 'id="ab-fresh"', 'id="ab-deck"', 'id="samples"')]
    check("All agency tools (the tab before 12-28): the road, the slot for the new websites, the shops to decide, the samples, in this order", -1 not in at and at == sorted(at), at)
    road = html[at[0]:html.index("</nav>", at[0])]
    check("the road has four steps and every one leads somewhere", re.findall(r'data-step="(\w+)"', road) == ["pick", "show", "call", "close"]
          and all((WEB / "renaissance" / h).resolve().is_file() if not h.startswith("#") else f'id="{h[1:]}"' in html for h in re.findall(r'href="([^"]+)"', road)))
    js = (WEB / "renaissance/agency-show.js").read_text("utf-8") + (WEB / "agency/demos/show.js").read_text("utf-8")
    check("the samples' scripts never write markup and ask no other host", not re.search(r"innerHTML|insertAdjacentHTML|document\.write|https?://", js))
    print(f"\n{sum(RES)}/{len(RES)} " + ("ALL PASS" if all(RES) else "FAILED"))
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
