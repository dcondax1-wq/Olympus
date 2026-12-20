"""Build JARVIS Deep for the Claude app (2026-12-20, owner: "Start phase 2 finish Jarvis"; Phase 4 of the JARVIS plan; replaces AETHER).

    python tools/jarvis_deep.py OUT_DIR [--site https://dcondax1-wq.github.io] [--session ID] [--trigger ID] [--offline]

Inside the Claude app an artifact page can ask Claude (`sample`), speak (`tts`), hear (`dictation`) and call the owner's own
connectors (`mcp`) on his own Claude plan, so JARVIS Deep answers big questions with no API bill. That page has no network, so this:
  1. bundles tools/jarvis_deep/deep.js with what it imports from tools/web_public (the live model renaissance/ren-live.js, the
     JARVIS deep brain, and the Phase 2/3 modules jarvis/connect.js + jarvis/fixit.js when they exist) into one module (esbuild via
     npx, ?v= tags stripped; ren-live.js's network refresh loop taken out of the copy);
  2. takes a snapshot of the live Olympus data: the public site's own loader (window.REN.load(): home.json, the PC's signed status
     post, money, decisions, news; NQ bars left out) in Chromium, plus every data-hub JSON the JARVIS modules read (--offline: the
     repo's copies, no PC post);
  3. writes OUT_DIR/jarvis-deep.html (markup + CSS + the bundle inline), OUT_DIR/snapshot.json and OUT_DIR/know.json (the Olympus docs
     through the site's privacy masks, one section per line). The page says how old the snapshot is.
Publish (docs/JARVIS_DEEP.md): Artifact tool, file_path = jarvis-deep.html, files = {snapshot.json, know.json}, url = the JARVIS Deep
artifact, capabilities = sample, tts, dictation, ui, mcp (Claude Code Remote: send_message, fire_trigger). Nothing here touches the bot.
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
SRC = os.path.join(ROOT, "tools", "jarvis_deep")
SITE = "https://dcondax1-wq.github.io"
# where "Send to Claude Code" goes: the lead session the check round fires into, and that check-round task (docs/JARVIS_DEEP.md)
SESSION = "session_0157vZy9yroQd2RyVxNCbDwo"
TRIGGER = "trig_01BmmkvFEQqVcbo8uPVpWVCS"
# the Olympus docs JARVIS can search (most useful first; the rest of docs/*.md smallest first, to the cap)
KNOW_FIRST = ["STATE.md", "STRATEGY.md", "docs/ACCOUNT_RULES.md", "docs/TESTED_AND_REJECTED.md", "docs/OLYMPUS_MAP.md", "docs/WHERE_EVERYTHING_IS.md",
              "docs/DECEMBER_PLAN.md", "docs/MONEY_MACHINE.md", "docs/MONEY_MACHINES.md", "docs/FIRM2_RULES.md", "docs/AGENCY.md", "docs/BUSINESS.md",
              "docs/BOTLIGHT.md", "docs/JARVIS_DEEP.md", "docs/COLD_CALLING_RULES.md", "docs/CONNECT_MONEY.md", "docs/PC_OFF_PLAN.md",
              "docs/AUTO_UPDATE.md", "README.md"]
KNOW_SKIP = {"docs/CLAUDE_REFERENCE.md"}   # the coders' manual (300 KB): not for the owner's questions
KNOW_CAP = 1_400_000
ENTRY = "deep/deep.js"                     # deep.js sits at <web root>/deep/ in the build copy: '../renaissance/x.js' resolves as on the site
OPTIONAL = {"CONNECT": "jarvis/connect.js", "FIXIT": "jarvis/fixit.js"}
IMPORT_RE = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s+)(['"])(\.{1,2}/[^'"]+?)\1""")
REN_LOOP = "  run(); setInterval(() => { if (!document.hidden) run(); }, REFRESH_MS);\n  document.addEventListener('visibilitychange', () => { if (!document.hidden) run(); });\n"


def _strip_v(spec):
    return spec.split("?", 1)[0]


