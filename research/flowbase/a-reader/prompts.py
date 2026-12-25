"""Fill READER_PROMPT.md for every pack. python prompts.py <packs_dir>"""
import os, shutil, sys
SLOW = """Work slowly. For EVERY case write down, before the number:
- "up": the best case for +100 first, with the bars, prices and flow numbers you see (15 to 40 words).
- "down": the best case for -100 first, the same way (15 to 40 words).
- "stronger": which side is stronger and why, or neither (at most 25 words).
"""
P = sys.argv[1]; body, rest = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "READER_PROMPT.md")).read().split("---- lines that fill the braces ----")
fl = rest.split("FLOW (arms flow and guide):\n")[1].split("FLOW (arm price)")[0].strip("\n")
gd = rest.split("GUIDE (arm guide): ")[1].split("\n")[0]
for arm in ("flow", "guide", "price", "slow"):
    for n in range(1, 21):
        d = f"{P}/{arm}/r{n:02d}"; g = arm == "guide"
        t = body.replace("{FLOW}\n", "" if arm == "price" else fl + "\n").replace("{GUIDE}\n", gd.replace("{GUIDEPATH}", P + "/GUIDE.md") + "\n" if g else "")
        t = t.replace("{GUIDEFILE}", f"(and on {P}/GUIDE.md) " if g else "").replace("{PACK}", d).strip() + "\n"
        if arm == "slow":
            os.makedirs(d, exist_ok=True)
            for q in (1, 2, 3):
                shutil.copy(f"{P}/flow/r{n:02d}/part{q}.txt", d)
            a, b = '- "p": your odds', 'each {"p": number, "act": "long|short|pass", "why": "..."}.'
            assert a in t and b in t
            t = t.replace(a, SLOW + a).replace(b, 'each {"up": "...", "down": "...", "stronger": "...", "p": number, "act": "long|short|pass", "why": "..."}, in this order.')
        assert "{" not in t.split("Write " + d)[0], arm
        open(d + "/prompt.txt", "w").write(t)
