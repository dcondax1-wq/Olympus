"""Collect the readers' answers into one file. python collect.py <packs_dir>  -> answers.json {arm: {rNN/cNN: {...}}}"""
import glob, json, os, sys
out = {}
for f in sorted(glob.glob(os.path.join(sys.argv[1], "*", "r*", "answers.json"))):
    arm, r = f.split(os.sep)[-3:-1]
    try: a = json.load(open(f))
    except ValueError as e: print("BROKEN", arm, r, e); continue
    if len(a) != 30: print("COUNT", arm, r, len(a))
    out.setdefault(arm, {}).update({f"{r}/{k}": v for k, v in a.items()})
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "answers.json"), "w"), indent=0)
print({k: len(v) for k, v in out.items()})
