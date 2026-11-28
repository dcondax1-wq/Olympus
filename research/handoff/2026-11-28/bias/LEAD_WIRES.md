# LEAD_WIRES (team-biascard) - BIAS MACHINE card + page

New: `tools/bias_build.py` (builder, ~3 s, reads data/NQ_5m.csv), `tools/web_public/nq/bias.json` (first build, call for Mon 2026-11-30),
`nq/biascard.js` + `nq/biascard.css` (card), `nq/bias.html` (full page), `tests/test_bias_card.py`. No existing file edited.
Rules are a clearly labelled PLACEHOLDER (daily trend, overnight direction, overnight liquidity taken); bias.json has `placeholder:true` and the card says
"Not a trade signal until research proves it". `tools/bias_machine.py` (branch team-bias) did not exist: when it lands, `bias_build.py` already tries `import bias_machine`
but still uses the placeholder rules; wire its output into `build()` (keep the same JSON keys: day, bias, conf, reasons[name,says,weight,why], draw{level,name,side,pts}, made, track.last20{hit,n,days}).
Record = last 20 sessions, the placeholder rule vs RTH open->close, neutral days not counted (4 of 6 right now: tiny sample, say so).

1. **NQ home**: in `nq/index.html` add `<link rel="stylesheet" href="biascard.css?v=1">` and `<script defer src="biascard.js?v=1"></script>`. The script mounts a section right under `#chartCard` by itself (hidden until bias.json loads). Optional: add a `Bias` link to the header tags / `#jump` nav pointing to `bias.html`.
2. **Nightly run** (cloud, after the NQ_5m refresh): `python tools/bias_build.py` (atomic write of `nq/bias.json`).
3. **sw.js**: precache `nq/biascard.js?v=1`, `nq/biascard.css?v=1`, `nq/bias.html`; keep `nq/bias.json` network-first.
4. **build_web_dashboard.py**: copy the 4 nq files above (+ bias.json) if it lists nq files by name.
5. **tests/suite_map.py / run_area nq**: map `tests.test_bias_card` to `tools/bias_build.py`, `nq/biascard.js`, `nq/biascard.css`, `nq/bias.html`.
Checked by hand (node playwright, 390 px): 0 texts under 12 px, no sideways scroll, 3 chips + gauge, mounts under #chartCard. Python playwright is missing here, so the test's browser part skips; the builder part passes.
