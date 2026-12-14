"""Knowledge Universe data (day-kgraph 2026-12-14, Data Port Infinity dp-graph 2026-12-14; owner: "a knowledge graph like my
picture, to the tee"): the ZEUS Brain vault (vault/ZEUS Brain/, built by tools/obsidian_brain.py, already privacy-scrubbed) as one
small file the phone page draws without doing any layout work: tools/web_public/renaissance/kgraph.json -> renaissance/graph.html
(graph.js, WebGL through three r160). ORACLE (dp/oracle.html) embeds the same page and names notes by their nid.

    python tools/kgraph_build.py              write kgraph.json. Notes already in the last kgraph.json KEEP their places (looked up by
                                              nid); only new notes are placed, next to their linked notes (about 2 s)
    python tools/kgraph_build.py --relayout   a fresh full layout (about 60 s; also when LAYOUT_VERSION changes)
    python tools/kgraph_build.py --check      exit 1 when kgraph.json is not what the vault gives (stale), 0 when in step

What is in it (every node is a real note, every edge a real [[wikilink]]; nothing invented). The format is documented for the
page in graph.js's header too:
    cols  the row fields, in order: name, title, g, deg, x, y, summary, date, nid, c
    n     one row per note: [name, title ("" = same as name), group, degree, x, y, summary, date ("" = none), nid, cluster (-1 = none)]
          name = the note's file name, title = its heading where the file name is a slug, summary = its first callout / paragraph
          (1-2 lines, links and markdown removed), date = the note's own date (trades, days, weeks, months, research, decisions),
          nid = a stable id: the slug of the note's vault path ("trades/trade-2026-01-02-0200-atlas-short", "zeus-home")
    e     the links, deduplicated and undirected, flat: [a0, b0, a1, b1, ...] (node indexes)
    g     the groups (vault folders; the ZEUS *.md files are "Hubs"): [key, label, count];  gdir: each group's vault folder
    c     the clusters (a seeded Louvain pass over the links, index hubs left out; 4+ notes): [label, top note, count, cx, cy, r]
          label = the cluster's most-linked note, (cx, cy) = the members' centre, r = the radius holding 80 % of them
    layout the layout version the positions came from; src = a hash of the vault's notes + this version (--check compares it)
The layout: a seeded ForceAtlas2-style run (numpy only, rounded to integers) with the home index note pinned at the centre, so its
links fan out as the starburst of the reference picture; the other index notes sit in the core, the trades in small clusters round
their day / week, research round its family.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAULT = os.path.join(ROOT, "vault", "ZEUS Brain")
OUT = os.path.join(ROOT, "tools", "web_public", "renaissance", "kgraph.json")
LAYOUT_VERSION = "kg-10"         # bump when the layout or the row format changes: --check says stale, the next build relays
SEED = 1214

# the sidebar's groups, in its order: (key, label, vault folder or None for the ZEUS *.md hubs at the top)
GROUPS = [("hub", "Hubs", None), ("strategy", "Strategies", "Strategies"), ("account", "Accounts", "Accounts"),
          ("lesson", "Lessons", "Lessons"), ("rule", "Rules", "Rules"), ("decide", "Decisions", "Decide"),
          ("family", "Research families", "Families"), ("research", "Research", "Research"), ("news", "News", "News"),
          ("month", "Months", "Months"), ("week", "Weeks", "Weeks"), ("day", "Days", "Days"), ("trade", "Trades", "Trades"),
          ("app", "Apps", "Apps")]
FOLDER_GROUP = {f: i for i, (_k, _l, f) in enumerate(GROUPS) if f}
HEADING_TITLE = {"research", "decide", "trade", "rule"}     # file names that are slugs / codes: show the note's own heading

LINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\\?\|([^\]]*))?\]\]")
FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)


# ------------------------------------------------------------------------------------------------ reading the vault
def notes_on_disk(vault=VAULT):
    """[(stem, group index, path)] sorted by path (deterministic)"""
    out = []
    for dp, dns, fns in os.walk(vault):
        dns[:] = sorted(d for d in dns if not d.startswith("."))
        rel = os.path.relpath(dp, vault)
        top = "" if rel == "." else rel.split(os.sep)[0]
        for fn in sorted(fns):
            if not fn.endswith(".md"):
                continue
            g = 0 if top == "" else FOLDER_GROUP.get(top)
            if g is None:
                continue
            out.append((fn[:-3], g, os.path.join(dp, fn)))
    out.sort(key=lambda r: os.path.relpath(r[2], vault).replace(os.sep, "/"))
    return out


def plain(s: str) -> str:
    """markdown -> plain words: [[a|b]] -> b, [[a]] -> a, **x** / `x` / _x_ -> x, no callout marks"""
    s = LINK.sub(lambda m: (m.group(2) or m.group(1)).strip(), s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"^>\s*(\[![\w-]+\][-+]?\s*)?", "", s)
    s = re.sub(r"\*\*|__|`", "", s)
    s = re.sub(r"(?<!\w)_(.+?)_(?!\w)", r"\1", s)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\s+", " ", s).strip()


def clip(s: str, n: int) -> str:
    if len(s) <= n:
        return s
    cut = s[:n - 1]
    sp = cut.rfind(" ")
    return (cut[:sp] if sp > n * 0.6 else cut).rstrip(" ,;:·-") + "…"


def summary_of(body: str) -> str:
    """the note's first callout (its header words + the next line), else its first paragraph, else what its first table lists"""
    lines = body.split("\n")
    for i, ln in enumerate(lines):
        if ln.startswith("> [!"):
            head = plain(ln)
            nxt = []
            for ln2 in lines[i + 1:i + 3]:
                if not ln2.startswith(">"):
                    break
                t = plain(ln2)
                if t and not t.startswith("|"):
                    nxt.append(t)
            text = head
            if nxt and (len(head) < 70 or not head):
                text = (head + " · " if head else "") + nxt[0]
            elif not head and nxt:
                text = nxt[0]
            if text:
                return clip(text, 190)
        if ln.startswith("# ") or not ln.strip() or ln.startswith("[[") and ln.count("[[") >= 2 and len(plain(ln)) < 90:
            continue
        if ln.startswith("#") or ln.startswith("|"):
            break
        t = plain(ln)
        if t and not t.startswith("Back to") and len(t) > 12:
            return clip(t, 190)
    rows = [ln for ln in lines if ln.startswith("|") and not re.match(r"^\|[\s|:-]+\|$", ln)]
    if len(rows) > 1:
        firsts = [plain(r.strip("|").split("|")[0].replace("\\", "")) for r in rows[1:]]
        firsts = [f for f in firsts if f]
        head = next((plain(ln[3:]) for ln in lines if ln.startswith("## ")), "")
        lead = f"{len(firsts)} rows" + (f" ({head})" if head else "")
        return clip(lead + ": " + ", ".join(firsts[:5]) + ("…" if len(firsts) > 5 else ""), 190)
    return ""


