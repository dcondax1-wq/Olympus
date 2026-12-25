"""Every tool call of every reader, from its transcript. Usage: python audit.py <packs_dir> r01=<transcript.jsonl> ...
Flags any call that is not Read / Write inside the reader's own pack, and hint words in the answers."""
import collections, json, os, re, sys

packs = os.path.realpath(sys.argv[1]); clean = True
for a in sys.argv[2:]:
    r, f = a.split("="); own = os.path.join(packs, r) + os.sep; n = collections.Counter(); bad = []; seen = set()
    for line in open(f):
        try:
            m = json.loads(line).get("message") or {}
        except ValueError:
            continue
        for b in m.get("content") or [] if isinstance(m.get("content"), list) else []:
            if b.get("type") == "tool_use":
                p = os.path.realpath(str(b["input"].get("file_path", "")))
                n[b["name"]] += 1; seen.add(os.path.basename(p))
                if b["name"] == "SubagentHandback":      # the harness's own "I am done" report
                    continue
                if b["name"] not in ("Read", "Write") or not p.startswith(own):
                    bad.append((b["name"], json.dumps(b["input"])[:300]))
    A = json.load(open(own + "answers.json"))
    miss = [f"c{i:02d}.{e}" for i in range(1, 21) for e in ("png", "txt") if f"c{i:02d}.{e}" not in seen]
    hint = [(k, v.get("why")) for k, v in A.items() if re.search(r"\b20[12]\d\b|january|february|april|june|july|august|september|october|november|december|covid|svb|tariff|election|ukraine|nvidia|yen|cpi|nfp|fomc|powell|recogni|remember|mirror|upside|invert", str(v.get("why")), re.I)]
    clean &= not bad
    print(r, dict(n), "answers", len(A), collections.Counter(v["side"] for v in A.values()), "| outside:", bad or "none", "| charts not opened:", miss or "none", "| hint words:", hint or "none")
print("CLEAN" if clean else "NOT CLEAN")
