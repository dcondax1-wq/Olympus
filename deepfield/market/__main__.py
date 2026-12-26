"""python -m deepfield.market [all|sessions|import FILE]"""
import datetime as dt
import sys
import time

from . import cal, sessions as S


def next_session():
    n = S.now()
    d = dt.date.fromisoformat(n[:10])
    return d if cal.is_trading(d) and n[11:16] < ("13:00" if cal.is_half(d) else "16:00") else cal.next_trading(d)


def run(only=None):
    from . import briefing, health, regimes, similar, unknown
    t0 = time.time()
    a, day = S.load_all(), next_session()
    rows = S.build(**a, upcoming=day)
    reg = regimes.run(rows, a["daily"])                     # also writes the regime column into the rows
    table = [r for r in rows if r["date"] != day.isoformat() or r["on_rng_atr"] is not None]
    S.export(table)
    if only == "sessions":
        return
    parts = S.split(a["bars"])
    sim = similar.run(rows, a["bars"], day.isoformat())
    unk = unknown.run(table, parts)
    hea = health.run(table, day)
    out = {"regimes.json": reg, "similar.json": sim, "unknown.json": unk, "datacenter.json": hea, "briefing.json": briefing.run(rows, a["bars"], day, reg, sim, unk, hea)}
    for k, v in out.items():
        print(f"{k:18} {S.write(k, v):>9,} bytes")
    print(f"{len(table)} sessions, next {day}, {time.time() - t0:.1f} s")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "import":
        from .import_csv import main
        sys.exit(main(sys.argv[2:]))
    run(cmd)