def read_notes(vault=VAULT):
    """-> nodes [{id, title, g, summary, date, nid}], edges [(a, b)] (a < b, node indexes), src hash"""
    files = notes_on_disk(vault)
    index = {stem: i for i, (stem, _g, _p) in enumerate(files)}
    h = hashlib.sha1(LAYOUT_VERSION.encode())
    nodes, edges = [], set()
    for i, (stem, g, path) in enumerate(files):
        with open(path, encoding="utf-8") as fh:
            text = fh.read().replace("\r\n", "\n")
        h.update(os.path.relpath(path, vault).replace(os.sep, "/").encode("utf-8") + b"\0" + text.encode("utf-8") + b"\0")
        fm = FRONT.match(text)
        front, body = (fm.group(1), text[fm.end():]) if fm else ("", text)
        date = ""
        m = re.search(r'^(?:date|added):\s*"?(\d{4}-\d{2}-\d{2})', front, re.M)
        if m:
            date = m.group(1)
        else:
            m = re.search(r"(\d{4}-\d{2}-\d{2})", stem)
            if m:
                date = m.group(1)
            elif GROUPS[g][0] == "week":
                m = re.search(r"\((\d{4}-\d{2}-\d{2}) to (\d{4}-\d{2}-\d{2})\)", body)
                date = m.group(2) if m else ""
            elif GROUPS[g][0] == "month":
                m = re.search(r"(\d{4}-\d{2})", stem)
                date = (m.group(1) + "-01") if m else ""
        h1 = next((plain(ln[2:]) for ln in body.split("\n") if ln.startswith("# ")), "")
        title = h1 if (GROUPS[g][0] in HEADING_TITLE and h1) else stem
        if GROUPS[g][0] == "trade" and h1:
            title = h1.replace(" ET", "")
        title = clip(title, 80)
        rel = os.path.relpath(path, vault).replace(os.sep, "/")[:-3]
        nodes.append({"id": stem, "title": title if title != stem else "", "g": g, "summary": summary_of(body), "date": date,
                      "nid": "/".join(slug(part) for part in rel.split("/"))})
        for lm in LINK.finditer(body):
            tgt = lm.group(1).strip().replace("\\", "").split("/")[-1]
            if tgt.endswith(".md"):
                tgt = tgt[:-3]
            j = index.get(tgt)
            if j is not None and j != i:
                edges.add((min(i, j), max(i, j)))
    seen = {}
    for nd in nodes:                                                # a stable id per note; a clash (never seen so far) gets -2, -3
        k = nd["nid"]
        seen[k] = seen.get(k, 0) + 1
        if seen[k] > 1:
            nd["nid"] = f"{k}-{seen[k]}"
    return nodes, sorted(edges), h.hexdigest()[:16]


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "note"


