// node only: the page's own day (NQ prices where NQ was recorded), exactly like shared/frame.js dayOf
const fs = require('fs'), M = require('../shared/model.js'), PL = require('../shared/planner_core.js'); if (!global.window) global.window = {}; for (const f of ['data', 'plans', 'nq_bars']) eval(fs.readFileSync(__dirname + '/../shared/' + f + '.js', 'utf8'));
const W = global.window, P = PL.open(W.FRONT_PLANS.doc, W.FRONT_PLANS.state), Q = W.MIX_NQ;
const dayOf = (id) => { const D = new M.Day(W.FRONT_DATA[id], P); for (const [s, o, h, l, c] of Q.bars[id] || []) { const b = D.bars[D.slot[s]]; if (b) { b.o = o; b.h = h; b.l = l; b.c = c; } } for (const s of Q.bad[id] || []) { const b = D.bars[D.slot[s]]; if (b) { b.v = b.micro; b.f = b.b = b.s = b.d = null; b.bad = true; } } return D; };
module.exports = { M, P, W, dayOf, days: Object.keys(W.FRONT_DATA).sort(), FACTS: require('./facts.js'), L: require('./logic.js') };
