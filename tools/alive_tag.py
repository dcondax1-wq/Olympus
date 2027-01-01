"""EVERY PAGE OF HIS MOVES BY ITSELF (owner 2027-01-01: "Nothing really moves unless I make it move ... have like moving parts", "Move every page"):
the pages that stood still and the quiet scene each one got. Writes one line into their <head> (renaissance/alive.js, read its header).

    python3 tools/alive_tag.py --check [DIR]     which pages miss the line or carry an old one (exit 1)
    python3 tools/alive_tag.py --apply [DIR]     writes it (a second run changes nothing); gh_publish.py runs this too, so a page a builder wrote again never loses it

A page not in PAGES either moves by itself already, belongs to another team, or only sends you on. Measured by tests/test_p0101_move_b.cjs --list.
A new page that stands still = one line here: path, scene, tone (the area's colour), or an own colour "#rrggbb"; a third word = data-over / data-mode, see alive.js.
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "tools", "web_public")
V = "1"                                            # the ?v= of a page tagged for the first time; bump_versions.py raises it in the pages, and the newest one in use wins
PAGES = {
    # trading: ice blue (Activity wears the neon look)
    "renaissance/bots.html": ("runway", "ice"), "nq/index.html": ("price", "ice"), "renaissance/activity.html": ("price", "neon"), "nq/alerts.html": ("runway", "ice"),
    "renaissance/mffu.html": ("price", "ice"), "nq/accounts.html": ("price", "ice"), "nq/terminal.html": ("price", "ice"), "nq/trainer.html": ("runway", "ice", 'data-mode="edges"'),
    "nq/brains.html": ("lattice", "ice"), "journal/index.html": ("price", "ice"), "nq/week.html": ("runway", "ice"), "research/foundry/index.html": ("lattice", "ice"),
    "research/litautopsy/index.html": ("price", "ice"), "deepfield/index.html": ("surface", "ice"), "kalshi/index.html": ("runway", "ice"), "kalshilab/index.html": ("motes", "ice"),
    "memelab/index.html": ("motes", "ice"), "pc/index.html": ("arcs", "ice"),
    # data
    "nq/market.html": ("surface", "ice"), "nq/orderflow.html": ("runway", "ice"),
    # JARVIS and the settings
    "renaissance/os/page.html": ("lattice", "cyan"), "videos/index.html": ("motes", "cyan"), "renaissance/night.html": ("sky", "neon"), "settings/index.html": ("arcs", "cyan"),
    "widget/index.html": ("arcs", "cyan"), "renaissance/memory.html": ("lattice", "neon"),
    # money: neon purple
    "renaissance/portfolio.html": ("silk", "neon"), "nq/payouts.html": ("silk", "ice"), "business/plan.html": ("silk", "neon"), "ledger/index.html": ("silk", "neon"), "business/taxes.html": ("silk", "neon"),
    # agency: coral dusk
    "renaissance/agency-all.html": ("routes", "coral"), "agency/index.html": ("routes", "coral"), "agency/leads/top100.html": ("sky", "coral"), "agency/leads/index.html": ("sky", "coral"),
    "agency/audit/index.html": ("surface", "coral"), "agency/call.html": ("silk", "coral"), "agency/offers/close.html": ("routes", "coral"), "agency/factory/index.html": ("routes", "coral"),
    "agency/factory/make.html": ("routes", "coral"), "agency/expert/index.html": ("lattice", "coral"), "agency/ops/index.html": ("routes", "coral"), "agency/portal/desk.html": ("motes", "coral"),
    "agency/reviews/index.html": ("motes", "coral"), "agency/seo/index.html": ("surface", "coral"), "agency/email/index.html": ("motes", "coral"), "agency/social/index.html": ("sky", "coral"), "agency/ads/index.html": ("silk", "coral"),
    # personal: its own teal
    "renaissance/personal.html": ("air", "#3fd6c8", 'data-mode="edges" data-over="#today"'),
    # Home, and the pages behind a page of the map
    "renaissance/home.html": ("air", "neon", 'data-over="#haHero"'), "renaissance/today.html": ("sky", "neon"), "renaissance/hub.html": ("arcs", "neon"), "renaissance/google-setup.html": ("motes", "neon"),
    "renaissance/os/jobs.html": ("motes", "cyan"), "widget/glance.html": ("price", "ice"), "widget/setup.html": ("arcs", "cyan"),
    "business/index.html": ("silk", "neon"), "business/accounts.html": ("price", "neon"), "business/goals.html": ("sky", "neon"), "business/handclose.html": ("runway", "neon"), "business/mffu.html": ("price", "neon"),
    "business/pipeline.html": ("silk", "neon"), "business/schedule.html": ("sky", "dawn"), "business/security.html": ("lattice", "neon"), "business/shadow.html": ("motes", "neon"), "business/truth.html": ("arcs", "neon"),
    "business/week.html": ("runway", "neon"), "business/work.html": ("routes", "neon"), "business/lab.html": ("lattice", "neon"),
    "journal/edge.html": ("surface", "ice"), "nq/bias.html": ("arcs", "ice"), "nq/brain.html": ("lattice", "ice"), "nq/datahealth.html": ("surface", "ice"), "nq/dol.html": ("price", "ice"), "nq/orderflow-live.html": ("runway", "ice"),
    "nq/pair.html": ("arcs", "ice"), "nq/playbook.html": ("routes", "ice"), "nq/pnl.html": ("price", "ice"), "nq/ready.html": ("runway", "ice"), "nq/roi.html": ("silk", "ice"), "nq/share.html": ("motes", "ice"), "nq/story.html": ("lattice", "ice"),
    "nq/strat.html": ("price", "ice"), "nq/strategies.html": ("surface", "ice"), "nq/trading_home.html": ("runway", "ice"), "trading/index.html": ("price", "ice"),
    "agency/offers/index.html": ("silk", "coral"), "agency/leads/audit.html": ("surface", "coral"), "agency/reviews/show.html": ("motes", "coral"),
    # the older rooms, still there behind a link
    "index.html": ("price", "ice"), "gate/index.html": ("motes", "neon"), "hub/index.html": ("arcs", "cyan"), "hub/map.html": ("lattice", "cyan"), "hub/help.html": ("motes", "cyan"), "hub/manual.html": ("routes", "dawn"),
    "hub/setup.html": ("arcs", "cyan"), "hub/steps.html": ("routes", "cyan"), "hub/whatsnew.html": ("sky", "cyan"), "hub/arena.html": ("runway", "ice"), "hub/zeus.html": ("price", "ice"), "board/index.html": ("price", "ice"),
    "warroom/index.html": ("runway", "ice"), "brain/learned.html": ("lattice", "cyan"), "why/index.html": ("price", "ice"), "archive/index.html": ("lattice", "ice"), "apollo/index.html": ("runway", "ice"), "argo/index.html": ("silk", "neon"),
    "clio/index.html": ("lattice", "ice"), "delphi/index.html": ("surface", "ice"), "dionysus/index.html": ("price", "ice"), "epilogue/index.html": ("runway", "ice"), "hera/index.html": ("silk", "neon"), "helios/index.html": ("sky", "dawn"),
    "kratos/index.html": ("price", "ice"), "pnyx/index.html": ("arcs", "ice"), "pinakes/index.html": ("surface", "ice"), "pillars/data.html": ("surface", "ice"), "datacity/map.html": ("lattice", "ice"), "atlascity/index.html": ("motes", "ice"),
    "aegis/index.html": ("arcs", "ice"), "aegis/audit.html": ("lattice", "ice"), "aegis/ops.html": ("runway", "ice"),
}
TAG = re.compile(r'[ \t]*<script\b[^>]*\brenaissance/alive\.js(?:\?v=(\w+))?"[^>]*></script>\n?|[ \t]*<script\b[^>]*src="(?:\.\./|\./)*alive\.js(?:\?v=(\w+))?"[^>]*></script>\n?')
COMMENT = re.compile(r"<!--.*?-->", re.S)


def read(p: str) -> str:
    with open(p, encoding="utf-8", errors="surrogateescape", newline="") as f:
        return f.read()


def version(site: str) -> str:
    n = [int(V)]
    for rel in PAGES:
        try:
            m = TAG.search(read(os.path.join(site, rel)))
        except OSError:
            continue
        v = m and (m.group(1) or m.group(2))
        if v and v.isdigit():
            n.append(int(v))
    return str(max(n))


def line(rel: str, v: str) -> str:
    scene, tone, *front = PAGES[rel]
    over = " " + front[0] if front else ""
    own = f'data-acc="{tone}"' if tone.startswith("#") else f'data-tone="{tone}"'
    return f'<script src="{"../" * rel.count("/")}renaissance/alive.js?v={v}" data-scene="{scene}" {own}{over} defer></script>'


def put(rel: str, html: str, v: str) -> str:
    want = line(rel, v)
    if html.count("alive.js") == 1 and want in html:
        return html
    html = TAG.sub("", html)
    bare = COMMENT.sub(lambda m: " " * len(m.group(0)), html)
    end = re.search(r"</head>", bare, re.I)
    if not end:
        return html
    nl = "\r\n" if "\r\n" in html else "\n"
    return html[:end.start()] + want + nl + html[end.start():]


def main(argv=None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    dirs = [x for x in a if not x.startswith("-")]
    site = dirs[0] if dirs else SITE
    v, bad, done = version(site), [], 0
    for rel in PAGES:
        p = os.path.join(site, rel)
        if not os.path.isfile(p):
            if site == SITE:
                bad.append(rel + " (no such page)")
            continue
        old = read(p)
        new = put(rel, old, v)
        if new == old and "alive.js" in old:
            continue
        if "--apply" in a and new != old:
            with open(p, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
                f.write(new)
            done += 1
        else:
            bad.append(rel)
    if "--apply" in a:
        print(f"[alive] {done} page(s) written, {len(PAGES)} in the list")
    print(f"[alive] {len(bad)} page(s) without their line" + ("".join("\n  " + b for b in bad) if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