# ------------------------------------------------------------------------------------------------ the layout (numpy, seeded)
P = {"mass_exp": 0.6, "kr": 4.0, "kg": 0.9, "iters": 700, "hub_pull": 8.0, "gap": 6.0, "gap_deg": 1.5, "stretch": 1.12,
     "sat_deg": 12, "sat_mass": 0.35, "sat_gap": 3.0, "home_w": 0.03, "linlog": 0.0}   # satellites (< 12 links): light, so they sit tight round their hub and the hub-to-hub web shows
TX = 0.3            # a trade's pull to its bot / lesson / account / news (x the base below): weak, so it stays in its week's cluster
PAIR = {("day", "trade"): 0.1, ("trade", "week"): 0.5, ("strategy", "trade"): 0.018 * TX, ("lesson", "trade"): 0.012 * TX,
        ("account", "trade"): 0.01 * TX, ("news", "trade"): 0.02 * TX, ("day", "week"): 0.5, ("day", "day"): 0.25, ("day", "month"): 0.35,
        ("month", "week"): 0.6, ("week", "week"): 0.5, ("month", "month"): 0.5, ("family", "research"): 0.6,
        ("research", "research"): 0.08, ("day", "research"): 0.05, ("research", "week"): 0.05, ("research", "strategy"): 0.08,
        ("decide", "strategy"): 0.5, ("account", "decide"): 0.4, ("day", "news"): 0.06, ("news", "week"): 0.06,
        ("day", "lesson"): 0.03, ("lesson", "week"): 0.03, ("day", "strategy"): 0.03, ("strategy", "week"): 0.03,
        ("account", "month"): 0.05, ("lesson", "month"): 0.05, ("month", "strategy"): 0.05, ("lesson", "news"): 0.1,
        ("decide", "research"): 0.3, ("decide", "week"): 0.08, ("app", "app"): 1.0}


def pair_weight(ga: str, gb: str, hub_deg: int = 0) -> float:
    """how hard a link pulls in the LAYOUT (every link is still drawn): structure strong, the ZEUS hub crumbs weak (the bigger
    the hub, the weaker each of its links, so a small hub such as ZEUS Apps keeps its notes close)"""
    a, b = sorted((ga, gb))
    if "hub" in (a, b):
        return min(0.4, max(0.003, P["hub_pull"] / max(hub_deg, 1)))
    return PAIR.get((a, b), 0.3)


