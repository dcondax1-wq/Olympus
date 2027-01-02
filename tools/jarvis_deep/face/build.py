"""The page of the Claude-app JARVIS (2027-01-01): one index.html that is the October 7 screen, and face3d.js beside it (three.js and the reactor).

    face.write(folder, cfg) -> [module names]        called by tools/jarvis_deep.py (tools/jarvis_deep/SEAM.md)
    python tools/jarvis_deep/face/build.py OUT_DIR   only the page, next to data that is already there (for looking at it)

The look is not copied by hand: the styles, the fonts, the panels (renaissance/jarvis-october.js) and the reactor (renaissance/jarvis-reactor.js with
jarvis/core-visual.js and three.js) are the site's own files, taken at build time, so a better October screen is a better page here. An artifact has no
network, so in the COPY (never in the site's files): links to other files become data inside the page, a fetch of a site file goes to the page's own data
copy (face/site.js), and the questions to a computer on 127.0.0.1 are answered by face/stats.js. Each patch below is looked for by its exact words; a patch
whose words are gone stops the build when the page cannot live without it and is skipped with a line when it can.
"""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(SRC))
WEB = os.path.join(ROOT, "tools", "web_public")
FAKE = "https://olympus.invalid/"                         # the site's files are asked for under this name; face/site.js answers
ESBUILD = "esbuild@0.24.0"
CSS = ["renaissance/base.css", "renaissance/hs.css", "renaissance/jarvis-home.css", "renaissance/jarvis-reactor.css", "renaissance/jarvis-october.css", "renaissance/jarvis-october-phone.css"]
OWN_CSS = ["face/answer.css", "face/face.css", "face/work.css"]
OPTIONAL = {"CONNECT": "jarvis/connect.js", "FIXIT": "jarvis/fixit.js"}
REN_LOOP = "  run(); setInterval(() => { if (!document.hidden) run(); }, REFRESH_MS);\n  document.addEventListener('visibilitychange', () => { if (!document.hidden) run(); });\n"

# (file, words, what stands there in the copy, can the page live without it)
PATCHES = [
    ("renaissance/ren-live.js", REN_LOOP, "  /* the Claude-app copy has no network: no refresh loop */\n", False),
    ("renaissance/jarvis-reactor.js", "new URL('.', D.currentScript.src).href", f"'{FAKE}renaissance/'", False),
    ("renaissance/jarvis-reactor.js", "first.src = HERE + 'jarvis-reactor-still.webp'", "first.src = window.JSTILL || ''", True),
    ("renaissance/jarvis-reactor.js", "if (!S.d) Object.assign(S, T);", "{ const z = window.JROOM_AT && window.JROOM_AT(T, m, cw, ch); if (z) Object.assign(T, z); } if (!S.d) Object.assign(S, T);", False),
    ("renaissance/jarvis-reactor.js", "import(HERE + '", "import('./", False),
    ("renaissance/jarvis-reactor.js", "import(OCT || PH7 ? './reactor-scene.js' : './jarvis-reactor-sky.js')", "import('./reactor-scene.js')", False),
    ("renaissance/jarvis-reactor.js", "PH7 && ch >= cw", "PH7 && (ch >= cw || ch >= 560)", True),               # a low wide window of the Claude app is a phone's screen too, unless it is a phone on its side
    ("renaissance/jarvis-reactor.js", "if (core && p7() && !quiet)", "if (core && (p7() || (OCT && !(pcNow && pcNow.on))) && !quiet)", True),   # no numbers of a computer here: the ring says the market and the day, as on his phone
    ("renaissance/jarvis-october.js", "matchMedia('(orientation: portrait)')", "matchMedia('(orientation: portrait), (min-height: 560px)')", True),
    ("renaissance/jarvis-october.js", "location.reload()", "window.JREFLOW()", True),
]
CSS_PATCHES = [("@media (orientation: landscape) { html[data-oct=\"p\"]", "@media (orientation: landscape) and (max-height: 559px) { html[data-oct=\"p\"]"), ("@media (orientation: portrait) {\nhtml[data-oct=\"p\"]", "@media (orientation: portrait), (min-height: 560px) {\nhtml[data-oct=\"p\"]")]


def read(p):
    return open(p, encoding="utf-8").read()


def data_uri(rel):
    kind = {"woff2": "font/woff2", "webp": "image/webp", "png": "image/png", "svg": "image/svg+xml"}[rel.rsplit(".", 1)[1]]
    return f"data:{kind};base64," + base64.b64encode(open(os.path.join(WEB, rel), "rb").read()).decode()


