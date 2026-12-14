"""Build AETHER for the Claude app (2026-12-14, owner: "Everything must be free ... make it work").

    python tools/aether_artifact.py OUT_DIR [--site https://dcondax1-wq.github.io]

Inside the Claude app an artifact page can ask Claude (`sample`), speak (`tts`) and hear (`dictation`) on the owner's own Claude plan,
so AETHER answers anything with no API bill. That page has no network, so this script:
  1. bundles tools/web_public/aether/aether.js with the live model it uses (renaissance/ren-live.js, olympus/truth.js, nq/nqbars.js)
     into one module (esbuild via npx, the ?v= tags stripped first), plus the public docs (privacy-masked) Claude can search;
  2. takes a snapshot of the owner's live Olympus data by opening the public site in Chromium and calling the same loader every
     Olympus screen uses (window.REN.load(): home.json, the PC's signed status post, money, decisions, news), bars left out;
  3. writes OUT_DIR/aether.html: one self-contained page (CSS, names, snapshot, bundle inline). The page says how old the snapshot is.
Publish it with the Artifact tool (capabilities sample, tts, dictation; see docs/AETHER.md). Nothing here touches the bot or the repo.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
# the Olympus docs AETHER can search inside the Claude app (most useful first; the rest of docs/*.md smallest first, to the cap)
KNOW_FIRST = ["STATE.md", "STRATEGY.md", "docs/ACCOUNT_RULES.md", "docs/TESTED_AND_REJECTED.md", "docs/OLYMPUS_MAP.md", "docs/DECEMBER_PLAN.md",
              "docs/MONEY_MACHINE.md", "docs/MONEY_MACHINES.md", "docs/FIRM2_RULES.md", "docs/AGENCY.md", "docs/BUSINESS.md",
              "docs/COLD_CALLING_RULES.md", "docs/CONNECT_MONEY.md", "docs/PC_OFF_PLAN.md", "docs/AUTO_UPDATE.md", "README.md"]
KNOW_SKIP = {"docs/CLAUDE_REFERENCE.md"}   # the coders' manual (300 KB): not for the owner's questions
KNOW_CAP = 1_400_000
FILES = ["aether/aether.js", "aether/core.js", "aether/brain.js", "renaissance/ren-live.js", "olympus/truth.js", "nq/nqbars.js"]


def bundle(tmp):
    for rel in FILES:
        src = open(os.path.join(WEB, rel), encoding="utf-8").read()
        src = re.sub(r"""((?:from\s+|import\()\s*['"][^'"?]+)\?v=[^'"]*(['"])""", r"\1\2", src)   # './x.js?v=a1' -> './x.js'
        os.makedirs(os.path.dirname(os.path.join(tmp, rel)), exist_ok=True)
        open(os.path.join(tmp, rel), "w", encoding="utf-8").write(src)
    out = os.path.join(tmp, "bundle.js")
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", os.path.join(tmp, "aether/aether.js"), "--bundle", "--format=esm", "--minify", "--target=es2020",
                    f"--outfile={out}", "--log-level=warning"], check=True, cwd=tmp)
    return open(out, encoding="utf-8").read()


def sections(rel, text, part=6000):
    """split a markdown doc at its headings; long sections in parts"""
    out, head, buf = [], os.path.basename(rel), []
    def flush():
        body = "\n".join(buf).strip()
        for i in range(0, len(body), part):
            out.append({"d": rel, "h": head + (f" (part {i // part + 1})" if len(body) > part else ""), "x": body[i:i + part]})
    for line in text.splitlines():
        m = re.match(r"#{1,4}\s+(.*)", line)
        if m and buf:
            flush(); buf = []
        if m:
            head = m.group(1).strip()[:120]
        else:
            buf.append(line)
    if buf:
        flush()
    return [s for s in out if s["x"].strip()]


def knowledge(root=ROOT, cap=KNOW_CAP):
    """[{d, h, x}] from the repo's public docs, each through the site's privacy masks; a doc that still has a finding is left out"""
    sys.path.insert(0, root)
    from tools import site_privacy as sp
    can = sp.canaries(git=True)
    extra = [v for _, v in can]
    extra += [v.split("@")[0] for v in extra if "@" in v and len(v.split("@")[0]) >= 6]   # an email's user part is also an old GitHub handle
    rest = []
    for base, dirs, files in os.walk(os.path.join(root, "docs")):
        dirs[:] = [d for d in dirs if d not in ("shots", "omega_assets")]
        for f in files:
            if f.endswith(".md"):
                rel = os.path.relpath(os.path.join(base, f), root).replace(os.sep, "/")
                rest.append((os.path.getsize(os.path.join(root, rel)), rel))
    order = [r for r in KNOW_FIRST if os.path.exists(os.path.join(root, r))] + [r for _, r in sorted(rest) if r not in KNOW_FIRST]
    out, total, left_out = [], 0, []
    for rel in order:
        if rel in KNOW_SKIP:
            continue
        text = sp.clean_string(open(os.path.join(root, rel), encoding="utf-8", errors="replace").read(), extra=extra)
        if sp.scan_text(text, rel, can) or sp.private_file(rel, text.encode("utf-8")):
            left_out.append(rel); continue
        if total + len(text) > cap:
            continue
        total += len(text)
        out.extend(sections(rel, text))
    return out, left_out


def snapshot(site):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        p = br.new_page()
        p.goto(site.rstrip("/") + "/renaissance/more.html", wait_until="load", timeout=60000)
        p.wait_for_function("window.REN && window.REN.load", timeout=30000)
        raw = p.evaluate("async () => { const r = await window.REN.load(); r.bars = []; return JSON.stringify(r); }")
        br.close()
    raw = json.loads(raw)
    return {"t": int(time.time()), "raw": raw}


def page(js, snap, know=None):
    html = open(os.path.join(WEB, "aether", "index.html"), encoding="utf-8").read()
    css = open(os.path.join(WEB, "aether", "aether.css"), encoding="utf-8").read()
    names = open(os.path.join(WEB, "renaissance", "names.js"), encoding="utf-8").read()
    data = json.dumps(snap, separators=(",", ":")).replace("<", "\\u003c")
    html = re.sub(r'<link rel="apple-touch-icon"[^>]*>\n?', "", html)
    html = re.sub(r'<link rel="stylesheet" href="aether\.css\?v=[^"]*">', lambda m: f"<style>\n{css}</style>", html)
    html = html.replace('href="../renaissance/home.html"', 'href="https://dcondax1-wq.github.io/renaissance/home.html" target="_blank" rel="noopener"')
    kn = json.dumps(know or [], separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")
    html = re.sub(r'<script src="\.\./renaissance/names\.js[^"]*"></script>',
                  lambda m: f"<script>\n{names}</script>\n<script>window.AETHER_SNAPSHOT = {data};\nwindow.AETHER_KNOW = {kn};</script>", html)
    html = re.sub(r'<script type="module" src="aether\.js\?v=[^"]*"></script>', lambda m: f'<script type="module">\n{js}</script>', html)
    assert "src=\"aether.js" not in html and "aether.css?v" not in html
    # the artifact host wraps the page in its own doctype/head/body: keep only the content, add its title + search line
    head, body = html.split("</head><body>", 1)
    style = head[head.index("<style>"):]
    search = ('<meta name="claude:search" content="AETHER, the assistant for Olympus: a dark voice-assistant screen with silver orbital rings, '
              'a transcript and Listen, Speak and Think controls. Ask about trading bots, accounts, payouts, money and the calendar; Claude answers '
              'anything else. Also called a voice assistant or AI console.">')
    return "<title>AETHER</title>\n" + search + '\n<meta name="claude:viewport-fit-sides" content="cover">\n' + style + "\n" + body.replace("</body></html>", "").rstrip() + "\n"


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    site = sys.argv[sys.argv.index("--site") + 1] if "--site" in sys.argv else "https://dcondax1-wq.github.io"
    tmp = tempfile.mkdtemp(prefix="aether-")
    try:
        js = bundle(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    snap = snapshot(site)
    know, left_out = knowledge()
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "aether.html")
    open(path, "w", encoding="utf-8").write(page(js, snap, know))
    lite = snap["raw"].get("lite") or {}
    print(f"wrote {path} ({os.path.getsize(path) // 1024} KB); snapshot {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(snap['t']))}, "
          f"PC post {'yes' if lite else 'none'}, home {'yes' if snap['raw'].get('home') else 'none'}; docs {len({k['d'] for k in know})} "
          f"({len(know)} sections), left out for privacy {len(left_out)}")


if __name__ == "__main__":
    main()