def layout(nodes, edges):
    import numpy as np
    iters = int(P["iters"])
    n = len(nodes)
    rng = np.random.default_rng(SEED)
    gk = [GROUPS[nd["g"]][0] for nd in nodes]
    ea = np.array([a for a, _ in edges], dtype=np.int64)
    eb = np.array([b for _, b in edges], dtype=np.int64)
    deg = np.bincount(np.concatenate([ea, eb]), minlength=n).astype(np.float64)
    hubs = [i for i in range(n) if gk[i] == "hub"]
    home = max(hubs, key=lambda i: (deg[i], -i)) if hubs else int(np.argmax(deg))   # the index of indexes: the centre of the picture
    w = np.array([pair_weight(gk[a], gk[b], int(deg[a] if gk[a] == "hub" else deg[b])) for a, b in edges], dtype=np.float64)
    w[(ea == home) | (eb == home)] = P["home_w"]                    # every note's link to the home index pulls a little: one ball round it
    sat = (deg < P["sat_deg"]) & np.array([k != "hub" for k in gk])
    gmass = (deg + 1.0) ** P["mass_exp"]
    mass = gmass * np.where(sat, P["sat_mass"], 1.0)
    ang0 = np.array([nd["g"] for nd in nodes], dtype=np.float64) / len(GROUPS) * 2 * np.pi
    r0 = 400 * np.sqrt(rng.random(n))
    pos = np.stack([r0 * np.cos(ang0 + rng.random(n) * 0.8), r0 * np.sin(ang0 + rng.random(n) * 0.8)], axis=1)
    pos[home] = 0.0
    kr, kg = P["kr"], P["kg"]
    M = kr * np.outer(mass, mass)
    np.fill_diagonal(M, 0.0)
    speed = 1.0
    prev = np.zeros_like(pos)
    linlog = P["linlog"] > 0

    def spring(v):
        return np.stack([np.bincount(ea, v[:, 0], n) - np.bincount(eb, v[:, 0], n),
                         np.bincount(ea, v[:, 1], n) - np.bincount(eb, v[:, 1], n)], axis=1)

    for it in range(iters):
        sq = (pos ** 2).sum(1)
        d2 = sq[:, None] + sq[None, :] - 2.0 * (pos @ pos.T)
        np.maximum(d2, 0.0, out=d2)
        d2 += 1.0
        rep = M / d2
        f = pos * rep.sum(1)[:, None] - rep @ pos
        dv = pos[eb] - pos[ea]
        if linlog:
            dl = np.sqrt((dv ** 2).sum(1)) + 1e-6
            dv = dv * (np.log1p(dl / P["linlog"]) * P["linlog"] / dl)[:, None]
        f += spring(dv * w[:, None])
        f -= kg * 0.01 * gmass[:, None] * pos
        sw = np.sqrt(((f - prev) ** 2).sum(1))
        swing = (mass * sw).sum()
        trac = (mass * np.sqrt(((f + prev) ** 2).sum(1))).sum() / 2
        target = 0.6 * trac / max(swing, 1e-9)
        speed = speed + min(target - speed, 0.5 * speed)
        local = speed / (1.0 + speed * np.sqrt(mass * sw))
        step = f * local[:, None]
        mx = np.sqrt((step ** 2).sum(1))
        cap = 30.0 * (1.0 - it / iters) + 2.0
        step *= np.minimum(1.0, cap / np.maximum(mx, 1e-9))[:, None]
        step[home] = 0.0                                             # the home index stays at the centre
        pos += step
        prev = f
    pos -= pos[home]
    _ev, vec = np.linalg.eigh(np.cov(pos.T))
    pos = pos @ vec[:, ::-1]
    pos *= np.where(np.abs(pos).max(0) == pos.max(0), 1.0, -1.0)
    pos *= np.array([P["stretch"], 1.0 / P["stretch"]])
    r = np.sqrt((pos ** 2).sum(1))
    pos *= 1000.0 / max(np.percentile(r, 99.5), 1e-9)
    sx, sy = np.percentile(np.abs(pos[:, 0]), 97), np.percentile(np.abs(pos[:, 1]), 97)
    q = np.sqrt((pos[:, 0] / sx) ** 2 + (pos[:, 1] / sy) ** 2)
    far = q > 1.0
    pos[far] *= ((1.0 + 0.3 * (q[far] - 1.0)) / q[far])[:, None]
    rad = np.where(sat, P["sat_gap"], P["gap"]) + P["gap_deg"] * np.sqrt(deg)
    need = rad[:, None] + rad[None, :]
    for _ in range(30):
        d = pos[:, None, :] - pos[None, :, :]
        dist = np.sqrt((d ** 2).sum(-1)) + 1e-6
        over = np.clip(need - dist, 0, None)
        np.fill_diagonal(over, 0.0)
        if not over.any():
            break
        pos += 0.5 * ((over / dist)[:, :, None] * d).sum(1) / np.maximum(1, (over > 0).sum(1))[:, None]
    return [(int(round(x)), int(round(y))) for x, y in pos]


def _frac(key: str) -> float:
    """a stable number in [0, 1) from a string (the placement's angle for a new note: same note, same spot, every build)"""
    return int(hashlib.sha1(key.encode("utf-8")).hexdigest()[:8], 16) / 2 ** 32


