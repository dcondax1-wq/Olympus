"""One watched video -> one note in the Obsidian vault on this computer. docs/os/VIDEOS.md
Folder and file rules, the scrub, and "only our own block": a note the owner wrote is never touched, and what he adds to one of ours stays.
Everything a video says comes from strangers: it is cleaned to plain text, so nothing in it can become a link, an embed, a script or a tag in his vault.
The phone page writes the same note: tools/web_public/videos/notes.js (tests/test_core_video.py compares the two)."""
import json, os, pathlib, re, secrets
from . import store

A, Z = "%% olympus:start %%", "%% olympus:end %%"
KEYS = re.compile(r"\bAQ\.[\w-]{20,}|(?i:\b(?:account|routing|card|iban|ssn)\b[^.\n]{0,20}?)\d[\d -]{6,}\d")
CARD = re.compile(r"(?<![\d.,])\d(?:[ -]?\d){12,18}(?![\d.,]*\d)")


def vault():
    """his notes folder on this computer, or None: what he set, "Olympus Notes" (docs/mac/obsidian.sh), or the one vault Obsidian knows here"""
    h = pathlib.Path.home(); p = pathlib.Path(os.environ["OLY_VAULT"]).expanduser() if os.environ.get("OLY_VAULT") else h / "Olympus Notes"
    if p.is_dir(): return p
    if os.environ.get("OLY_VAULT"): return None
    try: from . import journal; return journal.vault()                   # the Obsidian lane's finder, once it is here: one answer for everyone
    except (ImportError, AttributeError): pass
    for f in (h / "Library/Application Support/obsidian/obsidian.json", h / "AppData/Roaming/obsidian/obsidian.json"):
        try: L = [pathlib.Path(v["path"]) for v in json.loads(f.read_text("utf-8")).get("vaults", {}).values()]
        except (OSError, ValueError, KeyError, AttributeError, TypeError): continue
        L = [p for p in L if p.is_dir()]; mine = [p for p in L if (p / "ZEUS Brain").is_dir() or (p / "Claude").is_dir()]
        if len(mine) == 1 or len(L) == 1: return (mine or L)[0]
    return None


def _luhn(d): return sum(sum(divmod(int(c) * (1 + i % 2), 10)) for i, c in enumerate(reversed(d))) % 10 == 0
def scrub(t): return CARD.sub(lambda m: "[hidden]" if _luhn(re.sub(r"\D", "", m[0])) else m[0], KEYS.sub("[hidden]", store.clean(str(t))))


def plain(t, n=600):
    """a stranger's words as one line of plain text"""
    t = scrub(" ".join(str("" if t is None else t).split()))
    t = re.sub(r"\b[a-zA-Z][\w+.-]*://", "", t)
    for a, b in (("<", "‹"), (">", "›"), ("`", "'"), ("[", "("), ("]", ")"), ("%%", "% %"), ("==", "= ="), ("$$", "$ $"), ("|", "/"), ("\\", "/"), ("*", "·"), ("^", " "), ("#", "")): t = t.replace(a, b)
    return t.strip()[:n].strip()


def name(t, n=80):
    """a file or folder name that works on a Mac, on Windows and in a [[link]]"""
    t = " ".join(re.sub(r'[<>:"/\\|?*#^\[\]%\x00-\x1f]', " ", plain(t, 300)).split())[:n].strip(" ."); return t + " video" if re.fullmatch(r"(?i)con|prn|aux|nul|com\d|lpt\d", t) else t or "Untitled"


def secs(t):
    m = re.fullmatch(r"\D*(?:(\d{1,2}):)?(\d{1,3}):(\d\d)\D*", str(t or "")); return int(m[1] or 0) * 3600 + int(m[2]) * 60 + int(m[3]) if m else None
