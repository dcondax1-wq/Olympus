"""Writes KILL_LIST.md, kill_list.json and research/wave1226/k-red.json from kills.json (the one place the entries live)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(f"{HERE}/../../..")
K = json.load(open(f"{HERE}/kills.json")); W = {"dead": 0, "wounded": 1, "stands": 2, "bug fixed": 3, "watch": 4}
assert all(k["verdict"] in W and all(k.get(x) for x in ("id", "claim", "attack", "number")) for k in K["kills"])
R = sorted(K["kills"], key=lambda k: W[k["verdict"]]); n = {w: sum(k["verdict"] == w for k in R) for w in W}
L = ["# Kalshi kill list (k-red, Dec 26 2026)", "", K["top"], "", "Dead = do not spend another hour. Wounded = the old number is too good, use the new one. Stands = I could not break it. Paper only, whatever the verdict.", "",
     " | ".join(f"{w}: {c}" for w, c in n.items() if c), ""]
for w in W:
    if n[w]:
        L += [f"## {w.capitalize()}", "", "| Claim | Attack | Number |", "|---|---|---|"] + [f"| **{k['claim']}** ({k['lane']}) | {k['attack']} | {k['number']} |" for k in R if k["verdict"] == w] + [""]
L += ["## Not checked yet", ""] + [f"- {x}" for x in K["left"]] + ["", "Rebuild: `python research/kalshi26/k-red/kill_list.py`. Attacks: `clock_tape.py`, `clock_luck.py`, `clock_placebo.py`, `clock_why.py`, `fresh_check.py` beside this file.", ""]
open(f"{HERE}/KILL_LIST.md", "w").write("\n".join(L)); json.dump({"at": K["at"], "counts": n, "kills": R, "left": K["left"]}, open(f"{HERE}/kill_list.json", "w"), indent=1)
os.makedirs(f"{ROOT}/research/wave1226", exist_ok=True); kind = {"bug fixed": "fix", "dead": "result", "wounded": "result", "stands": "test", "watch": "found"}
json.dump({"lane": "k-red", "done": "--done" in sys.argv, "summary": K["top"], "items": [{"t": f"{k['claim']}: {k['verdict']}. {k['number']}", "k": kind[k["verdict"]], "p": k.get("p", "research/kalshi26/k-red/KILL_LIST.md")} for k in R], "wire": K.get("wire", []), "left": K["left"]},
          open(f"{ROOT}/research/wave1226/k-red.json", "w"), indent=1); print(n)
