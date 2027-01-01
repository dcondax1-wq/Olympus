// DASH, one search over everything (2027-01-01): "search everything for gold". The pages (dash/index.json), what was tested and written down
// (jarvis/search-index.json: runs, write-ups, rejected ideas, words, events) and his own tasks, notes and dates on this device.
// His own things are only looked at here and shown to him: the answer is private as soon as one of them is in it. Nothing is sent.
//   mine(storage) -> [{ kind, text }]      match(list, q, rate) -> the ones that hold his words, best first
// Test: tests/test_p0101_dash_talk.mjs
import { bare, keys } from './pages.js';
const BOX = [['ren.planner.v2', 'Planner'], ['jarvis.assistant.v1', 'Note'], ['jarvis.memory.v1', 'Memory'], ['ren.personal.v1', 'Personal']];
const SECRET = /\b(?:pass ?(?:word|code|key)|pin|ssn|social security|cvv|routing|seed phrase|secret|token|api ?key|login)\b|\b(?:sk|gsk|ghp|AIza)[-_A-Za-z0-9]{8,}|\bAQ\.[\w.-]{20,}|\b\d{9,}\b/i;
const SAYS = /^(?:title|text|name|note|label|what|task|body)$/, NOT = /^(?:id|src|log|undo|trash|deleted|settings|kind|v|by|key|lock|sync|history)$/;
export function mine(box) {
  const out = [], seen = new Set(); let locked = false; try { locked = !!box.getItem('ren.personal.lock'); } catch (e) { return out; }
  for (const [key, kind] of BOX) {
    if (kind === 'Personal' && locked) continue; let v = null; try { v = JSON.parse(box.getItem(key) || 'null'); } catch (e) { v = null; }
    const walk = (x, d) => { if (!x || d > 6 || out.length > 3000) return; if (Array.isArray(x)) { x.forEach((y) => walk(y, d + 1)); return; } if (typeof x !== 'object' || x.deleted || x.hush) return;
      for (const k in x) { const y = x[k]; if (NOT.test(k)) continue; if (typeof y === 'string' && SAYS.test(k)) { const t = y.replace(/\s+/g, ' ').trim(), id = bare(t); if (t.length > 2 && t.length < 400 && !SECRET.test(t) && !seen.has(id)) { seen.add(id); out.push({ kind, text: t, done: !!(x.done || x.fired) }); } } else if (y && typeof y === 'object') walk(y, d + 1); } };
    walk(v, 0);
  }
  return out;
}
export function match(list, q, rate) { const K = [...new Set(keys(q))]; if (!K.length) return []; return list.map((x) => ({ ...x, c: rate(x.text, K) - (x.done ? 0.1 : 0) })).filter((x) => x.c > 0.8).sort((a, b) => b.c - a.c); }
