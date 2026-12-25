"""List every tool call of every reader from its transcript. python audit.py <subagent transcript dir> <packs_dir>  -> audit.txt"""
import glob, json, os, re, sys
tdir, packs = sys.argv[1:3]; out, bad, seen = [], 0, set()
for f in sorted(glob.glob(os.path.join(tdir, "**", "*.jsonl"), recursive=True)):
    calls, pack = [], None
    for line in open(f):
        try: r = json.loads(line)
        except ValueError: continue
        c = (r.get("message") or {}).get("content")
        if pack is None:
            m = re.search(re.escape(packs) + r"/(flow|guide|price|slow)/(r\d\d)", json.dumps(c) if c else "")
            pack = m and m.group(1) + "/" + m.group(2)
        for b in c if isinstance(c, list) else []:
            if b.get("type") == "tool_use": calls.append((b["name"], b.get("input", {})))
    if not pack: continue
    seen.add(pack); mine = os.path.join(packs, pack) + "/"; ok = {packs + "/GUIDE.md"} if pack.startswith("guide") else set(); L = []
    for n, i in calls:
        p = i.get("file_path", "")
        if n == "SubagentHandback": L.append("final line"); continue      # the harness call that carries the reader's last message
        fine = (n == "Read" and (p.startswith(mine) or p in ok) and ".." not in p) or (n in ("Write", "Edit") and p == mine + "answers.json")
        bad += not fine; L.append(("" if fine else "OUTSIDE THE RULES: ") + n + " " + (os.path.basename(p) if fine else json.dumps(i)[:300].replace(packs, "<packs>")))
    out.append(f"{pack}: {len(calls)} calls; " + "; ".join(L))
out.sort(); out.append(f"{len(seen)} readers, {bad} calls outside the rules")
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "audit.txt"), "w").write("\n".join(out) + "\n"); print("\n".join(x for x in out if "OUTSIDE" in x)[:3000]); print(out[-1])
