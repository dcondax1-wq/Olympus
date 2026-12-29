"""STATE.md back to one first screen (lane "order", 2026-12-28).

    python3 -X utf8 research/night1228/order/state_trim.py            # show what would happen, change nothing
    python3 -X utf8 research/night1228/order/state_trim.py --apply    # do it (safe to run again on a newer STATE.md)

What stays: the title and the "how to start" lines, the FIRST SCREEN (live / waiting / next), every dated line of the last two days, the few
standing lines in STAND, the owner's two rule sections. Everything else goes to the top of docs/STATE_HISTORY.md, word for word, in its order.
The to-do list in the first screen is written from business/decisions.json "todo" on every run; the rest of the first screen is written once and
then belongs to whoever edits STATE.md. It stops without writing when a single line would be lost."""
import argparse, collections, datetime as dt, os, re, sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
from tools import board  # noqa: E402

A, Z, W = "<!-- first screen -->", "<!-- /first screen -->", "## Waiting on the owner (newest first; max 5)"
STAND = ("MONEY WORDS SETTLED", "RENEWING THE PAUSE", "PRIVACY (12-26)", "HELD UNTIL MON", "MEME LAB PAPER DESK", "AGENCY PRICES")
RULES = ("## Owner rule", "## Focus rule")
LIVE = """## Live now
- **Trading is OFF** (his words). Only the tiny 7-day keep-alive trades may run. Repo pause: until 2027-02-01. The PC's own pause ends Tue 01-05 and still has to be renewed.
- **The PC is silent** since Mon 12-28 03:56 ET. He traded all five accounts by hand on 12-28 (his word, not confirmed by the PC).
- **Next deadline:** keep-alive trades Thu 12-31 15:33 ET; hard last day Mon 01-04. Accounts and numbers: `python tools/board.py read`.
- **Site and JARVIS:** live, published from the cloud. **Kalshi:** paper only. **No new eval** until one is lost."""
NEXT = """## Next for Claude
1. PC back: `python3 tools/run_everything.py`, then renew its pause (`python3 research/ops/pause_keeper.py 2027-01-11 --once`), then land `night-1228-bot-ready` (after hours, flat, his yes on the practice first).
2. Kalshi paper clock from the cloud while the PC is off: weekdays 05:08 and 16:38 ET.
3. Night teams of 12-28: collect, land, publish, report (first lines below).

Older than two days: `docs/STATE_HISTORY.md` (newest on top). To shorten this file again: `python3 -X utf8 research/night1228/order/state_trim.py --apply`."""


def day_of(line, today):
    m = re.search(r"(?<![\d-])(?:20\d\d-)?(\d\d)-(\d\d)(?![\d-])", line[:110])
    if not m or not (1 <= int(m[1]) <= 12 and 1 <= int(m[2]) <= 31):
        return None
    try:
        d = dt.date(today.year, int(m[1]), int(m[2]))
    except ValueError:
        return None
    return d if d <= today + dt.timedelta(days=60) else d.replace(year=today.year - 1)


def waiting():
    return W + "\n" + "\n".join(f"{i}. {board.todo_text(x)}" for i, x in enumerate(board.todos() or [], 1)) + "\nThe list lives in `tools/web_public/business/decisions.json` (todo); Home shows the same one."


def split(text, today):
    """-> (head, screen or None, kept blocks, moved lines)"""
    screen = None
    if A in text and Z in text:
        i, j = text.index(A), text.index(Z) + len(Z)
        screen, text = text[i:j], text[:i] + text[j:].lstrip("\n")
    L, cut = text.split("\n"), today - dt.timedelta(days=2)
    k = next((i for i, x in enumerate(L) if x.startswith(("- ", "## ", "Updated 20"))), len(L))
    head, keep, moved, stay, section, top = L[:k], [], [], False, "", True
    for x in L[k:]:
        if x.startswith("## "):
            top, section, stay = False, x, x.startswith(RULES)
        elif x.startswith("Updated 20"):
            top, stay = False, False
        elif top and x.startswith("- "):
            d = day_of(x, today)
            stay = d is None or d >= cut or any(s in x[:90] for s in STAND)
        (keep if stay else moved).append(x)
    return head, screen, keep, moved


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--today", help="YYYY-MM-DD (default: today in New York)")
    ap.add_argument("--state", default=os.path.join(ROOT, "STATE.md"))
    ap.add_argument("--history", default=os.path.join(ROOT, "docs", "STATE_HISTORY.md"))
    o = ap.parse_args()
    today = dt.date.fromisoformat(o.today) if o.today else dt.datetime.now(ZoneInfo("America/New_York")).date()
    old, hist = (open(p, encoding="utf-8", newline="").read() for p in (o.state, o.history))
    head, screen, keep, moved = split(old, today)
    if screen is None:
        screen = "\n\n".join([A + "\n" + LIVE, waiting(), NEXT]) + "\n" + Z
    else:                                                   # only the to-do list is ours after the first run
        screen = re.sub(re.escape(W) + r"\n.*?(?=\n\n## |\n" + re.escape(Z) + ")", lambda m: waiting(), screen, flags=re.S)
    txt = "\n".join(moved).strip("\n")
    keep_t = re.sub(r"\n{3,}", "\n\n", "\n".join(keep)).strip("\n")
    new = "\n".join(head).rstrip("\n") + "\n\n" + screen + "\n\n" + keep_t + "\n"
    if txt:
        hist = f"## {today}: lines moved from STATE.md by research/night1228/order/state_trim.py (word for word, in their order)\n\n{txt}\n\n" + hist
    want = collections.Counter(x for x in (old.split(A)[0] + old.split(Z)[-1] if A in old and Z in old else old).split("\n") if x.strip())
    have = collections.Counter(x for x in (new + "\n" + hist).split("\n"))
    lost = [x[:120] for x, n in want.items() if have[x] < n]
    n = new.count("\n")
    print(f"STATE.md {old.count(chr(10))} -> {n} lines, {len(old.encode()):,} -> {len(new.encode()):,} bytes; {len([x for x in moved if x.strip()])} lines to the history; lost: {len(lost)}")
    if lost:
        print("STOP, nothing written:", lost[:3])
        return 1
    if n >= 120:
        print("still 120 lines or more: shorten the newest entries by hand")
    if o.apply:
        for p, t in ((o.state, new), (o.history, hist)):
            with open(p + ".tmp", "w", encoding="utf-8", newline="") as fh:
                fh.write(t)
            os.replace(p + ".tmp", p)
        print("written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
