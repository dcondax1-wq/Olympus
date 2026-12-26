"""python -m deepfield run --minutes N | luck --worlds N | export | status | ask '<json spec>' | market ... | inbox ...   (paper research only)"""
import argparse
import importlib.util
import json
import runpy
import sys


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("market", "inbox"):                 # the other lanes' commands, when they are there
        name = f"{__package__}.{argv[0]}"
        try:
            found = importlib.util.find_spec(name)
        except ModuleNotFoundError:
            found = None
        if not found:
            print(f"{argv[0]}: not built yet")
            return 1
        sys.argv = [name] + argv[1:]
        runpy.run_module(name, run_name="__main__")
        return 0
    ap = argparse.ArgumentParser(prog=__package__, description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="research for N minutes, then export")
    r.add_argument("--minutes", type=float, default=5)
    r.add_argument("--procs", type=int, default=0, help="0 = every CPU")
    r.add_argument("--seed", type=int)
    r.add_argument("--experiments", type=int, help="most new experiments in this run")
    r.add_argument("--no-export", action="store_true")
    k = sub.add_parser("luck", help="replay the whole search in worlds where direction is a coin flip")
    k.add_argument("--worlds", type=int, default=8)
    k.add_argument("--procs", type=int, default=0)
    sub.add_parser("export", help="memory -> the page's data files")
    sub.add_parser("status", help="what is in memory")
    a = sub.add_parser("ask", help="one question, not recorded; never past 2026-06-30")
    a.add_argument("spec")
    o = ap.parse_args(argv)
    if o.cmd == "run":
        from .engine.runner import Run
        ok = Run(o.minutes, o.procs or None, o.seed, {"experiments": o.experiments} if o.experiments else None).loop()
        if not ok:
            return 2
        if not o.no_export:
            from .engine import export
            export.build()
    elif o.cmd == "luck":
        from .engine import export, luck
        luck.main(o.worlds, o.procs)
        export.build()
    elif o.cmd == "export":
        from .engine import export
        export.build()
    elif o.cmd == "status":
        from .engine.memory import Memory
        m = Memory()
        print(json.dumps({"experiments": len(m.exp), "strategies": len(m.strategies()), "questions": len(m.relations()), "queued": len(m.queue), "runs": m.runs[-1:] and m.runs[-1]}, indent=1))
    else:
        from .engine import CONFIRM, relate
        s = json.loads(o.spec)
        s["to"] = min(s.get("to", CONFIRM[1]), CONFIRM[1])
        print(json.dumps(relate.run(s), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
