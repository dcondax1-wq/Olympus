"""P&L calendar core (team-pnlcal): real 'at' trades only, CME days, keep-alive marks, month stats. No network.
    python -X utf8 -m tests.test_pnlcal
"""
import json, os, subprocess, sys, tempfile

JS = os.path.abspath("tools/web_public/nq/pnlcal.js")
T = r'''
import { collect, allDays, monthGrid, stats, cmeDay, usd } from "%s";
const ok = (c, m) => { if (!c) { console.log("FAIL " + m); process.exit(1); } };
const d = (s) => Date.parse(s) / 1000;
const lite = { mf: { a: [{ id: "z", nm: "Zlarior 50K" }] }, at: { a: [
  { id: "z", tr: [[d("2026-11-02T15:00:00Z"), d("2026-11-02T16:00:00Z"), 1, 2, 1, 1, 1, "TARGET", 300, 2],
                  [d("2026-11-03T15:00:00Z"), d("2026-11-03T16:00:00Z"), -1, 2, 1, 1, 1, "STOP", -120, -1],
                  [d("2026-11-04T15:00:00Z"), d("2026-11-04T16:00:00Z"), 1, 2, 1, 1, 1, "TARGET", 100, 1],
                  [d("2026-11-05T15:00:00Z"), d("2026-11-05T15:02:00Z"), 1, 1, 1, null, null, "FLAT", 0, null],
                  [d("2026-11-06T15:00:00Z"), null, 1, 2, 1, 1, 1, null, null, null]] },
  { id: "blitz_paper", tr: [[d("2026-11-02T15:00:00Z"), d("2026-11-02T16:00:00Z"), 1, 1, 1, 1, 1, "T", 999, 1]] } ] } };
const a = collect(lite);
ok(a.length === 1 && a[0].name === "Zlarior 50K", "paper account excluded, name from mf");
ok(a[0].days.size === 4, "open trade not a day");
ok(a[0].days.get("2026-11-05").ka === 1, "keep-alive marked");
ok(cmeDay(d("2026-11-02T23:30:00Z")) === "2026-11-03", "after 18:00 ET is the next CME day");
const s = stats("2026-11", allDays(a));
ok(s.total === 280 && s.win === 2 && s.loss === 1 && s.days === 3, "totals " + JSON.stringify(s));
ok(s.best.usd === 300 && s.worst.usd === -120, "best/worst");
ok(s.streak === 1 && s.kind === "W", "streak ignores the $0 keep-alive day: " + JSON.stringify(s));
const g = monthGrid("2026-11", allDays(a));
ok(g.every((w) => w.length === 7) && g[0][6].day === "2026-11-01", "grid Mon first (Nov 1 2026 is a Sunday)");
ok(usd(-120) === "-$120" && usd(1234) === "$1,234", "usd");
console.log("OK");
''' % JS

def main():
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "t.mjs"); open(p, "w").write(T)
        r = subprocess.run(["node", p], capture_output=True, text=True)
        print(r.stdout + r.stderr)
        src = open(JS, encoding="utf-8").read()
        assert "innerHTML" not in src and "fetch(" not in src, "textContent only, nothing fetched"
        css = open(JS.replace(".js", ".css"), encoding="utf-8").read()
        import re
        assert not [m for m in re.findall(r"font-size:\s*(\d+)px", css) if int(m) < 12], "text >= 12 px"
        return r.returncode
if __name__ == "__main__":
    sys.exit(main())
