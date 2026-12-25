// node research/design/chart-1225/live/make_sample.js: the last recorded session in the exact state() shape, for looks opened from a plain folder.
const fs = require('fs'), path = require('path'), NQ = path.join(__dirname, '../../../../tools/web_public/nq');
const C = require(path.join(NQ, 'chartdata.js'));
const read = (u) => { try { return JSON.parse(fs.readFileSync(path.join(NQ, u), 'utf8')); } catch (e) { return null; } };
const d = C.create({ storage: null, fetch: (u) => { const j = read(u); return Promise.resolve({ ok: !!j, status: j ? 200 : 404, json: async () => j }); } });
d.subscribe((s) => { fs.writeFileSync(path.join(__dirname, 'sample_day.js'), 'window.CHART_SAMPLE = ' + JSON.stringify(s) + ';\n'); console.log(s.day, s.bars.length, 'bars', s.words); d.stop(); });
d.start();
