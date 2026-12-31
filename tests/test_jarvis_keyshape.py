"""Google's free keys come in two shapes (AIza..., and since 2026 AQ....). Whatever knows the old one must know the new one: a key box that refuses it, or a filter
that lets it into a note, is the bug of 12-31. Run: python -X utf8 -m tests.test_jarvis_keyshape"""
import pathlib, sys
R = pathlib.Path(__file__).resolve().parent.parent; bad = []
files = [p for d in ("core", "tools/web_public") for p in (R / d).rglob("*") if p.suffix in (".js", ".py", ".html") and "pocket/py" not in p.as_posix()] + [R / "tools/obsidian_text.py"]
for p in files:
    for n, line in enumerate(p.read_text("utf-8", "ignore").splitlines(), 1):
        if "AIza" in line and "AQ" not in line and len(line) < 20000: bad.append(f"{p.relative_to(R)}:{n}")
sys.path.insert(0, str(R))
from tools import obsidian_text as T
key = "AQ." + "Ab8RN6" * 6; hidden = key not in T.strict("here you go " + key + " keep it")          # strict(): what people say and paste
print("PASS" if not bad else "FAIL", "every place that knows a Google key knows both shapes", bad[:10]); print("PASS" if hidden else "FAIL", "a new-style key never lands in a note")
sys.exit(bool(bad) or not hidden)
