// Facts in, danger points and plain reasons out. The same sums as score.py; memelab/tests/test_safe.py runs both on the same coins.
// import { score } from './score.js';  score(facts, rules)   rules = the parsed rules.json
// The texts hold no web text (no coin names), but set them with textContent anyway.
const num = v => typeof v === 'number' && Number.isFinite(v);
const known = (v, tiers) => tiers[0].op === 'is' ? typeof v === 'boolean' : num(v);
const hit = (v, t) => t.op === 'is' ? v === t.v : t.op === 'gte' ? v >= t.v : v < t.v;

function fill(say, v) {
  if (!num(v)) return say;
  const whole = String(Math.floor(v + 0.5)).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  return say.replaceAll('{$}', () => '$' + whole).replaceAll('{v}', () => whole);
}

export function score(facts, r) {
  const reasons = [], passed = [], unchecked = [];
  let total = 0, doubt = 0;
  for (const rule of r.rules) {
    const v = facts[rule.fact];
    if (!known(v, rule.tiers)) {
      unchecked.push(rule.label);
      doubt += r.doubt[rule.fact] || 0;
      continue;
    }
    const t = rule.tiers.find(x => hit(v, x));
    if (!t) { passed.push(rule.label); continue; }
    total += t.points;
    reasons.push({ id: rule.id, group: rule.group, points: t.points, text: fill(t.say, v) });
  }
  reasons.sort((a, b) => b.points - a.points);
  const s = Math.min(r.cap, total + Math.min(r.doubt_cap, doubt));   // not knowing alone can never reach "high danger"
  let level = r.levels.find(x => s >= x.at);
  const unknown = Object.keys(r.doubt).filter(k => !known(facts[k], r.rules.find(x => x.fact === k).tiers)), thin = unknown.length;
  const blind = level.id === 'none' && unknown.includes('cannot_sell');   // nobody tested a sale: "no red flag found" would be too kind
  if (s < r.flag_at && (blind || thin >= r.thin.unchecked)) level = r.thin;
  return {
    score: s, level: level.id, say: level.say, flagged: s >= r.flag_at, points: total, reasons, passed, unchecked,
    checked: r.rules.length - unchecked.length, total: r.rules.length,
    doubt: unchecked.length ? r.doubt_say.replace('{names}', () => unchecked.join(', ').toLowerCase()) : '',
  };
}
