"""One file at a time, by its name: move it into a folder, give it another name, copy it, make a new folder, put it away. All through the list of core/tools_files.py: he sees from where to where, says yes, and can take it back.
Only inside the folders he approved. Nothing is ever deleted for good: "delete" puts a file into the folder "Put away" next to it."""
import pathlib, re, shutil
from . import context, tools_everyday as E, tools_files as F, tools_mac
from .tools import Refused, tool

M, T = "Mac and Olympus", {"type": "string", "maxLength": 300}
AWAY = "Put away"


def file(words, to=""):
    """the one file his words mean, in the folders he approved; one that lies in the target folder already is not meant"""
    w = words.strip(" \"'."); w = re.sub(r"^(?:the |my )?file (?:called |named )?", "", w, flags=re.I) or w
    if re.search(r"[\\/]", w): return tools_mac.inside(w)
    F.S.index(True); L = context.pointed(w, ("file",)); L = context.named(w, ("file",)) if L is None else L; L = [r for r in L if (r["title"].lower() == w.lower())] or L
    t = re.sub(r"\b(?:the|my|folder)\b", "", to, flags=re.I).strip().lower(); L = [r for r in L if pathlib.Path(r["path"]).parent.name.lower() != t] or L
    if len({r["path"] for r in L}) > 1: context.which("file", L, "what")
    return tools_mac.inside((L[0] if L else context.one("file", w, "what"))["path"])
def target(words, near):
    """an approved folder by name; one with that name next to the file, or a new one there"""
    w = re.sub(r"^(?:the|my|a|an|new)\b ?|\bfolder\b(?: called| named)?", "", words.strip(" \"'."), flags=re.I).strip()
    if re.search(r"[\\/]", w): return tools_mac.inside(w, new=True)
    hit = next((d for d in (near, near.parent) if d.is_dir() for d in d.iterdir() if d.is_dir() and d.name.lower() == w.lower() and any(d.is_relative_to(r) for r in tools_mac.roots())), None)
    if hit: return tools_mac.inside(str(hit))
    try: return F.folder_of(w)
    except Refused as e:
        if e.kind == "which": raise
    w = name(w); return tools_mac.inside(str(near / (w[0].upper() + w[1:])), new=True)
def name(w):
    w = re.sub(r"[\x00-\x1f/\\:*?\"<>|]+", " ", w).strip(" .")
    if not w or w.startswith("."): raise Refused("What name should it get?", "which", slot="to", want="text")
    return w[:120]


@tool("file_into", "Move one file into another approved folder; you see it first", M, "write", {"what": T, "to": T}, need=["what", "to"])
def file_into(ctx, what, to):
    a = file(what, to); d = target(to, a.parent)
    if d == a.parent: return {"say": f"{a.name} is already in {d.name}.", "rows": []}
    return F.propose(ctx, f"Move {a.name} into {d.name}", [(a, d / a.name, "")], more="" if d.is_dir() else f" The folder {d.name} is new.")
@tool("file_rename", "Give one file another name; you see it first", M, "write", {"what": T, "to": T}, need=["what", "to"])
def file_rename(ctx, what, to):
    a = file(what); n = name(to); n = n if pathlib.Path(n).suffix.lower() == a.suffix.lower() else n + a.suffix; return F.propose(ctx, f"Rename {a.name}", [(a, a.with_name(n), "")])
@tool("file_away", "Put one file away instead of deleting it; you see it first and can take it back", M, "write", {"what": T}, need=["what"])
def file_away(ctx, what):
    a = file(what); d = a.parent / AWAY; return F.propose(ctx, f"Put {a.name} away", [(a, d / a.name, "")], more=f" I never delete a file for good: it goes into the folder {AWAY}, and you empty that yourself.")
@tool("file_copy", "Copy one file into another approved folder; the first one stays", M, "write", {"what": T, "to": T}, need=["what"])
def file_copy(ctx, what, to=""):
    a = file(what, to); d = target(to, a.parent) if to else a.parent
    if a.stat().st_size > 500_000_000: raise Refused(f"{a.name} is very big. Copy it yourself in the Finder.", "limit")
    d.mkdir(exist_ok=True); tools_mac.inside(str(d)); b = F.free(d / (a.name if to and d != a.parent else f"{a.stem} (copy){a.suffix}"))
    with open(a, "rb") as x, open(b, "xb") as y: shutil.copyfileobj(x, y)
    F.S.index(True); r = F.rec(b); return {"say": f"Copied: {b.name} is now also in {d.name}. {a.name} stays where it was.", "path": str(b), "items": [r] if r else []}
@tool("folder_make", "Make a new folder inside an approved one", M, "write", {"name": T, "place": T}, need=["name"], hear=[])
def folder_make(ctx, name, place=""):
    n = globals()["name"](name); n = n[0].upper() + n[1:]; R = tools_mac.roots()
    if place: d = F.folder_of(place)
    elif (p := context.project()) and p.get("folder"): d = tools_mac.inside(p["folder"])
    elif len(R) == 1: d = pathlib.Path(R[0])
    elif not R: raise Refused("No folder is approved yet. Say: approve the folder, and its name.", "not_ready")
    else: raise Refused("In which folder?", "which", slot="place", want="text", choices=[{"id": pathlib.Path(r).name, "kind": "folder", "title": pathlib.Path(r).name} for r in R])
    f = tools_mac.inside(str(d / n), new=True)
    if f.exists(): return {"say": f"{f.name} is already there, in {d.name}.", "path": str(f), "made": False}
    f.mkdir(); return {"say": f"Made: the folder {f.name} in {d.name}.", "path": str(f), "made": True}


FILE = r"(?P<what>(?:the |my )?file .+?|(?:~|\.{1,2})?/.+?|[^/]*?[\w)]\.[a-z0-9]{2,5}|(?:this|that|the) (?:file|document|picture|photo|pdf)|the (?:first|second|third|last) (?:file|one))"; FOLD = r"(?P<to>(?:the |my |a new )?(?:folder (?:called |named )?.+|.+? folder)|.+)"
_new = [(re.compile(rf"^(?:{p})$", re.I), t, {}) for p, t in (
    (rf"(?:move|put|drag|file) {FILE} (?:in|into|to|inside|under) {FOLD}", "file_into"),
    (r"(?:move|put|file) (?P<what>(?:the|my) (?!.*\b(?:project|mission|task|call|meeting|client|lead|website|site)\b)[\w' -]+?) (?:in|into|to|inside) (?P<to>the archive|(?:the |my )?[\w &-]+ folder)", "file_into"),
    (rf"(?:rename|call|name) {FILE} (?:to|as|into) (?P<to>.+)|change the name of (?P<what2>.+?\.\w{{2,5}}|(?:this|that|the) file) to (?P<to2>.+)", "file_rename"),
    (rf"(?:copy|duplicate) {FILE}(?: (?:in|into|to|inside) {FOLD})?", "file_copy"),
    (rf"(?:delete|remove|trash|throw away|get rid of|put away|erase) {FILE}", "file_away"),
    (r"(?:make|create|add|new)(?: me)? (?:a |the )?(?:new )?folder(?: (?:called|named|for))? (?P<name>.+?)(?: (?:in|inside|under) (?P<place>(?:the |my ).+))?|(?:make|create) (?:a |the )?(?:new )?(?P<name2>[\w &-]+?) folder", "folder_make"),
)]
E.SAY[:0] = [x for x in _new if not any(x[0].pattern == y[0].pattern for y in E.SAY)]
