"""pythonw keep.py   Windows: starts the core at sign-in without a window and starts it again if it ever stops (on the Mac launchd does this)."""
import os, pathlib, subprocess, sys, time
HOME, APP = pathlib.Path(os.environ.get("OLYMPUS_HOME") or pathlib.Path.home() / ".olympus"), pathlib.Path(__file__).resolve().parents[2]


def main(rounds=None, pause=10):
    log = HOME / "core.log"
    while rounds is None or rounds > 0:
        if log.is_file() and log.stat().st_size > 2_000_000: log.replace(HOME / "core.old.log")
        with open(log, "ab") as f: subprocess.run([sys.executable, "-m", "core"], cwd=APP, stdin=subprocess.DEVNULL, stdout=f, stderr=f, env={**os.environ, "OLYMPUS_SITE": str(HOME / "none")}, creationflags=0x08000000 if os.name == "nt" else 0)
        time.sleep(pause); rounds = rounds and rounds - 1


if __name__ == "__main__": main()