def place_new(nodes, edges, prev):
    """Stable positions: a note already in the last kgraph.json keeps its (x, y) exactly; a new note goes to the weighted centre of
    its already placed linked notes (the layout's own link weights: a trade lands by its week and day), a short seeded step off it,
    then is pushed clear of the dots round it. A new note with no placed link at all waits for one; any left go to the rim.
    prev = {nid: (x, y)} -> [(x, y)] for every node"""
    import numpy as np
    n = len(nodes)
    gk = [GROUPS[nd["g"]][0] for nd in nodes]
    deg = [0] * n
    nb = [[] for _ in range(n)]
    for a, b in edges:
        deg[a] += 1
        deg[b] += 1
        nb[a].append(b)
        nb[b].append(a)
    hubs = [i for i in range(n) if gk[i] == "hub"]
    home = max(hubs, key=lambda i: (deg[i], -i)) if hubs else -1
    pos = np.zeros((n, 2))
    fixed = np.zeros(n, dtype=bool)
    for i, nd in enumerate(nodes):
        if nd["nid"] in prev:
            pos[i] = prev[nd["nid"]]
            fixed[i] = True
    placed = fixed.copy()
    todo = [i for i in range(n) if not placed[i]]
    while todo:
        ready = []
        for i in todo:
            ws = [(P["home_w"] if j == home else pair_weight(gk[i], gk[j], deg[j] if gk[j] == "hub" else deg[i]), j) for j in nb[i] if placed[j]]
            if ws:
                ready.append((i, ws))
        if not ready:
            r = float(np.percentile(np.sqrt((pos[placed] ** 2).sum(1)), 97)) if placed.any() else 900.0
            for i in todo:
                t = 2 * np.pi * _frac(nodes[i]["nid"])
                pos[i] = (r * np.cos(t), r * np.sin(t))
                placed[i] = True
            break
        for i, ws in ready:
            tw = sum(w for w, _j in ws)
            c = sum(w * pos[j] for w, j in ws) / tw
            t = 2 * np.pi * _frac(nodes[i]["nid"])
            rr = 10.0 + 3.0 * np.sqrt(deg[i])
            pos[i] = c + rr * np.array([np.cos(t), np.sin(t)])
        for i, _ws in ready:
            placed[i] = True
        todo = [i for i in todo if not placed[i]]
    move = ~fixed
    if move.any():
        sat = np.array([deg[i] < P["sat_deg"] and gk[i] != "hub" for i in range(n)])
        rad = np.where(sat, P["sat_gap"], P["gap"]) + P["gap_deg"] * np.sqrt(np.array(deg, dtype=float))
        mv = np.where(move)[0]
        for _ in range(20):
            d = pos[mv][:, None, :] - pos[None, :, :]
            dist = np.sqrt((d ** 2).sum(-1)) + 1e-6
            over = np.clip(rad[mv][:, None] + rad[None, :] - dist, 0, None)
            over[np.arange(len(mv)), mv] = 0.0
            if not over.any():
                break
            pos[mv] += 0.6 * ((over / dist)[:, :, None] * d).sum(1) / np.maximum(1, (over > 0).sum(1))[:, None]
    return [(int(round(x)), int(round(y))) for x, y in pos]


def louvain(n, edges, weights, skip=(), res=1.0):
    """communities, deterministic (node order = index order, ties -> the lowest community): -> community per node (-1 = skipped)"""
    skip = set(skip)
    keep = [i for i in range(n) if i not in skip]
    idx = {v: k for k, v in enumerate(keep)}
    adj = [dict() for _ in keep]
    for (a, b), w in zip(edges, weights):
        if a in skip or b in skip or w <= 0:
            continue
        a, b = idx[a], idx[b]
        adj[a][b] = adj[a].get(b, 0.0) + w
        adj[b][a] = adj[b].get(a, 0.0) + w
    member = list(range(len(keep)))
    while True:
        N = len(adj)
        k = [sum(d.values()) for d in adj]
        m2 = sum(k) or 1.0
        comm = list(range(N))
        tot = k[:]
        moved, improved = False, True
        while improved:
            improved = False
            for i in range(N):
                ci = comm[i]
                links = {}
                for j, w in adj[i].items():
                    if j != i:
                        links[comm[j]] = links.get(comm[j], 0.0) + w
                tot[ci] -= k[i]
                best, gain = ci, links.get(ci, 0.0) - res * tot[ci] * k[i] / m2
                for c in sorted(links):
                    g = links[c] - res * tot[c] * k[i] / m2
                    if g > gain + 1e-12:
                        best, gain = c, g
                tot[best] += k[i]
                if best != ci:
                    comm[i] = best
                    improved = moved = True
        if not moved:
            break
        ids = {c: t for t, c in enumerate(sorted(set(comm)))}
        new = [dict() for _ in ids]
        for i in range(N):
            for j, w in adj[i].items():
                x, y = ids[comm[i]], ids[comm[j]]
                new[x][y] = new[x].get(y, 0.0) + w
        member = [ids[comm[m]] for m in member]
        adj = new
    out = [-1] * n
    for v, m in zip(keep, member):
        out[v] = m
    return out


