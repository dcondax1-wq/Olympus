/* the page's own day in node: data.js with the NQ candles laid over it, as frame.js does */
global.window = globalThis; const S = '../shared/'; const M = require(S + 'model.js'); globalThis.FrontModel = M; require(S + 'data.js'); require(S + 'plans.js'); require(S + 'nq_bars.js');
const P = require(S + 'planner_core.js').open(FRONT_PLANS.doc, FRONT_PLANS.state), CR = require(S + 'brain/reader.js').load(require(S + 'brain/history.json')), D = {};
const dayOf = (id) => { if (D[id]) return D[id]; const d = D[id] = new M.Day(FRONT_DATA[id], P); for (const [s, o, h, l, c] of MIX_NQ.bars[id] || []) Object.assign(d.bars[d.slot[s]], { o, h, l, c }); for (const s of MIX_NQ.bad[id] || []) { const b = d.bars[d.slot[s]]; b.v = b.micro; b.f = b.b = b.s = b.d = null; b.bad = true; } return d; };
const at = (id, t) => dayOf(id).d0 + Math.floor(t / 100) * 3600 + t % 100 * 60; require('./data.js'); module.exports = { M, P, CR, dayOf, at, L: require('./logic.js') };
