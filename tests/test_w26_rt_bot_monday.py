"""Red team of the Monday bot (12-26), the holes stay closed. python -X utf8 -m tests.test_w26_rt_bot_monday (simulation only, about 1 minute)"""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
D = os.path.join(ROOT, "research", "wave26", "rt-bot-monday"); sys.path.insert(0, D)
import attack as A  # noqa: E402

BAD = []


def check(name, ok, info=""):
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f" -> {str(info)[:400]}"), flush=True)
    if not ok:
        BAD.append(name)


if __name__ == "__main__":
    out = subprocess.run([sys.executable, "-X", "utf8", os.path.join(D, "gates.py")], capture_output=True, text=True, cwd=ROOT).stdout
    free, off = out.split("pause file cut", 1)
    check("control: without a pause every account's gate lets the entry through", free.count("ENTRY GOES OUT") == 10, free)
    check("trading off: all five gates block, also when one of the bot's guards breaks", off.count("'paused'") == 10 and "GOES OUT" not in off, off)
    for n, w in (("gate_one", "one account's check breaks"), ("stood_one", "one account's state breaks")):
        r = A.run(n)[1]
        check(f"{w}: the other four are kept alive, he is told about that one", isinstance(r, dict) and len(r["alive"]) == 4 and r["told"] == ["atlas"], r)
    r = A.run("damaged_row")[1]
    check("a damaged row in the keep-alive's file: all five kept alive", isinstance(r, dict) and len(r["alive"]) == 5, r)
    r = A.run("state_lost_done")[1]
    check("the keep-alive's file is lost after the trades: never a second trade", isinstance(r, dict) and set(r["fills"].values()) == {2} and not r["open"], r)
    print("FAILED: " + "; ".join(BAD) if BAD else "all passed")
    raise SystemExit(1 if BAD else 0)
