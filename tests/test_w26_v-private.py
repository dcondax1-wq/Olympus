"""v-private (12-26): the wave's branches carry nothing private. No network, a few seconds.
  a. the branch scanner (tools/wave_privacy.py) finds every planted kind, and never prints a value
  b. JARVIS's starter call list is only a cut of the public business lists (no phone that is not already in them), no owner field
  c. test phone numbers of this wave's files are 555 numbers, so no stranger's phone is in a test
  d. the audit page of a public site does not call itself private
    python -X utf8 tests/test_w26_v-private.py
"""
import json, os, re, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "tools", "web_public")
fails = []
def ck(name, ok, info=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  [{info}]")); fails.extend([] if ok else [name])
def rd(*p):
    f = os.path.join(ROOT, *p); return open(f, encoding="utf-8").read() if os.path.exists(f) else ""
PH = re.compile(r"\(?([2-9]\d\d)\)?[ .-]?([2-9]\d\d)[ .-]?(\d{4})(?!\d)")
phones = lambda t: {"".join(m) for m in PH.findall(t)}

# a. a throwaway repo with one planted value of each kind (built in pieces, so this file holds none)
with tempfile.TemporaryDirectory() as d:
    g = lambda *a: subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@example.com", *a], capture_output=True, text=True)
    g("init", "-q"); g("commit", "-q", "--allow-empty", "-m", "base"); g("update-ref", "refs/remotes/origin/pc", "HEAD")
    plant = {"key": "gh" + "p_" + "A1b2C3d4E5" * 4, "mail": "someone.real" + "@" + "gmail.com", "phone": "(415) 86" + "7-5309",
             "folder": "C:\\Users\\" + "Planted" + "\\x"}
    for k, v in plant.items():
        open(os.path.join(d, k + ".md"), "w").write(f"value {v} here\n")
    g("add", "-A"); g("commit", "-q", "-m", "plant"); g("update-ref", "refs/remotes/w/x", "HEAD")
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "wave_privacy.py"), "w/*"], cwd=d, capture_output=True, text=True,
                       env={**os.environ, "BRANCH_PRIVACY_REPO": d})
    out = r.stdout + r.stderr
    for k, v in plant.items():
        ck(f"a. the scanner names the file with a planted {k}", k + ".md" in out, out[-400:])
        ck(f"a. ... and does not print it ({k})", v not in out)

# b. (the list arrives with JARVIS's branch: checked wherever it is)
cut = rd("tools", "web_public", "jarvis", "bizpack", "calllist.json")
if cut:
    pub = phones(rd("tools", "web_public", "agency", "portal", "calllist.json")) | phones(rd("tools", "web_public", "agency", "leads", "leads.json"))
    ck("b. every number in JARVIS's call list is already in the public business lists", phones(cut) <= pub, len(phones(cut) - pub))
    ck("b. no email in it", not re.search(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", cut))
else:
    print("skip b. (JARVIS's list is not on this branch yet)")

# c.
for f in ("test_factory2.py", "test_web_showcase.py", "test_w26_a-sales.py", "test_w26_a_ops.py"):
    bad = [m for m in re.findall(r"\(([2-9]\d\d)\) ([2-9]\d\d)-\d{4}", rd("tests", f)) if m[1] != "555"]
    ck(f"c. {f}: only 555 numbers", not bad, len(bad))

# d.
a = rd("tools", "web_public", "agency", "leads", "audit.js")
ck("d. the audit page does not claim to be private on a public site", "Private: for you only" not in a)
# e. packed chart data must survive the build's email mask (7 of 1,290 mornings would have been overwritten)
sys.path.insert(0, ROOT)
from tools import site_privacy as SP  # noqa: E402
for f in ("opening.json",):
    t = rd("tools", "web_public", "nq", "hubs", f)
    ck(f"e. {f}: the build leaves every packed path alone", bool(t) and SP.mask_emails(t) == t)
print(f"{len(fails)} failed" if fails else "all passed"); sys.exit(bool(fails))