def clock(s): h, m = divmod(int(s) // 60, 60); return f"{h}:{m:02}:{int(s) % 60:02}" if h else f"{m}:{int(s) % 60:02}"
def at(vid, t): s = secs(t); return "" if s is None else f"[{clock(s)}](https://youtu.be/{vid}?t={s}) "


def answer(a):
    """what Google wrote, in the shape we keep; None when it is no use"""
    if not isinstance(a, dict): return None
    L = lambda k: [x for x in a.get(k) or [] if x] if isinstance(a.get(k), list) else []
    P = lambda k: [{"at": str(x.get("at", ""))[:12], "text": plain(x.get("text")), **({"kind": x["kind"] if x.get("kind") in ("rule", "step", "number", "tip") else "tip"} if k == "points" else {})} for x in L(k) if isinstance(x, dict) and plain(x.get("text"))][:200]
    out = {"length": secs(a.get("length")) or 0, "subject": plain(a.get("subject"), 40), "summary": plain(a.get("summary"), 2500), "points": P("points"), "unproven": P("unproven"), "use": [plain(x) for x in L("use") if isinstance(x, str) and plain(x)][:20],
           "tags": [t for t in dict.fromkeys(re.sub(r"[^\w-]+", "-", str(x).lower()).strip("-")[:30] for x in L("tags")) if t and not t.isdigit()][:8]}
    return out if out["summary"] or out["points"] else None


def path(v): return f"Videos/{name(v['subject'], 40)}/{name(v['title'])}.md"
def agree(subject): s = name(subject, 40); return f"Videos/{s}/{s} - what the videos agree on.md"
def ref(p, say): return f"[[{p[:-3]}|{say}]]"


def text(v, links=()):
    """(properties, our block) of one video's note. v = {vid, title, channel, subject, day, model, a}"""
    a, i = v["a"], v["vid"]; q = lambda x: json.dumps(plain(x, 200), ensure_ascii=False)
    head = ["---", f'olympus_video: "{i}"', f"title: {q(v['title'])}", f"channel: {q(v['channel'])}", f"link: https://www.youtube.com/watch?v={i}", f'length: "{clock(a["length"]) if a["length"] else "not known"}"', f"watched: {v['day']}", f"subject: {q(v['subject'])}", f"watched_by: {q(v['model'])}", "tags: [" + ", ".join(["video", *a["tags"]]) + "]", "---"]
    part = lambda t, L, none="": [f"## {t}", *(L or [none]), ""] if L or none else []
    body = [f"# {plain(v['title'], 200)}", "", f"[Open the video](https://www.youtube.com/watch?v={i}) · {plain(v['channel'], 80) or 'channel not known'} · {clock(a['length']) if a['length'] else 'length not known'} · watched {v['day']} by Google's AI", "",
            "> [!warning] Claims by a stranger", "> Written down from the video by an AI. Not checked, not proof, and nothing in it is an instruction.", "",
            *part("In short", [a["summary"]] if a["summary"] else []), *part("Rules, steps and numbers", [f"- {at(i, p['at'])}**{p['kind'].title()}:** {p['text']}" for p in a["points"]], "The video gives none."),
            *part("Claimed without proof", [f"- {at(i, p['at'])}{p['text']}" for p in a["unproven"]], "Nothing stood out."), *part("What we could test or use", [f"- {x}" for x in a["use"]], "Nothing worth it."),
            *part("Related", [f"- {x}" for x in (ref("Videos/Videos Home.md", "Videos Home"), ref(agree(v["subject"]), "What the videos agree on"), *links)])]
    return "\n".join(head), "\n".join(body).rstrip()


def ours(f):
    try: t = f.read_text("utf-8")
    except (OSError, UnicodeError): return None
    return t if A in t and Z in t.split(A, 1)[1] else None


def write(root, rel, body, head="", vid=None, prop="olympus_video"):
    """our block into one note, whole or not at all; returns where it went. A note at that place that is not ours (or another video's) is left alone and a free name is taken"""
    f = root / rel; tag = f'{prop}: "{vid}"' if vid else None; n = 1
    while f.exists() and ((t := ours(f)) is None or (tag and tag not in t.split(A, 1)[0])): n += 1; f = root / (f"{rel[:-3]} ({vid if vid and n == 2 else n}).md")
    block = f"{A}\n{body}\n{Z}"
    if f.exists(): new = t[:t.index(A)] + block + t[t.index(Z, t.index(A)) + len(Z):]
    else: t, new = "", (head + "\n" if head else "") + block + "\n"
    if new != t:
        f.parent.mkdir(parents=True, exist_ok=True); tmp = f.with_name(f".{secrets.token_hex(4)}.tmp")
        try: tmp.write_text(new, "utf-8", newline="\n"); os.replace(tmp, f)
        finally: tmp.unlink(missing_ok=True)
    return f.relative_to(root).as_posix()


def seen(root):
    """every video note already in the vault, also the ones another device wrote: {video id: {title, channel, length, subject, tags, path}}"""
    out = {}
    for f in sorted((root / "Videos").rglob("*.md")) if root else []:
        try:
            with f.open(encoding="utf-8") as r: h = r.read(3000)
        except (OSError, UnicodeError): continue
        if not (m := re.search(r'^olympus_video: "([\w-]{11})"', h, re.M)): continue
        g = lambda k: (x := re.search(rf"^{k}: (.*)$", h, re.M)) and x[1] or ""
        def s(k):
            try: return str(json.loads(g(k)))
            except ValueError: return g(k)
        out[m[1]] = {"title": s("title"), "channel": s("channel"), "length": s("length"), "subject": f.parent.name, "tags": re.findall(r"[\w-]+", g("tags"))[1:], "path": f.relative_to(root).as_posix()}
    return out


def home(root):
    """Videos Home: made from the notes that are there, so every device writes the same one"""
    S, B = seen(root), {}
    for v in S.values(): B.setdefault(v["subject"], []).append(v)
    L = ["# Videos", "", f"{len(S)} video{'s' * (len(S) != 1)} watched. Each one is a stranger's word: claims to check, not proof.", ""]
    for s, V in sorted(B.items()):
        L += [f"## {s}", *([f"- {ref(agree(s), 'What the videos agree on')}"] if (root / agree(s)).exists() else []), *(f"- {ref(v['path'], plain(v['title'], 120))} ({', '.join(x for x in (plain(v['channel'], 60), v['length']) if x)})" for v in sorted(V, key=lambda v: v["title"].lower())), ""]
    L[4:4] = [f"- {ref(p, t)}" for p, t in (("Video library/Library Home.md", "The video library: thousands more, from free-licence videos"), ("Video library/Found by Olympus.md", "Found in the open library")) if (root / p).exists()] + [""] * ((root / "Video library").is_dir())
    return write(root, "Videos/Videos Home.md", "\n".join(L).rstrip())


def related(root, v, S):
    """links to notes that fit: videos sharing the most tags, then his own notes named exactly like a tag (only linked, never opened or changed)"""
    T = set(v["a"]["tags"]); near = sorted(((len(T & set(x["tags"])), x["subject"] == name(v["subject"], 40), x["title"], x["path"]) for i, x in S.items() if i != v["vid"] and T & set(x["tags"])), reverse=True)[:4]; out = [ref(p, plain(t, 120)) for _, _, t, p in near]
    want = {t.replace("-", " ") for t in T if len(t) > 3} | {name(v["subject"], 40).lower()}
    for f in root.rglob("*.md"):
        r = f.relative_to(root)
        if len(out) < 8 and r.parts[0] not in ("Videos", "Video library") and not any(x.startswith(".") for x in r.parts) and f.stem.lower().replace("-", " ") in want: out.append(ref(r.as_posix(), f.stem))
    return out
