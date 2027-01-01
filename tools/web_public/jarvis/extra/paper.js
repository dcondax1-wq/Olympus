// PAPER (2027-01-01): one deal from the first email to the paid invoice. The thin side of core/tools_path.py: the engine knows where every deal stands and writes the words;
// this file puts them on the screen: one line, the letter or the paper in light, at most two buttons, the rest under More. Rules of the socket: ./index.js
// His own words reach the engine through jarvis/ideas.js (it asks the engine once for ideas, money and deals, also before a sentence is rewritten), so hear() here stays quiet.
// Nothing is sent: "Open in your mail" opens his own mail app with the words in it, and he presses send there. Every answer is private. Test: node tests/test_n0101_paper.mjs
export const PATH = /^(?:deal_(?!practice)|proposal_make$|business_set$|paper_show$|(?:invoice|agreement|quote|receipt)_make$|part_paid$)/;
const W = globalThis, say1 = (r) => String(r.say || '').trim(), DONE = /^(?:Shared|Saved|Copied|Open to print)/;

/** the engine's answer -> the reply of the page */
export function shape(r, OS) {
  if (r.visual) { delete r.items; delete r.draft; }          // the letter or the paper itself stands in front of him, not a list with its name or the page's own mail editor
  const L = r.letter || null, yes = !!(r.ask && r.mission), v = r.visual || null;
  return { text: r.paper && r.detail ? r.detail.split('\n\n')[0] : r.detail || say1(r), say: say1(r), intent: 'deal', src: 'core', did: r.did || r.tool || '', from: OS && OS.phone ? 'This phone' : 'This computer', private: true, links: [],
    apps: [], ...(L ? { copy: r.copy } : {}), follow: yes ? [] : r.follow || [], ...(v ? { visual: { from: 'Your deals, on this device', ...v } } : {}), ...(yes ? { pending: { summary: say1(r) } } : {}) };
}

/** the one or two buttons under an answer: "Fill the blanks" while something is missing, else his mail and Copy; after either one "I sent it". A paper: save or share, then "I sent it" */
export function after(r, OS, doc = W.document) {
  if (!doc || (!r.paper && !r.letter)) return; const ask = (t) => { if (W.JPAGE) W.JPAGE.show(t, null, false); };
  const btn = (cls, t, fn) => { const b = doc.createElement('button'); b.type = 'button'; b.className = cls; b.textContent = t; if (fn) b.addEventListener('click', () => fn(b)); return b; }, sent = () => btn('pri', 'I sent it', () => ask('I sent it'));
  const fill = (start) => () => { const f = doc.querySelector('#ask input, #ask textarea'), t = `${start.charAt(0).toUpperCase()}${start.slice(1).trimEnd()} `; if (!f) return; f.value = t; f.focus(); f.setSelectionRange(t.length, t.length); };
  const draw = () => setTimeout(async () => {
    const box = doc.querySelector('#ans .jacts'); if (!box) return; const put = (...B) => { box.textContent = ''; box.append(...B.filter(Boolean)); box.hidden = !box.children.length; W.dispatchEvent(new Event('resize')); };
    if (r.letter) {
      const L = r.letter, app = (r.apps || [])[0], blank = !L.saw && (L.blank || [])[0], out = () => setTimeout(() => put(sent()), 900);          // first the one thing he saw: until then there is nothing worth copying
      const open = () => { const a = doc.createElement('a'); a.className = 'jgo keep'; a.href = app.href; a.textContent = app.label; a.addEventListener('click', out); return a; };
      const copy = () => btn('keep', 'Copy', async (b) => { try { await W.navigator.clipboard.writeText(r.copy); b.textContent = 'Copied'; out(); } catch (e) { b.textContent = 'Open More to copy'; } });
      return put(blank ? btn('pri', 'Fill the blanks', fill(blank)) : null, app ? open() : null, app && !blank ? copy() : null);
    }
    const P = await import('../../renaissance/os/paper.js?v=2').catch(() => null); if (!P) return; const s = P.show(r.paper, box, OS, ask), B = [...s.querySelectorAll('.row button')], of = (t) => B.find((b) => t.test(b.textContent)), state = s.querySelector('.state'), gap = of(/^Fill/), save = of(/^Save/);
    const go = (b, cls) => b && btn(cls, b.textContent, () => b.click()); put(gap && go(gap, 'pri'), go(save, gap ? 'keep' : 'pri'));          // the sheet itself waits under More (renaissance/jarvis-few.js); its two first buttons do not
    if (state) new MutationObserver(() => { if (DONE.test(state.textContent)) put(sent(), go(save, 'keep')); }).observe(state, { childList: true, characterData: true, subtree: true });
  }, 0);
  W.addEventListener('jarvis:reply', draw, { once: true });
}
export function create() { return { hear: async () => null }; }
