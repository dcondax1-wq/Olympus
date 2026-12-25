/* The grain, plans: the plan lane's file (nq/mockups.json, read through its planner_core.js) in the shape the drawing needs. No screen, runs in node.
   The rules look at closed 5-minute bars, so a plan changes only when a bar closes. What the price did inside a bar (the second it
   went through a level or reached the goal) comes from the 1-minute path and only moves the light, never the words or the numbers. */
(function (root) {
  'use strict';
  const G = root.GRAIN || require('./core.js'), PL = root.PLANNER || require('./planner_core.js');
  const REFUSED = ['deep', 'nogoal'], TURNED = ['signal', 'no.body', 'no.idm', 'no.div'];
  function open(doc) {
    const P = PL.open(doc, null), kinds = doc.kinds;
    /* everything fixed about the session's plans; asked once a day */
    function list(D) {
      if (D.plans) return D.plans; const off = D.day.utc; D.stepT = P.day(D.day.day).flatMap(q => q.steps.map(s => s.t - off));
      return D.plans = P.day(D.day.day).filter(q => !q.tEnd || q.tEnd - off > D.t0).map(q => {
        const dr = q.side === 'long' ? 1 : -1, w = t => t == null ? null : t - off, st = q.steps.map(s => ({ t: w(s.t), c: s.code })), sw = st.find(s => /swept|deep|nogoal/.test(s.c)) || st.find(s => TURNED.includes(s.c)), tn = st.find(s => TURNED.includes(s.c));
        const m = { id: q.id, kind: q.kind, dr, level: q.px, name: q.level, t0: w(q.t0), tOn: w(q.tOn), tEnd: w(q.tEnd), end: q.state, final: q, tSwept: null, tReclaim: null, tHit: null };
        if (sw && sw.t - 300 >= D.t0) { const t = G.firstTouch(D, sw.t - 300, m.level - dr * .25, -dr); if (t !== null && t <= sw.t) { m.tSwept = sw.t - 300; m.tCross = t; if (tn) m.tReclaim = tn.t; } }
        if (m.tOn) { m.tHit = m.tEnd; const lost = q.x === q.stop - dr * .25, won = q.x === q.target; if (won || lost) { const t = G.firstTouch(D, m.tOn, won ? q.target : q.stop, won ? dr : -dr); if (t !== null && t < m.tEnd) m.tHit = t; } }
        return m;
      });
    }
    /* the plans as they stand at T (New York wall time), oldest first */
    function at(D, T, price) {
      const M = list(D), k = D.stepT.filter(t => t <= T).length; if (D.nowK !== k) { D.nowK = k; D.now = new Map(P.day(D.day.day, T + D.day.utc).map(q => [q.id, q])); } const now = D.now, out = [];   // words change only when a step does
      for (const m of M) {
        const hit = m.tHit && T >= m.tHit, q = hit ? m.final : now.get(m.id); if (!q) continue;
        const o = { m, q, dr: m.dr, level: m.level, state: q.state, entry: q.entry, stop: q.stop, target: q.target, risk: q.risk, win: q.win, say: q.when, hist: q.hist, exact: q.tOn != null, refused: REFUSED.includes(q.code), swept: !!m.tCross && T >= m.tCross };
        if (q.code === 'signal') o.exact = true;
        if (['won', 'lost', 'cancelled'].includes(q.state)) o.since = T - (hit ? m.tHit : m.tEnd);
        o.ext = o.exact ? o.stop + m.dr * .25 : o.swept ? G.extreme(D, m.tCross, T, m.dr) : o.stop + m.dr * 5;
        o.near = Math.max(0, 1 - Math.abs(price - m.level) / 60); out.push(o);
      }
      return out;
    }
    const cash = v => (v < 0 ? '-$' : '$') + Math.abs(Math.round(v));
    const odds = (h, k) => `${kinds[k].name}: won ${h.won} of ${h.n} since ${h.since.slice(0, 4)}, about ${cash(h.avg)} a trade after costs.`;
    return { list, at, odds };
  }
  root.GRAIN_PLANS = open; if (typeof module !== 'undefined') module.exports = open;
})(typeof window !== 'undefined' ? window : globalThis);
