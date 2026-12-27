/* node shared/build_nq.js -> shared/nq_bars.js
   data.js draws its candles from data/NQ_5m.csv, which holds the MICRO contract (MNQ) since October (data/SEAMS.md); bought and sold were recorded on the big contract (NQ).
   The two differ by a point or so (Dec 23, 9:40 AM: 27,803.50 against 27,802.50). On Dec 22 and 23, where the NQ trades themselves were recorded (9:30 AM on), the page shows
   the NQ candle: candle, big price and sentence then come from one contract, the one on the owner's own chart. Source: the candle reader's recorded bars.
   Left alone: Nov 20 and 25 (ATLAS's trades were worked out on the file, prices there are lifted by the contract step) and any candle more than 2.5 points off at the open or close.
   BAD = recorded candles that do not belong to their own 5 minutes: Nov 20, 3:55 PM runs past 4:00 (it reaches 25,566, the candle's high was 25,446.75). Never put into words. */
const fs = require('fs'), path = require('path'); global.window = globalThis; const M = require('./model.js'); require('./data.js');
const CR = require('./brain/reader.js').load(require('./brain/history.json')), out = {}, bad = {};
for (const day of Object.keys(FRONT_DATA)) { const D = new M.Day(FRONT_DATA[day], null), m = new Map(CR.day(day).map((r) => [r.t, r])), L = out[day] = [], X = bad[day] = []; let n = 0;
  for (const b of D.bars) { const r = m.get(b.t); if (!r || !r.flow || !b.f) continue; if (r.flow.b !== b.b || r.flow.s !== b.s) throw Error(day + ' ' + M.hm(b.t) + ' bought / sold differ'); n++; const oc = Math.max(Math.abs(r.o - b.o), Math.abs(r.c - b.c)), hl = Math.max(Math.abs(r.h - b.h), Math.abs(r.l - b.l));
    if (oc > 15 || hl > 15) X.push((b.t - D.t0) / 300); if (day < '2026-12-01' || oc > 2.5 || hl > 5 || !(oc + hl)) continue; L.push([(b.t - D.t0) / 300, r.o, r.h, r.l, r.c]); }
  console.log(day, 'recorded', n, 'NQ candles used', L.length, 'bad', X.map((i) => M.hm(D.t0 + i * 300)).join(' ') || 'none'); }
fs.writeFileSync(path.join(__dirname, 'nq_bars.js'), '/* made by build_nq.js: [slot, open, high, low, close] of the NQ contract where it differs from data.js; bad = recorded candles that ran past their own 5 minutes */\nwindow.MIX_NQ=' + JSON.stringify({ bars: out, bad }) + ';\n');