def styles():
    """the site's sheets in the order of the page, fonts inside (each once), nothing loaded from anywhere"""
    fonts, out = {}, []
    for rel in CSS:
        t = re.sub(r"/\*.*?\*/", "", read(os.path.join(WEB, rel)), flags=re.S)

        def face(m):
            key = (re.search(r"font-family:\s*\"?([^\";]+)", m.group(0)).group(1), re.search(r"font-weight:\s*([^;}]+)", m.group(0)).group(1).strip())
            fonts.setdefault(key, (rel, m.group(0)))
            return ""
        if rel.endswith("october-phone.css"):
            for a, b in CSS_PATCHES:
                t = t.replace(a, b) if a in t else print("skipped (the page lives without it):", rel, a[:40]) or t
        t = re.sub(r"@font-face\s*\{[^}]*\}", face, t)

        def url(m):
            p = os.path.normpath(os.path.join(os.path.dirname(rel), m.group(1).split("?")[0])).replace(os.sep, "/")
            return f'url("{data_uri(p)}")' if os.path.isfile(os.path.join(WEB, p)) else "none"
        out.append(re.sub(r"""url\(\s*["']?((?!data:|#)[^"')]+)["']?\s*\)""", url, t))
    head = ""
    for rel, rule in fonts.values():
        if "Rajdhani" in rule or "Orbitron" in rule:
            f = re.search(r"""url\(["']?([^"')]+)""", rule).group(1).split("?")[0]
            head += re.sub(r"""url\([^)]*\)""", lambda _m, f=f, rel=rel: f'url("{data_uri(os.path.normpath(os.path.join(os.path.dirname(rel), f)).replace(os.sep, "/"))}")', rule) + "\n"
    own = [re.sub(r"/\*.*?\*/", "", read(os.path.join(SRC, p)), flags=re.S) for p in OWN_CSS if os.path.isfile(os.path.join(SRC, p))]
    t = head + "\n".join(out + own)
    return re.sub(r"[ \t]*\n\s*", "\n", t).replace("</style", "<\\/style")


