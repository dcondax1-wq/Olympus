"""The reversible clean-up (core/clean_mac.py: look, preview, his yes, move, undo) on Windows. The plan, the list on disk, the checks before every move and the undo are the same code;
only the pieces Windows does differently are put in here: how a file is held, moved, locked, and what must stay where it is.

One more batch than on the Mac: what lay loose in Downloads for two weeks goes into Downloads\\Sorted by kind. Table data (.csv) never moves: the bot's own data tools read it there."""
import hashlib, os, pathlib, re, stat, time
from .. import clean_mac as C
from . import box, off

KINDS = {"Pictures": "jpg jpeg png gif webp heic bmp tif tiff svg", "Videos": "mp4 mov mkv avi webm m4v wmv", "Music": "mp3 wav m4a flac aac ogg", "Documents": "pdf doc docx txt md rtf odt xls xlsx ods ppt pptx pages epub", "Archives": "zip 7z rar tar gz"}
KIND = {f".{e}": k for k, L in KINDS.items() for e in L.split()}; OLD = 14
STAYS = {".lnk": "a shortcut", ".url": "a shortcut", ".csv": "table data, the PC's data tools look for it here", ".tsv": "table data, the PC's data tools look for it here", **dict.fromkeys((".bat", ".cmd", ".ps1", ".vbs", ".reg", ".ini", ".py", ".sha256"), "a script or a setting")}
NEEDS = ("fcntl", "move", "_open_now", "_hash", "_walk", "_why_not", "_repo", "_cloud", "preview", "approved", "run", "undo", "state", "runs", "_sig", "_stamp", "_write", "_dir", "_same", "_folder", "NOT_IN")


class Lock:
    """what clean_mac asks of the Mac's fcntl"""
    LOCK_EX = LOCK_NB = 0
    @staticmethod
    def flock(f, how): box.now.lock(f)


def cloud(s): return bool(getattr(s, "st_file_attributes", 0) & (0x1000 | 0x40000 | 0x400000))                        # OneDrive shows it, but it is not on this disk: opening it would download it
def fit():
    """-> True, or a sentence why the clean-up cannot work here. Safe to call again"""
    if getattr(C, "_pc", False): return True
    if miss := [n for n in NEEDS if not hasattr(C, n)]: return f"The clean-up on the PC needs an update (missing: {', '.join(miss)})."
    why, repo, preview = C._why_not, C._repo, C.preview
    def why_not(p, s):
        a, e = getattr(s, "st_file_attributes", 0), p.suffix.lower()
        if stat.S_ISLNK(s.st_mode) or getattr(s, "st_reparse_tag", 0) == 0xA0000003: return "a link to something else"                  # a junction
        if cloud(s): return "only in the cloud"
        if a & 6 or p.name.startswith("~$"): return "hidden"
        if off.NAME.search(p.name) or stat.S_ISDIR(s.st_mode) and off.off(p): return "it belongs to the trading bot"
        if stat.S_ISREG(s.st_mode) and (e in STAYS or p.name.lower().endswith(".sha256.txt")): return STAYS.get(e, "a script or a setting")
        return why(p, s)
    def walk(root, others=(), cap=200_000):
        todo, n = [root], 0
        while todo:
            d = todo.pop()
            try: L = sorted(os.listdir(d))
            except OSError: yield d, None, "could not be read", False; continue
            for name in L:
                p = pathlib.Path(d) / name
                try: s = os.lstat(p)                                                                                    # os.scandir leaves the file's own number out on Windows, and the list is checked by it
                except OSError: continue
                w, n = why_not(p, s), n + 1
                if n > cap: return
                if stat.S_ISDIR(s.st_mode) and not w:
                    if p not in others: todo.append(p)
                else: yield p, s, w, d == root
    def hash_(p):
        h = hashlib.sha256()
        with open(p, "rb") as f:
            while b := f.read(1 << 20): h.update(b)
        return h.hexdigest()
    def open_now(paths):
        out = set()
        for p in paths:
            try: box.now.busy(p) and out.add(os.lstat(p).st_ino)
            except OSError: continue
        return out
    def plan(budget=90):
        x = preview(budget); down = next((r for r in map(pathlib.Path, x["roots"]) if C._same(r.name) == C._same(box.now.place("downloads").name)), None); rows, rest, taken = [], [], {}
        for path, w in x["left"]:
            p = pathlib.Path(path); k = KIND.get(p.suffix.lower())
            try: s = p.lstat()
            except OSError: continue
            if w != "not sure where it belongs" or not k or p.parent != down or x["made"] - max(s.st_mtime, getattr(s, "st_birthtime", 0)) < OLD * 86400: rest.append([path, w]); continue
            d = C._folder(down, "Sorted", k); T = taken.setdefault(d, {C._same(q.name) for q in d.iterdir()} if d.is_dir() else set()); to, n = d / p.name, 2
            while C._same(to.name) in T: to, n = d / f"{p.stem} {n}{p.suffix}", n + 1
            T.add(C._same(to.name)); rows.append({"from": path, "to": str(to), "size": s.st_size, "why": f"Not touched for {int((x['made'] - s.st_mtime) // 86400)} days", "sig": C._sig(s)})
        if rows:
            x["batches"].append({"name": "Older downloads, by kind", "why": f"They lay in Downloads for more than {OLD} days. They go into Downloads, Sorted.", "risk": "Low. Same disk, same name; undo brings them back.", "items": rows, "kind": "sort", "count": len(rows), "size": sum(r["size"] for r in rows), "stamp": C._stamp(rows), "n": len(x["batches"]) + 1})
            x["left"] = rest; x["sorted"] += sum(r["size"] for r in rows); C._write(C._dir() / f"plan-{x['id']}.json", x)
        return x
    C.fcntl, C.move, C._open_now, C._hash, C._walk, C._why_not, C.preview = Lock, lambda a, b: box.now.rename(a, b), open_now, hash_, walk, why_not, plan
    C._repo = lambda p: off.off(p) or repo(p)
    C._cloud = lambda p: any(re.match(r"onedrive|dropbox|google drive|my drive|iclouddrive", x, re.I) for x in p.parts)   # looked at, never moved
    C.NOT_IN |= {"appdata", "programdata", "sorted"}; C._pc = True; return True


def one(x): return hashlib.sha256("|".join(b["stamp"] for b in x["batches"]).encode()).hexdigest()[:16]
def load(plan):
    import json
    p = C._dir() / f"plan-{plan}.json"
    if not re.fullmatch(r"[\w-]+", plan) or not p.is_file(): raise C.Refused("That preview is gone. Say: tidy my downloads.", "bad_input")
    return json.loads(p.read_text())
def go(plan, stamp, stopped):
    """every batch of the plan he saw and said yes to -> [report]"""
    x = load(plan)
    if one(x) != stamp: raise C.Refused("This is not the list you approved. Say: tidy my downloads.", "denied")
    if time.time() - x["made"] > 86400: raise C.Refused("That list is from yesterday. Say: tidy my downloads.", "bad_input")
    return [C.run(plan, b["n"], b["stamp"], stopped) for b in x["batches"] if not stopped()]
def last():
    """the runs of the newest tidy-up that still has files away from their old place"""
    L = [r for r in C.runs() if r["moved"]]; k = L and L[0]["run"].rsplit("-", 1)[0]; return [r for r in L if r["run"].rsplit("-", 1)[0] == k]
