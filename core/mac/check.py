"""python -m core.mac.check   after an install: is every tool loaded, do a simulation, the tasks and the reports of all three come out? One plain line each; ends with 1 if one fails."""
import json, sys, urllib.request
from .. import server, store


def ask(path, body=None):
    r = urllib.request.Request(f"http://127.0.0.1:{server.PORT}/api/{path}", json.dumps(body).encode() if body else None, {"Content-Type": "application/json", "X-Olympus": (store.home() / "token").read_text()})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=60) as a: return json.load(a)


def tools(): b = ask("status")["broken"]; return not b, f"these did not load: {', '.join(b)}"
def run(tool, **args): r = ask("run", {"tool": tool, "args": args, "agent": "jarvis"}); return r["ok"], r["say"]
REPORTS = {"friday_check": "FRIDAY reads the trading records", "friday_brief": "FRIDAY's report", "agency_replay": "EDITH's replay", "edith_brief": "EDITH's report", "today": "today", "morning_brief": "the morning report"}
def main():
    bad = 0
    for name, fn in (("every tool loads", tools), ("a simulation of the 50K eval", lambda: run("simulate", about="simulate the 50K eval with 45% wins")), ("the task list", lambda: run("task_list")), *((n, lambda t=t: run(t)) for t, n in REPORTS.items())):
        try: good, why = fn()
        except (OSError, ValueError, KeyError) as e: good, why = False, f"no answer ({type(e).__name__})"
        bad += not good; print(f"   works: {name}" if good else f"   DOES NOT WORK: {name}. {why}", flush=True)
    return bool(bad)


if __name__ == "__main__": sys.exit(main())
