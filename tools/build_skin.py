"""Build the Renaissance skin files the old AGORA-shell pages load (day-skin-money 2026-12-15, owner: no Greek / purple look).

Source (readable, edit this one): tools/skin/ren-skin.css, every area in one file, rules scoped by <html data-rs="<area>">.
Output (what the pages load, last in their <head>): tools/web_public/renaissance/skin/<area>.css for each area (money, galaxy, neutral, wc, modern):
the shared rules + only that area's rules, comments and spare spaces stripped, so a page pays for its own area only (perf budgets).

    python tools/build_skin.py            write the 5 files
    python tools/build_skin.py --check    exit 1 when a file is missing or older than the source (tests call this)

After a change: bump the ?v= of the pages' skin links with tools/bump_versions.py (the lead does that when landing).
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "skin", "ren-skin.css")
OUT = os.path.join(ROOT, "tools", "web_public", "renaissance", "skin")   # inside renaissance/: published with that app, no new folder to wire
AREAS = ("money", "galaxy", "neutral", "wc", "modern")
SKIP = {"wc": (".ox-", ".d3")}   # widgets an area's pages never load (the planner has no motion kit, no 3D host): left out of its file
HEAD = "/* Renaissance skin '{a}': BUILT by tools/build_skin.py from tools/skin/ren-skin.css (edit that, then rebuild) */\n"


def rules(css: str) -> list:
    """the top-level rules as (selector, body); the skin has no @-rules and no braces inside values"""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out, depth, start, sel = [], 0, 0, ""
    for i, ch in enumerate(css):
        if ch == "{":
            if depth == 0:
                sel, start = css[start:i].strip(), i + 1
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                out.append((sel, css[start:i].strip()))
                start = i + 1
    if depth or css[start:].strip():
        raise SystemExit("build_skin: unbalanced braces in the source")
    return out


def mini(s: str) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s*([{};])\s*", r"\1", s)
    s = re.sub(r"(?<=[\w)\]\"-]):\s+", ":", s)       # 'prop: value' (a selector's ' :is(' keeps its space: it means 'inside')
    s = re.sub(r",\s+", ",", s)
    s = re.sub(r"\s+!important", "!important", s)
    s = re.sub(r"#([0-9a-fA-F])\1([0-9a-fA-F])\2([0-9a-fA-F])\3\b", r"#\1\2\3", s)   # #ffffff -> #fff
    s = re.sub(r"(?<![\d.])0\.(\d)", r".\1", s)                                            # 0.5 -> .5
    return s.replace(";}", "}")


def build(area: str, rs: list) -> str:
    keep = [(sel, body) for sel, body in rs if ('data-rs="' not in sel or f'data-rs="{area}"' in sel)
            and not any(k in sel for k in SKIP.get(area, ()))]
    return HEAD.format(a=area) + "".join(mini(sel) + "{" + mini(body).rstrip(";") + "}\n" for sel, body in keep if body)


def main() -> int:
    with open(SRC, encoding="utf-8") as fh:
        rs = rules(fh.read())
    stale = []
    for a in AREAS:
        path, text = os.path.join(OUT, a + ".css"), build(a, rs)
        old = open(path, encoding="utf-8").read() if os.path.isfile(path) else None
        if "--check" in sys.argv:
            if old != text:
                stale.append(a)
            continue
        if old != text:
            os.makedirs(OUT, exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        print(f"renaissance/skin/{a}.css  {len(text.encode()) / 1024:.1f} KB")
    if stale:
        print("build_skin: out of date: " + ", ".join(stale) + " (run python tools/build_skin.py)")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
