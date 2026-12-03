"""DASH v6 critic: screenshot every section of the merged preview (nq/v5.html) at 390x844 (DPR 2) and 1440x900.

1. a scratch git worktree (never pushed): origin/dash-frame + every origin/dash-<lane> merged in (a lane that conflicts is skipped and listed)
2. serves its tools/web_public, opens nq/v5.html with fixture.json's home as ../home.json (outside hosts answered empty, like test_dash_frame)
3. per section: first screen + full page at 390, full page at 1440; also every nq/lab-*.html at 390
4. metrics.json: console errors, sideways scroll, words of prose, font sizes, radii, card backgrounds, taps < 44 px, WebGL contexts, lane state

Run: python tools/dash_shots.py --round 1 [--out research/handoff/2026-12-03/dash6/critic] [--no-merge] [--only trade,accounts]
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import re
import subprocess
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {"dash-critic", "dash6-brief", "dash7-critic", "dash7-brief"}

METRICS_JS = r"""(sel) => {
  const root = document.querySelector(sel) || document.body;
  const vis = e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const all = [...root.querySelectorAll('*')].filter(vis);
  const fonts = {}, radii = {}, bgs = {}, fams = {};
  let words = 0, longest = '';
  for (const e of all) {
    const s = getComputedStyle(e);
    const own = [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join(' ').trim();
    if (own) {
      fonts[s.fontSize] = (fonts[s.fontSize] || 0) + 1;
      fams[s.fontFamily.split(',')[0]] = (fams[s.fontFamily.split(',')[0]] || 0) + 1;
      const n = own.split(/\s+/).filter(x => /[a-z]{2,}/i.test(x)).length; words += n;
      if (own.length > longest.length) longest = own;
    }
    if (s.borderRadius !== '0px' && (e.offsetHeight > 60)) radii[s.borderRadius] = (radii[s.borderRadius] || 0) + 1;
    if (e.offsetHeight > 60 && s.backgroundColor !== 'rgba(0, 0, 0, 0)') bgs[s.backgroundColor] = (bgs[s.backgroundColor] || 0) + 1;
  }
  const taps = [...root.querySelectorAll('a,button,[role=button],[role=tab],summary,input,select')].filter(vis)
    .map(e => { const r = e.getBoundingClientRect(); return { t: (e.textContent || e.getAttribute('aria-label') || e.tagName).trim().slice(0, 24), w: Math.round(r.width), h: Math.round(r.height) }; })
    .filter(x => x.w < 44 || x.h < 44);
  const top = o => Object.entries(o).sort((a, b) => b[1] - a[1]).slice(0, 10);
  return { words, longest: longest.slice(0, 160), fonts: top(fonts), families: top(fams), radii: top(radii), bgs: top(bgs),
           smallTaps: taps.length, smallTapEx: taps.slice(0, 8), emoji: (root.innerText.match(/\p{Extended_Pictographic}/gu) || []).length,
           emojiWhere: [...root.querySelectorAll(':scope > *')].map(c => [(c.id || c.className || c.tagName).toString().slice(0, 30), ((c.innerText || '').match(/\p{Extended_Pictographic}/gu) || []).join('')]).filter(x => x[1]),
           dollars: (root.innerText.match(/\$\s?-?\d/g) || []).length, dashes: (root.innerText.match(/—/g) || []).length,
           stale: (root.innerText.match(/STALE/g) || []).length, height: Math.round(root.getBoundingClientRect().height) };
}"""


def sh(args, cwd=ROOT, check=True):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit(f"{' '.join(args)}\n{r.stdout}\n{r.stderr}")
    return r


def build(wt: str, base: str = "origin/dash-frame", pats: str = r"dash-[a-z0-9]+") -> dict:
    """worktree = base + every origin branch matching pats (a regex on the branch name); returns {merged, conflicts, heads}"""
    sh(["git", "fetch", "-q", "origin", "+refs/heads/dash*:refs/remotes/origin/dash*"])
    if base.startswith("origin/"):
        sh(["git", "fetch", "-q", "origin", f"+refs/heads/{base[7:]}:refs/remotes/{base}"], check=False)
    refs = [l.split() for l in sh(["git", "for-each-ref", "--format=%(refname:short) %(objectname:short)", "refs/remotes/origin/"]).stdout.splitlines()]
    lanes = sorted(r[0].split("/", 1)[1] for r in refs if re.fullmatch("origin/(" + pats + ")", r[0])
                   and r[0].split("/", 1)[1] not in SKIP and r[0] != base)
    heads = {r[0].split("/", 1)[1]: r[1] for r in refs if r[0].startswith("origin/dash") or r[0] == base}
    if os.path.isdir(wt):
        sh(["git", "worktree", "remove", "--force", wt], check=False)
    sh(["git", "worktree", "prune"])
    sh(["git", "worktree", "add", "-q", "--force", "-B", "critic-scratch", wt, base])
    sh(["git", "config", "user.email", "critic@local"], cwd=wt)
    sh(["git", "config", "user.name", "critic"], cwd=wt)
    merged, conflicts = [], {}
    for ln in lanes:
        r = sh(["git", "merge", "-q", "--no-edit", "origin/" + ln], cwd=wt, check=False)
        if r.returncode:
            files = sh(["git", "diff", "--name-only", "--diff-filter=U"], cwd=wt, check=False).stdout.split()
            sh(["git", "merge", "--abort"], cwd=wt, check=False)
            conflicts[ln] = files
            # a conflict on the lane's own lab/test files (the lead's version bumps): the lane's side wins
            if sh(["git", "merge", "-q", "--no-edit", "-X", "theirs", "origin/" + ln], cwd=wt, check=False).returncode == 0:
                merged.append(ln + " (theirs)")
            else:
                sh(["git", "merge", "--abort"], cwd=wt, check=False)
        else:
            merged.append(ln)
    return {"merged": merged, "conflicts": conflicts, "heads": heads}


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def handle(self):
        try:
            super().handle()
        except (BrokenPipeError, ConnectionResetError):
            pass


def snap(pg, path: str, full: bool = False) -> None:
    """a screenshot that never kills the round: full pages clipped at 3000 css px"""
    try:
        if full:
            h = min(3000, pg.evaluate("document.documentElement.scrollHeight"))
            pg.screenshot(path=path, clip={"x": 0, "y": 0, "width": pg.viewport_size["width"], "height": h}, full_page=True)
        else:
            pg.screenshot(path=path)
    except Exception as e:   # noqa: BLE001
        print("shot failed", os.path.basename(path), str(e)[:80])


def shots(web: str, out: str, only: list[str] | None, live: str = "") -> dict:
    from playwright.sync_api import sync_playwright
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=web or "."))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = live.rsplit("/nq/", 1)[0] if live else f"http://127.0.0.1:{srv.server_address[1]}"
    home = None if live else json.load(open(os.path.join(web, "nq", "fixture.json"), encoding="utf-8"))["home"]
    M: dict = {"pages": {}, "labs": {}}
    os.makedirs(out, exist_ok=True)
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
            for w, h, dpr in ((390, 844, 2), (1440, 900, 1)):
                ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=dpr, is_mobile=w < 800, has_touch=w < 800)
                pg = ctx.new_page()
                errs: list[str] = []
                pg.on("console", lambda m: errs.append(m.text[:160]) if m.type == "error" else None)
                pg.on("pageerror", lambda e: errs.append("page: " + str(e)[:160]))
                if not live:   # local: the real-shape fixture as ../home.json, outside hosts answered empty
                    pg.route("**/*", lambda r: r.fulfill(status=200, body="", content_type="text/plain") if not r.request.url.startswith(base)
                             else (r.fulfill(status=200, body=json.dumps(home), content_type="application/json") if r.request.url.split("?")[0].endswith("/home.json") else r.continue_()))
                pg.add_init_script("(() => { const o = HTMLCanvasElement.prototype.getContext; window.__gl = 0; HTMLCanvasElement.prototype.getContext = function (t, ...a) { if (/webgl/.test(t)) window.__gl++; return o.call(this, t, ...a); }; })()")
                pg.goto(live or base + "/nq/v5.html", wait_until="load", timeout=60000)
                try:
                    pg.wait_for_function("window.NQF", timeout=30000)
                except Exception:   # noqa: BLE001
                    pass
                pg.wait_for_timeout(3500)
                tabs = pg.evaluate("window.NQF ? NQF.TABS.map(t => t[0]) : []")
                M["tabs"] = tabs
                M[f"dock{w}"] = pg.evaluate("[...document.querySelectorAll('[data-tab]')].filter(e => e.getBoundingClientRect().width > 0).map(e => e.textContent.trim())")
                for i, t in enumerate(tabs):
                    if only and t not in only:
                        continue
                    errs.clear()
                    pg.evaluate(f"NQF.show('{t}')")
                    pg.evaluate("window.scrollTo(0, 0)")
                    for sl in pg.evaluate(f"[...document.querySelectorAll('[data-nqf-panel=\"{t}\"] [data-nqx]')].map(s => s.id)"):
                        pg.evaluate(f"document.getElementById('{sl}').scrollIntoView()")
                        try:
                            pg.wait_for_function(f"(() => {{ const s = document.getElementById('{sl}'); return s.hasAttribute('data-nqx-on') || s.classList.contains('nqx-coming'); }})()", timeout=15000)
                        except Exception:   # noqa: BLE001
                            pass
                    pg.evaluate("window.scrollTo(0, 0)")
                    pg.wait_for_timeout(2500)
                    tag = f"{i + 1:02d}-{t}"
                    if i == 0:   # the page top (screen 1 / Command) once per width
                        snap(pg, os.path.join(out, f"00-command-{w}-screen.png"))
                    if w == 390:   # the section's own first screen: its panel scrolled under the top bar
                        pg.evaluate(f"(() => {{ const p = document.querySelector('[data-nqf-panel=\"{t}\"]'); const top = document.getElementById('nqfTop'); window.scrollTo(0, p.getBoundingClientRect().top + scrollY - (top ? top.offsetHeight : 0) - 8); }})()")
                        pg.wait_for_timeout(900)
                        snap(pg, os.path.join(out, f"{tag}-390-screen.png"))
                        try:
                            pg.locator(f'[data-nqf-panel="{t}"]').screenshot(path=os.path.join(out, f"{tag}-390-panel.png"))
                        except Exception:   # noqa: BLE001
                            pass
                        pg.evaluate("window.scrollTo(0, 0)")
                    snap(pg, os.path.join(out, f"{tag}-{w}-full.png"), True)
                    m = pg.evaluate(METRICS_JS, f'[data-nqf-panel="{t}"]')
                    m["slots"] = pg.evaluate(f"[...document.querySelectorAll('[data-nqf-panel=\"{t}\"] [data-nqx]')].map(s => s.id + ':' + (s.classList.contains('nqx-coming') ? 'coming' : s.hasAttribute('data-nqx-on') ? 'on' : 'stuck'))")
                    m["sideways"] = pg.evaluate("document.documentElement.scrollWidth") > w
                    m["gl"] = pg.evaluate("window.__gl")
                    m["errors"] = list(errs)
                    M["pages"][f"{t}@{w}"] = m
                ctx.close()
            labs = [] if live else sorted(f for f in os.listdir(os.path.join(web, "nq")) if f.startswith("lab-") and f.endswith(".html"))
            for f in labs:
                ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
                pg = ctx.new_page()
                errs = []
                pg.on("console", lambda m: errs.append(m.text[:160]) if m.type == "error" else None)
                pg.on("pageerror", lambda e: errs.append("page: " + str(e)[:160]))
                pg.route("**/*", lambda r: r.fulfill(status=200, body="", content_type="text/plain") if not r.request.url.startswith(base) else r.continue_())
                try:
                    pg.goto(base + "/nq/" + f, wait_until="load", timeout=30000)
                    pg.wait_for_timeout(3000)
                    snap(pg, os.path.join(out, f"lab-{f[4:-5]}-390.png"), True)
                    M["labs"][f] = {"errors": errs[:6], **pg.evaluate(METRICS_JS, "body")}
                except Exception as e:   # noqa: BLE001
                    M["labs"][f] = {"fail": str(e)[:200]}
                ctx.close()
            b.close()
    finally:
        srv.shutdown()
    return M


def compact(out: str) -> None:
    """keep the repo light: tall shots cut at 6000 px, 256-colour PNG"""
    from PIL import Image
    for f in os.listdir(out):
        if f.endswith(".png"):
            p = os.path.join(out, f)
            im = Image.open(p).convert("RGB")
            if im.size[1] > 6000:
                im = im.crop((0, 0, im.size[0], 6000))
            im.quantize(256, method=Image.Quantize.MEDIANCUT).save(p, optimize=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--out", default=os.path.join(ROOT, "research", "handoff", "2026-12-03", "dash6", "critic"))
    ap.add_argument("--wt", default=os.environ.get("CRITIC_WT", os.path.join(os.path.dirname(ROOT), "critic-scratch")))
    ap.add_argument("--no-merge", action="store_true", help="reuse the worktree as it is")
    ap.add_argument("--only", default="")
    ap.add_argument("--base", default="origin/dash-frame", help="tree to merge lanes into (v7: origin/pc)")
    ap.add_argument("--lanes", default=r"dash-[a-z0-9]+", help="regex of lane branch names (v7: dash7-[a-z0-9]+|dash-worlds|dash-core|dash-features)")
    ap.add_argument("--live", default="", help="shoot this published URL (real data) instead of a local merge")
    a = ap.parse_args()
    out = os.path.join(a.out, f"round{a.round}")
    info = {"live": a.live} if a.live else ({} if a.no_merge else build(a.wt, a.base, a.lanes))
    m = shots("" if a.live else os.path.join(a.wt, "tools", "web_public"), out, [x for x in a.only.split(",") if x] or None, a.live)
    m["build"] = info
    compact(out)
    with open(os.path.join(out, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(m, f, indent=1)
    print(json.dumps({"merged": info.get("merged"), "conflicts": info.get("conflicts"), "tabs": m.get("tabs"),
                      "errors": {k: len(v["errors"]) for k, v in m["pages"].items()}}, indent=1))


if __name__ == "__main__":
    sys.exit(main())
