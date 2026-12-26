// build_history.py's helper: runs reader.js's own rules over every candle since 2021, so the history and the page can never use two rules.
// node classify_all.js in.json out.json   in = {sessions: [{t0, bars: [[t,o,h,l,c,b,s]...], levels, med}]}
const fs = require('fs'), CR = require('./reader.js'), S = JSON.parse(fs.readFileSync(process.argv[2])).sessions;
const code = (r) => CR.KINDS.indexOf(r.kind) * 3 + r.dir + 1;
fs.writeFileSync(process.argv[3], JSON.stringify(S.map((s) => {
  const mk = (flow) => ({ t0: s.t0, levels: s.levels, med: s.med, bars: s.bars.map((x) => ({ t: x[0], o: x[1], h: x[2], l: x[3], c: x[4], ...(flow && x[5] != null ? { b: x[5], s: x[6] } : {}) })) });
  const a = mk(false), out = a.bars.map((_, i) => code(CR.read(a, i))); if (!s.bars.some((x) => x[5] != null)) return [out];
  const f = mk(true); return [out, f.bars.map((x, i) => (x.b == null ? null : code(CR.read(f, i))))];
})));