CLUSTER_MIN = 4


def clusters(nodes, edges, pos):
    """-> per-node cluster index (-1 = none: index hubs and groups of < 4), rows [label, top note, count, cx, cy, r] (biggest first)"""
    n = len(nodes)
    gk = [GROUPS[nd["g"]][0] for nd in nodes]
    deg = rows_of(nodes, edges)
    w = [pair_weight(gk[a], gk[b], deg[a] if gk[a] == "hub" else deg[b]) for a, b in edges]
    comm = louvain(n, edges, w, [i for i in range(n) if gk[i] == "hub"])
    members = {}
    for i, c in enumerate(comm):
        if c >= 0:
            members.setdefault(c, []).append(i)
    groups = sorted((m for m in members.values() if len(m) >= CLUSTER_MIN), key=lambda m: (-len(m), m[0]))
    out, rows = [-1] * n, []
    for k, m in enumerate(groups):
        top = max(m, key=lambda i: (deg[i], -i))
        xs, ys = [pos[i][0] for i in m], [pos[i][1] for i in m]
        cx, cy = sum(xs) / len(m), sum(ys) / len(m)
        ds = sorted(((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 for x, y in zip(xs, ys))
        for i in m:
            out[i] = k
        rows.append([nodes[top]["title"] or nodes[top]["id"], top, len(m), int(round(cx)), int(round(cy)), int(round(ds[int(0.8 * (len(ds) - 1))]))])
    return out, rows


# ------------------------------------------------------------------------------------------------ the file
def rows_of(nodes, edges):
    deg = [0] * len(nodes)
    for a, b in edges:
        deg[a] += 1
        deg[b] += 1
    return deg


def asof(vault=VAULT):
    try:
        with open(os.path.join(vault, "ZEUS Home.md"), encoding="utf-8") as fh:
            m = re.search(r"Data up to (\d{4}-\d{2}-\d{2})", fh.read())
        return m.group(1) if m else ""
    except OSError:
        return ""


def public_only(nodes, edges, hide=None):
    """The public form, made here (not by ship's hidden-bot pass, which drops a row's id / title strings and so shifts the
    row's fields: the live graph did not load, 2026-12-14). engine/hidden_bots.scrub_public (what ship and every publisher
    use) is the judge, note by note: a note whose own name it would drop is left out with its links; its title / summary /
    date are taken as it cleans them. -> nodes, edges (re-indexed), the kept indexes"""
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from engine import hidden_bots as HB
    hide = HB.hidden() if hide is None else tuple(hide)
    if not hide:
        return nodes, edges, list(range(len(nodes)))
    keep, out = [], []
    for i, nd in enumerate(nodes):
        row = [nd["id"], nd["title"], nd["summary"], nd["date"]]
        pub = HB.scrub_public(row, hide)
        if len(pub) != len(row) or pub[0] != row[0]:
            continue
        keep.append(i)
        out.append(dict(nd, title=pub[1], summary=pub[2], date=pub[3]))
    new_ix = {old: k for k, old in enumerate(keep)}
    return out, [(new_ix[a], new_ix[b]) for a, b in edges if a in new_ix and b in new_ix], keep


COLS = ["name", "title", "g", "deg", "x", "y", "summary", "date", "nid", "c"]


def previous(out=OUT):
    """{nid: (x, y)} from the last kgraph.json when its layout is this version (else {}: a full layout runs)"""
    try:
        with open(out, encoding="utf-8") as fh:
            old = json.load(fh)
    except (OSError, ValueError):
        return {}
    if old.get("layout") != LAYOUT_VERSION or old.get("cols") != COLS:
        return {}
    return {r[8]: (r[4], r[5]) for r in old.get("n", []) if len(r) >= 9}


def build(vault=VAULT, with_layout=True, hide=None, relayout=False, out=OUT):
    nodes, edges, src = read_notes(vault)
    prev = {} if (relayout or not with_layout) else previous(out)
    if not with_layout:
        nodes, edges, _keep = public_only(nodes, edges, hide)
        pos = [(0, 0)] * len(nodes)
    elif prev:                                                            # stable: the notes already drawn keep their places
        nodes, edges, _keep = public_only(nodes, edges, hide)
        pos = place_new(nodes, edges, prev)
    else:
        pos = layout(nodes, edges)                                        # laid out with every note: the look the owner approved;
        nodes, edges, keep = public_only(nodes, edges, hide)              # the hidden ones are then only taken out, the rest keep
        pos = [pos[i] for i in keep]                                      # their places
    deg = rows_of(nodes, edges)
    cl, crow = clusters(nodes, edges, pos)
    counts = [0] * len(GROUPS)
    for nd in nodes:
        counts[nd["g"]] += 1
    return {
        "v": 1, "kind": "olympus-kgraph", "layout": LAYOUT_VERSION, "src": src, "asof": asof(vault),
        "note": "ZEUS Brain vault notes (tools/obsidian_brain.py) and their [[links]]; positions precomputed by tools/kgraph_build.py",
        "cols": COLS,
        "g": [[k, label, counts[i]] for i, (k, label, _f) in enumerate(GROUPS)],
        "gdir": [f or "" for _k, _l, f in GROUPS],
        "c": crow,
        "n": [[nd["id"], nd["title"], nd["g"], deg[i], pos[i][0], pos[i][1], nd["summary"], nd["date"], nd["nid"], cl[i]]
              for i, nd in enumerate(nodes)],
        "e": [x for ab in edges for x in ab],
    }


def dumps(data) -> str:
    """compact, one node row per line (small diffs, still tiny once gzipped)"""
    head = {k: v for k, v in data.items() if k not in ("n", "e")}
    s = json.dumps(head, ensure_ascii=False, separators=(",", ":"))[:-1]
    s += ',\n"n":[\n' + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in data["n"]) + "\n]"
    s += ',\n"e":' + json.dumps(data["e"], separators=(",", ":")) + "}\n"
    return s


def check(out=OUT, vault=VAULT) -> int:
    try:
        with open(out, encoding="utf-8") as fh:
            have = json.load(fh)
    except (OSError, ValueError) as e:
        print(f"kgraph: OUT OF DATE ({os.path.relpath(out, ROOT)} unreadable: {e})")
        return 1
    want = build(vault, with_layout=False)
    strip = lambda rows: [r[:4] + r[6:] for r in rows]  # noqa: E731  (positions are the layout's: compared through src)
    bad = []
    if have.get("src") != want["src"] or have.get("layout") != LAYOUT_VERSION:
        bad.append("the vault (or the layout version) changed since the last build")
    if strip(have.get("n", [])) != strip(want["n"]):
        bad.append("the note rows differ")
    if have.get("e") != want["e"]:
        bad.append("the links differ")
    if have.get("g") != want["g"] or have.get("cols") != COLS or have.get("gdir") != want["gdir"]:
        bad.append("the groups / columns differ")
    if [c[:3] for c in have.get("c", [])] != [c[:3] for c in want["c"]]:
        bad.append("the clusters differ")
    print("kgraph: " + ("in step with the vault (%d notes, %d links)" % (len(want["n"]), len(want["e"]) // 2) if not bad
                        else "OUT OF DATE: " + "; ".join(bad) + " -> python tools/kgraph_build.py"))
    return 1 if bad else 0


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--check" in argv:
        return check()
    relayout = "--relayout" in argv
    kept = 0 if relayout else len(previous())
    data = build(relayout=relayout)
    text = dumps(data)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    old = None
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as fh:
            old = fh.read()
    if old != text:
        with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    import gzip
    how = (f"{min(kept, len(data['n']))} notes kept their places, the new ones placed next to their links" if kept
           else "a fresh full layout")
    print(f"wrote {os.path.relpath(OUT, ROOT)}: {len(data['n'])} notes, {len(data['e']) // 2} links, {len(data['c'])} clusters, "
          f"{len(text.encode()) / 1024:.0f} KB ({len(gzip.compress(text.encode(), 9)) / 1024:.0f} KB gzipped); {how}"
          + ("" if old != text else " (unchanged)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
