"""The wall: what JARVIS never touches on the PC, whatever he is asked. The trading bot, NinjaTrader, their files, their start files, their settings.

Known by NAME (a file, folder or program called like them) and by WHAT IT IS (a folder that holds server.py and, in engine, its NinjaTrader part is the bot, whatever its name).
wall() puts this in front of every file tool of the engine, not only the ones of the PC: all of them go through tools_mac.inside()."""
import functools, os, pathlib, re

NAME = re.compile(r"ninja\s*_?-?trader|nq[ _-]?liquidity|(?:start|stop|restart)[ _-]?bots?\b|^le[ _-]*(?:start|stop)\b|keep[ _-]?alive|trading_off|live_model|olympus_backup|^(?:arm|go_live|quick_arm)\w*\.bat$|old desktop back", re.I)
PROGRAM = re.compile(r"ninja\s*_?-?trader|nq[ _-]?liquidity|\bbots?\b|start_?bot|\btradovate\b|\brithmic\b", re.I)
SAY = "That belongs to the trading bot or NinjaTrader. I never touch those."


@functools.lru_cache(maxsize=4096)
def _home(d):
    d = pathlib.Path(d)
    try: return (d / "server.py").is_file() and any(x.is_file() for x in (d / "engine").glob("[nN]inja[tT]rader*.py"))
    except OSError: return False


def off(path):
    """is this the bot's or NinjaTrader's: the thing itself, or anything inside one of their folders"""
    p = pathlib.Path(path); own = os.environ.get("LOCALAPPDATA")
    if own and p.is_relative_to(pathlib.Path(own) / "Olympus"): return True                                          # the bot's helpers and the desktop's state
    return any(NAME.search(x) for x in p.parts) or any(_home(str(q)) for q in (p, *p.parents))


def holds(folder, cap=4000):
    """does this folder have one of them somewhere inside? (before a whole folder is packed or moved)"""
    n = 0
    for d, dirs, files in os.walk(folder):
        if off(d) or any(NAME.search(x) for x in files): return True
        if (n := n + 1) > cap: return True                                                                         # too big to be sure
    return False


def wall():
    """once per process, on the PC only: the engine's one door for files refuses them too, and so does every tool that names one"""
    from .. import tools, tools_mac as M
    from ..tools import Refused
    if getattr(M.hidden, "wall", False): return
    was = M.hidden
    def hidden(p, root): return was(p, root) or off(p)
    hidden.wall = True; M.hidden = hidden
    if "ninja" not in M.NEVER.pattern: M.NEVER = re.compile(M.NEVER.pattern.rstrip().removesuffix(")$") + r"|.*ninja[\ _-]*trader.*|nq[_-]?liquidity.*|(?:start|stop)_bot.*|olympus_backup.*)$", M.NEVER.flags)
    def guard(name, args, mission):
        for v in args.values() if isinstance(args, dict) else ():
            for x in v if isinstance(v, list) else [v]:
                if not isinstance(x, str): continue
                if name.startswith("app_") and PROGRAM.search(x): raise Refused(SAY, "denied")
                if len(x) < 1000 and re.match(r"(?:[A-Za-z]:)?[\\/]|~", x) and off(pathlib.Path(x).expanduser()): raise Refused(SAY, "denied")
    guard.wall = True; tools.GUARDS[:] = [g for g in tools.GUARDS if not getattr(g, "wall", False)] + [guard]