def _copy_tree(tmp, rel, src_text=None, seen=None):
    """copy one module (and what it imports, relative specs only) into tmp, ?v= tags stripped"""
    seen = seen if seen is not None else set()
    if rel in seen:
        return seen
    seen.add(rel)
    text = src_text if src_text is not None else open(os.path.join(WEB, rel), encoding="utf-8").read()
    text = re.sub(r"""((?:from\s*|import\s*\(\s*|import\s+)['"][^'"?]+)\?v=[^'"]*(['"])""", r"\1\2", text)
    if rel == "renaissance/ren-live.js":
        assert REN_LOOP in text, "ren-live.js changed: update REN_LOOP in tools/jarvis_deep.py"
        text = text.replace(REN_LOOP, "  /* JARVIS Deep: no network in the artifact, so no refresh loop */\n")
    out = os.path.join(tmp, rel)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(text)
    for _, spec in IMPORT_RE.findall(text):
        dep = os.path.normpath(os.path.join(os.path.dirname(rel), _strip_v(spec))).replace(os.sep, "/")
        if os.path.isfile(os.path.join(WEB, dep)):
            _copy_tree(tmp, dep, None, seen)
    return seen


def bundle(tmp):
    have = {k: rel for k, rel in OPTIONAL.items() if os.path.isfile(os.path.join(WEB, rel))}
    mods = "".join(f"import * as {k}_ from '../{rel}';\nexport const {k} = {k}_;\n" if k in have else f"export const {k} = {{}};\n" for k, rel in OPTIONAL.items())
    seen = _copy_tree(tmp, "deep/mods.js", mods)
    _copy_tree(tmp, ENTRY, open(os.path.join(SRC, "deep.js"), encoding="utf-8").read(), seen)
    out = os.path.join(tmp, "bundle.js")
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", os.path.join(tmp, ENTRY), "--bundle", "--format=esm", "--minify", "--target=es2020",
                    f"--outfile={out}", "--log-level=warning"], check=True, cwd=tmp)
    return open(out, encoding="utf-8").read(), sorted(have), sorted(seen)


def hub_paths():
    """every JSON file the JARVIS modules read (site paths): all data hubs + the .json names in connect.js / fixit.js"""
    paths = {os.path.relpath(p, WEB).replace(os.sep, "/") for p in glob.glob(os.path.join(WEB, "nq", "hubs", "*.json"))}
    for rel in OPTIONAL.values():
        f = os.path.join(WEB, rel)
        if not os.path.isfile(f):
            continue
        src = open(f, encoding="utf-8").read()
        for lit in re.findall(r"""['"`]([^'"`\s]*?\.json)(?:\?[^'"`]*)?['"`]""", src):
            if "${" in lit or lit.startswith(("http:", "https:")):
                continue
            p = os.path.normpath(os.path.join(os.path.dirname(rel), lit)).replace(os.sep, "/")
            if not p.startswith("..") and os.path.isfile(os.path.join(WEB, p)):
                paths.add(p)
        for pre in re.findall(r"""`([^`$]*?)\$\{[^}]+\}\.json""", src):        # `../nq/hubs/${id}.json`: the whole folder
            d = os.path.normpath(os.path.join(os.path.dirname(rel), pre)).replace(os.sep, "/")
            for p in glob.glob(os.path.join(WEB, d, "*.json")):
                paths.add(os.path.relpath(p, WEB).replace(os.sep, "/"))
    return sorted(p for p in paths if "personal" not in p.lower())   # Personal + Google stay on the phone


