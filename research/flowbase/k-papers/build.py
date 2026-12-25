"""Lane k-papers. One command, about a second, no network:
    python -X utf8 research/flowbase/k-papers/build.py [--smoke]
Checks papers.psv and findings.jsonl, writes PAPERS.md, prints our cost in basis points at the last NQ price. --smoke checks, writes nothing.
Exit 1 when anything is wrong."""
import json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, "..", "..", ".."))
AREAS = [("book", "The order book and order flow"), ("speed", "The speed race"), ("impact", "How size moves price"), ("fills", "Fills and costs"),
         ("levels", "Levels and stops"), ("bars", "Rules from price bars, mostly on NQ"), ("clock", "The clock and the auctions"), ("news", "News"),
         ("options", "Options and forced flow"), ("size", "How big the move will be"), ("cross", "Other markets"), ("spoof", "Fake orders"),
         ("ai", "Machine learning"), ("people", "Traders, prop rules, and how effects die")]
READ = {"part": "read", "abstract": "abstract only", "title only": "title only"}
REGIONS = set("tape book levels options clock cross fills risk mind news data memory".split())
KEYS = "id region claim grade status market n effect so_what money source asof".split()


def papers():
    rows = [l.split("|") for l in open(os.path.join(H, "papers.psv"), encoding="utf-8").read().splitlines()]
    head, out, err, seen = rows[0], [], [], set()
    for i, r in enumerate(rows[1:], 2):
        if len(r) != len(head): err.append(f"papers.psv line {i}: {len(r)} fields"); continue
        p = dict(zip(head, r)); out.append(p)
        if p["area"] not in dict(AREAS) or p["read"] not in READ or not p["link"].startswith("https://") or not all(p.values()): err.append(f"papers.psv line {i}: bad or empty field")
        if p["link"] in seen: err.append(f"papers.psv line {i}: link used twice")
        seen.add(p["link"])
    return out, err


def findings():
    err, ids = [], set()
    rows = [json.loads(l) for l in open(os.path.join(H, "findings.jsonl"), encoding="utf-8") if l.strip()]
    for r in rows:
        w = r.get("id")
        if list(r) != KEYS: err.append(f"{w}: keys"); continue
        if w in ids or not re.fullmatch(r"k-papers-\d\d", w): err.append(f"{w}: id")
        ids.add(w)
        if len(r["claim"]) >= 180 or r["region"] not in REGIONS or r["grade"] not in "ABCD" or r["status"] not in ("kept", "rejected", "waiting", "known") \
           or r["market"] not in ("NQ", "ES", "stocks", "crypto", "china", "general"): err.append(f"{w}: value")
        if (r["grade"] == "D") != (r["status"] == "rejected"): err.append(f"{w}: D goes with rejected")
        if not r["source"].startswith("http") and not os.path.exists(os.path.join(ROOT, r["source"])): err.append(f"{w}: source")
    if not 8 <= len(rows) <= 60: err.append(f"{len(rows)} findings, need 8 to 60")
    return rows, err


def cost():
    with open(os.path.join(ROOT, "data", "NQ_5m.csv"), "rb") as f:
        head = f.readline().decode().strip().lower().split(","); f.seek(-400, 2); last = f.read().decode().strip().splitlines()[-1].split(",")
    px = float(last[head.index("close")]); usd = 1.90 + 2 * 0.50                     # one MNQ round trip: fees + one tick on each fill
    return px, usd, usd / 2 / px * 1e4, px * 1e-4 * 2


def table(ps):
    new = sum(p["new"] == "1" for p in ps); full = sum(p["read"] == "part" for p in ps)
    o = [f"# The papers: {len(ps)} on order flow and what is around it", "",
         f"Made by `build.py` from `papers.psv`. {new} are new next to `research/orderflow/LITERATURE.md`; the other {len(ps) - new} were listed there from memory and now carry checked numbers.",
         f"**read** = the text was open and we read the parts that hold the numbers ({full}). **abstract only** = only the summary could be opened. **title only** = not even that, no result is claimed.",
         "Numbers from stocks, crypto and FX teach the method. None of them is an NQ result.", ""]
    for k, name in AREAS:
        o += [f"## {name}", "", "| paper | market | horizon | claim | size after costs | does it fade? | can we test it? | how read |", "|---|---|---|---|---|---|---|---|"]
        o += [f"| [{p['title']}]({p['link']}), {p['authors']} {p['year']} | {p['market']} | {p['horizon']} | {p['claim']} | {p['after_costs']} | {p['fades']} | {p['test_here']} | {READ[p['read']]} |"
              for p in ps if p["area"] == k] + [""]
    return "\n".join(o)


def main():
    ps, e1 = papers(); fs, e2 = findings(); px, usd, bp, one = cost()
    print(f"{len(ps)} papers ({sum(p['new'] == '1' for p in ps)} new), {len(fs)} findings; NQ {px:,.0f}: round trip ${usd:.2f} a micro = {bp:.2f} bp; 1 bp = ${one:.2f}")
    for x in e1 + e2: print("ERROR", x)
    if not (e1 + e2) and "--smoke" not in sys.argv: open(os.path.join(H, "PAPERS.md"), "w", encoding="utf-8", newline="\n").write(table(ps))
    return 1 if e1 + e2 else 0


if __name__ == "__main__": sys.exit(main())
