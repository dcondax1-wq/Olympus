"""Fill READER_PROMPT.md for every pack. python prompts.py <packs_dir>"""
import os, sys
P = sys.argv[1]; body, rest = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "READER_PROMPT.md")).read().split("---- lines that fill the braces ----")
fl = rest.split("FLOW (arms flow and guide):\n")[1].split("FLOW (arm price)")[0].strip("\n")
gd = rest.split("GUIDE (arm guide): ")[1].split("\n")[0]
for arm in ("flow", "guide", "price"):
    for n in range(1, 21):
        d = f"{P}/{arm}/r{n:02d}"; g = arm == "guide"
        t = body.replace("{FLOW}\n", "" if arm == "price" else fl + "\n").replace("{GUIDE}\n", gd.replace("{GUIDEPATH}", P + "/GUIDE.md") + "\n" if g else "")
        t = t.replace("{GUIDEFILE}", f"(and on {P}/GUIDE.md) " if g else "").replace("{PACK}", d).strip() + "\n"
        assert "{" not in t.split("Write " + d)[0], arm
        open(d + "/prompt.txt", "w").write(t)