def fetch_json(site, rel, timeout=20):
    try:
        with urllib.request.urlopen(f"{site.rstrip('/')}/{rel}?t={int(time.time() // 60)}", timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:  # noqa: BLE001 - the repo copy is the fallback
        try:
            return json.load(open(os.path.join(WEB, rel), encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return None


def snapshot(site, offline=False):
    files = {}
    for rel in hub_paths():
        j = json.load(open(os.path.join(WEB, rel), encoding="utf-8")) if offline else fetch_json(site, rel)
        if j is not None:
            files[rel] = j
    if offline:
        raw = {k: None for k in ("home", "lite", "money", "dec", "news", "off", "board")}
        for k, rel in (("home", "home.json"), ("money", "money/truth.json"), ("dec", "business/decisions.json"), ("news", "nq/news_week.json"),
                       ("off", "pc_off.json"), ("board", "board/board.json")):
            try:
                raw[k] = json.load(open(os.path.join(WEB, rel), encoding="utf-8"))
            except Exception:  # noqa: BLE001
                pass
        raw["bars"] = []
    else:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            p = br.new_page()
            p.goto(site.rstrip("/") + "/renaissance/more.html", wait_until="load", timeout=60000)
            p.wait_for_function("window.REN && window.REN.load", timeout=30000)
            raw = json.loads(p.evaluate("async () => { const r = await window.REN.load(); r.bars = []; return JSON.stringify(r); }"))
            br.close()
    return {"t": int(time.time()), "raw": raw, "files": files}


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
            flush()
            buf = []
        if m:
            head = m.group(1).strip()[:120]
        else:
            buf.append(line)
    if buf:
        flush()
    return [s for s in out if s["x"].strip()]


def knowledge(root=ROOT, cap=KNOW_CAP):
    """[{d, h, x}] from the repo's docs, each through the site's privacy masks; a doc that still has a finding is left out"""
    sys.path.insert(0, root)
    from tools import site_privacy as sp
    can = sp.canaries(git=True)
    extra = [v for _, v in can]
    extra += [v.split("@")[0] for v in extra if "@" in v and len(v.split("@")[0]) >= 6]   # an email's user part is also an old handle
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
            left_out.append(rel)
            continue
        if total + len(text) > cap:
            continue
        total += len(text)
        out.extend(sections(rel, text))
    return out, left_out


def page(js, cfg):
    html = open(os.path.join(SRC, "page.html"), encoding="utf-8").read()
    c = json.dumps(cfg, separators=(",", ":")).replace("<", "\\u003c")
    html = re.sub(r"/\*CFG\*/.*?/\*END CFG\*/", lambda m: c, html, count=1, flags=re.S)
    js = js.replace("</script", "<\\/script")
    assert "<!--BUNDLE-->" in html
    return html.replace("<!--BUNDLE-->", f'<script type="module">\n{js}</script>')


def lines_json(rows):
    """one JSON array, one record per line (the artifact guide's form for data beside a page)"""
    return "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c") for r in rows) + "\n]\n"


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d   # noqa: E731
    out = a[0] if a and not a[0].startswith("--") else "."
    site, offline = opt("--site", SITE), "--offline" in a
    tmp = tempfile.mkdtemp(prefix="jarvis-deep-")
    try:
        js, have, mods = bundle(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    snap = snapshot(site, offline)
    know, left_out = knowledge()
    cfg = {"session": opt("--session", SESSION), "trigger": opt("--trigger", TRIGGER), "built": snap["t"], "site": site}
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "jarvis-deep.html"), "w", encoding="utf-8").write(page(js, cfg))
    open(os.path.join(out, "snapshot.json"), "w", encoding="utf-8").write(json.dumps(snap, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c"))
    open(os.path.join(out, "know.json"), "w", encoding="utf-8").write(lines_json(know))
    size = lambda f: os.path.getsize(os.path.join(out, f)) // 1024   # noqa: E731
    raw = snap["raw"] or {}
    print(f"wrote {out}/jarvis-deep.html ({size('jarvis-deep.html')} KB, modules: {', '.join(have) or 'deep brain only'}), "
          f"snapshot.json ({size('snapshot.json')} KB: {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(snap['t']))}, PC post "
          f"{'yes' if raw.get('lite') else 'none'}, home {'yes' if raw.get('home') else 'none'}, {len(snap['files'])} hub files), "
          f"know.json ({size('know.json')} KB: {len({k['d'] for k in know})} docs, {len(know)} sections; left out for privacy {len(left_out)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
