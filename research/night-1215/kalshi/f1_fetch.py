"""F1: extend the K8 public tape from the K8-cond study (to Dec 4) to Dec 14 (public GET, polite)."""
import datetime as dt, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
from engine import kalshi_adapt as KA, kalshi_clock as KC  # noqa: E402
import kpub  # noqa: E402
TAPE = os.path.join(HERE, "data", "k8_tape.jsonl")
if not os.path.exists(TAPE):
    shutil.copyfile(os.path.join(ROOT, "research", "kalshi_k8_cond", "data", "tape.jsonl"), TAPE)
cfg = KC.load_config()[0]
pub = KA.Public(http=kpub.http, gap=1.0)
r = KA.fetch_tape(pub, TAPE, dt.date(2026, 12, 5), dt.date(2026, 12, 14), cfg)
print(json.dumps({**r, "errors": pub.errors, "rows": len(KA.read_tape(TAPE))}))