IMPORT = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(?\s*)(["'])(\.{1,2}/[^"'`$]+?\.(?:m?js|json))(?:\?[^"']*)?\1""")


def put(tmp, rel, left):
    """one script of the site into the copy, patched, and everything it imports"""
    dst = os.path.join(tmp, rel)
    if os.path.isfile(dst):
        return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    src = os.path.join(WEB, rel[11:] if rel.startswith("web_public/") else rel)      # hands/ names the site as ../../web_public
    if not os.path.isfile(src):
        return                                            # the bundler names what is missing
    t = re.sub(r"(\.m?js)\?v=[\w.\-]+", r"\1", read(src))
    for file, a, b, ok in PATCHES:
        if file == rel:
            if a in t:
                t = t.replace(a, b)
            elif ok:
                left.append(f"{file}: {a[:50]}")
            else:
                raise SystemExit(f"{file} changed: the words '{a[:70]}' are gone. Update PATCHES in tools/jarvis_deep/face/build.py")
    if rel.endswith("js"):
        t = t.replace("import.meta.url", json.dumps(FAKE + rel))
    open(dst, "w", encoding="utf-8").write(t)
    for _q, x in IMPORT.findall(t):
        put(tmp, os.path.normpath(os.path.join(os.path.dirname(rel), x)).replace(os.sep, "/"), left)


def tree(tmp, pretend=False):
    """the scripts that are needed, as on the site: <tmp>/renaissance, /jarvis, ..; <tmp>/deep = tools/jarvis_deep"""
    left = []
    os.makedirs(os.path.join(tmp, "renaissance"))
    shutil.copy(os.path.join(HERE, "stats.js"), os.path.join(tmp, "renaissance", "reactor-stats.js"))
    deep = os.path.join(tmp, "deep")
    shutil.copytree(SRC, deep, ignore=shutil.ignore_patterns("*.py", "*.md", "*.html", "*.css", "__pycache__"))
    have = {k: rel for k, rel in OPTIONAL.items() if os.path.isfile(os.path.join(WEB, rel))}
    w = lambda p, t: open(os.path.join(deep, p), "w", encoding="utf-8").write(t)   # noqa: E731
    w("mods.js", "".join(f"import * as {k}_ from '../{rel}';\nexport const {k} = {k}_;\n" if k in have else f"export const {k} = {{}};\n" for k, rel in OPTIONAL.items()))
    parts = {"mind": "./mind/index.js" if os.path.isfile(os.path.join(SRC, "mind", "index.js")) else "./face/mind-now.js", "hands": "./hands/index.js"}
    hand = os.path.isfile(os.path.join(SRC, "hands", "index.js"))
    jh = os.path.isfile(os.path.join(WEB, "jarvis", "hands.js"))      # the one list of what he can do (team BRAIN): window.JHANDS
    # the maker (../make/index.js, team APPMAKE); the pretend one only when somebody asks for it by hand. The build scene: the site's own when it is there and finished, else the drawn one
    real = os.path.isfile(os.path.join(SRC, "make", "index.js"))
    maker = "./face/maker-pretend.js" if pretend else "./make/index.js" if real else ""
    if pretend and real:                                              # the mind makes its own maker from ../make/index.js: then that one is the pretend one too
        w("make/index.js", "export { createMaker } from '../face/maker-pretend.js';\n")
    film = "renaissance/jarvis-build.js"
    film = film if os.path.isfile(os.path.join(WEB, film)) and "STUB of the first push" not in read(os.path.join(WEB, film)) else ""
    w("making.js", (f"export {{ createMaker }} from '{maker}';\n" if maker else "export const createMaker = null;\n") + f"export {{ mountBuild }} from '{'../' + film if film else './face/scene.js'}';\n")
    w("parts.js", (("import '../jarvis/hands.js';\n" if jh else "") + f"export {{ createMind }} from '{parts['mind']}';\n") + (f"export {{ createHands }} from '{parts['hands']}';\n" if hand else "export const createHands = null;\n"))
    w("room3d.js", "import '../renaissance/jarvis-reactor.js';\nexport const ROOM = window.ROOM;\n")
    for base, _dirs, files in os.walk(deep):
        for f in files:
            if f.endswith("js"):
                for _q, x in IMPORT.findall(read(os.path.join(base, f))):
                    rel = os.path.normpath(os.path.join(os.path.relpath(base, tmp), x)).replace(os.sep, "/")
                    if not rel.startswith("deep/"):
                        put(tmp, rel, left)
    return sorted(have) + (["mind"] if "mind/index" in parts["mind"] else ["mind-now"]) + (["hands"] if hand else []) + (["JHANDS"] if jh else []) + (["pretend maker"] if pretend else ["maker"] if real else []) + (["build scene"] if film else []), left


def bundle(tmp, entry, out, form="esm"):
    subprocess.run(["npx", "--yes", ESBUILD, os.path.join(tmp, entry), "--bundle", f"--format={form}", "--minify", "--target=es2020", "--loader:.json=json", "--legal-comments=none",
                    f"--outfile={os.path.join(tmp, out)}", "--log-level=error"], check=True, cwd=tmp)
    return read(os.path.join(tmp, out))


def write(folder, cfg, pretend=False):
    os.makedirs(folder, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="jarvis-face-")
    try:
        have, left = tree(tmp, pretend)
        a = subprocess.Popen([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import build; build.bundle(sys.argv[2], 'deep/room3d.js', 'out3d.js', 'iife')", HERE, tmp])
        app = bundle(tmp, "deep/deep.js", "outapp.js")
        if a.wait():
            raise SystemExit("the reactor did not bundle")
        room = read(os.path.join(tmp, "out3d.js"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for x in left:
        print("skipped (the page lives without it):", x)
    html = read(os.path.join(SRC, "page.html"))
    # the list of what his computer allows is not written here: tools/jarvis_deep.py puts it on the computer's page only (it would switch web search off)
    c = json.dumps(cfg, separators=(",", ":")).replace("<", "\\u003c")
    put = {"/*CFG*/{}/*END CFG*/": c, "/*CSS*/": styles(), "/*MOTION*/": read(os.path.join(WEB, "renaissance", "motion.js")), "/*STILL*/": data_uri("renaissance/jarvis-reactor-still.webp"), "/*APP*/": app}
    for k, v in put.items():
        assert html.count(k) == 1, k
    for k, v in put.items():
        html = html.replace(k, v if k == "/*CSS*/" else v.replace("</script", "<\\/script"))
    open(os.path.join(folder, "index.html"), "w", encoding="utf-8").write(html)
    open(os.path.join(folder, "face3d.js"), "w", encoding="utf-8").write(room)
    return have


if __name__ == "__main__":
    dst = sys.argv[1] if len(sys.argv) > 1 else "."
    # by hand = the computer build (its hands are in it, tests use that); the two real pages come from tools/jarvis_deep.py
    print("parts:", ", ".join(write(dst, {"trigger": "", "built": 0, "site": "https://dcondax1-wq.github.io", "computer": "--web" not in sys.argv}, "--pretend" in sys.argv)))
    print({f: os.path.getsize(os.path.join(dst, f)) // 1024 for f in ("index.html", "face3d.js")}, "KB")
