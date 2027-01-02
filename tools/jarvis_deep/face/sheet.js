/* The sheets of the Claude-app JARVIS: YOUR TALKS, MY APPS, MEMORY, SETTINGS in one glass sheet, and the one question before anything leaves (confirm).
 * Everything of his goes in as text, never as markup. What a place cannot do (a voice, hands-free, an app) is not shown there. */
const D = document, R = D.documentElement, el = (t, c, x) => { const e = D.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const btn = (x, c, f) => { const b = el('button', 'fb ' + (c || ''), x); b.type = 'button'; b.addEventListener('click', f); return b; };
const TABS = [['talks', 'Talks'], ['made', 'Made'], ['apps', 'My apps'], ['memory', 'Memory'], ['settings', 'Settings']];
const when = (t) => { try { return new Date(t).toLocaleString('en-US', { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }); } catch (e) { return ''; } };

export function createSheets({ mind, voice, hands, talks, work, onAsk, onOpen, onChange }) {
  let box = null, back = null, shut = null;
  const close = (v) => { if (!box) return; box.remove(); box = null; R.removeAttribute('data-sheet'); const s = shut; shut = null; if (s) s(v); if (back && back.isConnected) try { back.focus({ preventScroll: true }); } catch (e) { /* gone */ } onOpen && onOpen(false); };
  addEventListener('keydown', (e) => { if (!box) return; if (e.key === 'Escape') { e.stopPropagation(); close(false); return; } if (e.key !== 'Tab') return; const L = [...box.querySelectorAll('button, a[href], input, textarea')].filter((x) => x.offsetParent && !x.disabled); if (!L.length) return; const i = L.indexOf(D.activeElement); if (e.shiftKey && i <= 0) { e.preventDefault(); L[L.length - 1].focus(); } else if (!e.shiftKey && i === L.length - 1) { e.preventDefault(); L[0].focus(); } }, true);
  function frame(title, tabs, on) {
    if (box) close(false); back = D.activeElement; box = el('div', 'fs'); box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-label', title); const p = el('div', 'fs-p'), h = el('div', 'fs-h'), x = el('button', '', '\u00D7'); x.type = 'button'; x.setAttribute('aria-label', 'Close'); x.addEventListener('click', () => close(false)); h.append(el('h2', '', title), x); p.append(h);
    if (tabs) { const t = el('div', 'fs-t'); for (const [id, n] of TABS) { if (id === 'made' && !(work && work())) continue; const b = btn(n, '', () => open(id)); b.setAttribute('aria-pressed', id === on ? 'true' : 'false'); t.append(b); } p.append(t); }
    const b = el('div', 'fs-b'); p.append(b); box.append(p); box.addEventListener('pointerdown', (e) => { if (e.target === box && tabs) close(false); }); D.body.append(box); R.setAttribute('data-sheet', ''); onOpen && onOpen(true); p.tabIndex = -1; p.focus({ preventScroll: true }); return b;
  }
  const row = (b, name, line, ...acts) => { const r = el('div', 'fr1'), t = el('div'); t.append(el('b', '', name)); if (line) t.append(el('small', '', line)); r.append(t); const a = el('div'); a.append(...acts.filter(Boolean)); r.append(a); b.append(r); return r; };
  const sw = (on, f) => { const b = btn(on ? 'On' : 'Off', on ? 'g' : '', async () => { b.disabled = true; try { await f(!on); } finally { open('same'); } }); b.setAttribute('role', 'switch'); b.setAttribute('aria-checked', on ? 'true' : 'false'); return b; };

  let at = 'settings';
  const PAGES = {
    made(b) { const w = work && work(); if (w) w.tiles(b, () => close(false)); else b.append(el('p', '', 'Not here yet.')); },
    async talks(b) {
      const m = mind(), L = m && m.history ? await m.history() : talks.list(); if (m && m.newTopic && L.length) { const f = el('div', 'fs-f'); f.append(btn('New talk', 'on', () => { m.newTopic(); close(false); onAsk({ fresh: 1 }); })); b.append(f); } if (!L.length) { b.append(el('p', '', 'Nothing yet. What you ask stays here, private to you.')); return; }
      for (const t of L.slice(0, 40)) { const r = el('button', 'ft1'); r.type = 'button'; r.append(t.q || t.text || '', el('small', '', `${when(t.t)} \u00B7 ${String(t.a || '').replace(/[*_`#|]/g, '').slice(0, 110)}`)); r.addEventListener('click', () => { close(false); onAsk({ show: t }); }); b.append(r); }
      const f = el('div', 'fs-f'); f.append(btn('Forget all talks', 'r', () => { confirm({ title: 'Forget all talks?', text: `${L.length} ${L.length === 1 ? 'talk' : 'talks'} on this device. They are gone for good.`, yes: 'Forget all', no: 'Keep them' }).then(async (y) => { if (y !== false) { talks.forget(); if (m && m.forgetHistory) await m.forgetHistory(); } open('talks'); }); })); b.append(f);
    },
    async apps(b) {
      const m = mind(), L = m && m.apps ? m.apps() : []; row(b, 'Claude', m && m.ready === 'claude' ? 'Ready, on your own plan. No key and no bill.' : m && m.ready === 'records' ? 'Not allowed yet: I answer from your records only. Ask anything and press Allow.' : 'Not here.');
      for (const a of L) row(b, a.name, a.what, a.toggle ? sw(!!a.on, () => a.toggle()) : null); b.append(el('p', '', ''), el('small', '', 'I read these only for a question about them. I never send an email: I write a draft and you press send.'));
    },
    async memory(b) {
      const m = mind(), M = m && m.memory; if (!M || M.ok === false) { b.append(el('p', '', 'My memory is not reachable here right now.')); return; } const f = el('form', 'fr1'), i = el('input'); i.type = 'text'; i.placeholder = 'Remember that ...'; i.setAttribute('aria-label', 'Something to remember'); i.maxLength = 300; const a = btn('Add', 'on', () => {}); a.type = 'submit'; f.append(i, a); f.addEventListener('submit', async (e) => { e.preventDefault(); if (!i.value.trim()) return; await M.add(i.value.trim()); open('memory'); }); b.append(f);
      const L = await M.list(); if (!L.length) b.append(el('p', '', 'Empty. Say "remember that ..." and it is here.')); for (const x of L) row(b, x.text || x.fact || String(x), x.t ? when(x.t) : '', btn('Forget', 'r', async () => { await M.remove(x.id != null ? x.id : x); open('memory'); })); if (L.length > 1 && M.clear) { const g = el('div', 'fs-f'); g.append(btn('Forget everything', 'r', async () => { await M.clear(); open('memory'); })); b.append(g); }
    },
    async settings(b) {
      const v = voice, c = (v && v.caps) || {};
      if (v && c.say) {
        row(b, 'His voice', c.say === 'claude' ? 'He talks while the words appear. Talk or tap to cut in.' : 'This place has only the device\u2019s own voice.', sw(!!v.on(), (x) => v.on(x))); const L = v.choices ? v.choices() : []; if (L.length > 1) { const r = row(b, 'Which voice', 'Tap one to hear it.'), w = el('div', 'fw'); for (const x of L) { const k = btn(x.name || x.id, '', () => { v.choose(x.id); v.say && v.say('At your service. This is how I sound.'); for (const y of w.children) y.setAttribute('aria-pressed', y === k ? 'true' : 'false'); }); k.setAttribute('aria-pressed', v.chosen === x.id ? 'true' : 'false'); if (x.note) k.title = x.note; w.append(k); } r.append(w); }
        if (v.rate) { const r = row(b, 'How fast he talks', ''), w = el('div', 'fw'); for (const [n, x] of [['Calm', .9], ['Normal', 1], ['Quick', 1.15], ['Fast', 1.3]]) { const k = btn(n, '', () => { v.rate(x); for (const y of w.children) y.setAttribute('aria-pressed', y === k ? 'true' : 'false'); }); k.setAttribute('aria-pressed', Math.abs(v.rate() - x) < .04 ? 'true' : 'false'); w.append(k); } r.append(w); }
      } else row(b, 'His voice', 'Not available here: the words are on the screen.');
      if (c.handsFree) { row(b, 'Hands-free talk', 'I listen again after each answer. Say "stop" or tap the core to end it.', sw(!!v.handsFree(), (x) => v.handsFree(x))); if (v.wake) row(b, '"Hey Jarvis"', 'I answer only when you say my name first.', sw(!!v.wake(), (x) => v.wake(x))); }
      else row(b, 'Talking to me', c.talk === 'dictation' ? 'Tap the core or hold the space bar, and talk. Tap again and I answer.' : c.talk === 'keyboard' ? 'Tap the core, then the microphone on your keyboard. I answer when you stop talking.' : 'Type your question.');
      row(b, 'Moving effects', R.dataset.motion === 'still' ? 'Everything stands still.' : 'Everything moves, also when the computer says "reduce motion".', sw(R.dataset.motion !== 'still', (x) => { if (window.OlyMotion) window.OlyMotion.set(!x); }));
      const h = hands && hands(); if (h && (h.button || h.state === 'can-install')) row(b, 'JARVIS on this computer', h.note || 'His own window, a key that calls him, and he can open, call, play and write things for you.', btn(h.state === 'can-open' ? 'Open' : 'Install', 'on', () => { h.install().then(() => open('same')).catch(() => {}); }));
      else if (h && h.state === 'installed') { row(b, 'On this computer', h.note || (h.keys ? `${h.keys} calls me from anywhere.` : 'I am installed here.'), h.allowed ? btn('Change', '', () => { if (h.allow) h.allow().then(() => open('same')); }) : btn('Allow', 'on', () => { h.allow().then(() => open('same')); })); const L = h.help ? h.help() : []; if (L.length) { const r = row(b, 'What to say', ''), w = el('div', 'fw'); for (const [x] of L) w.append(btn(x, '', () => { close(false); onAsk({ q: x }); })); r.append(w); } }
      const m = mind(), p = m && m.panels ? m.panels() : null; if (p && p.asof) b.append(el('p', '', ''), el('small', '', `Your records here are a copy. ${/^data/i.test(p.asof) ? p.asof : 'Taken ' + p.asof}.`));
    },
  };
  async function open(id) { const same = id === 'same'; if (same && !box) return; at = same ? at : PAGES[id] ? id : 'settings'; const y = same && box ? box.querySelector('.fs-b').scrollTop : 0, b = frame(at === 'made' ? 'Things I made' : TABS.find((t) => t[0] === at)[1], true, at), mine = at; try { await PAGES[at](b); } catch (e) { if (at === mine) b.append(el('p', '', 'This did not load. Close it and open it again.')); } if (y) b.scrollTop = y; onChange && onChange(); }

  /** the question before anything is sent, saved or started: false, or the text as he left it */
  function confirm({ title, text, yes, no, edit }) {
    return new Promise((ok) => { const b = frame(title || 'Shall I?', false); shut = (v) => ok(v === undefined ? false : v); let t; if (edit) { t = el('textarea'); t.value = text || ''; t.setAttribute('aria-label', 'The text, yours to change'); } else t = el('div', 'fs-pre', text || ''); const f = el('div', 'fs-f'); f.append(btn(no || 'No', '', () => close(false)), btn(yes || 'Yes', 'g', () => close(edit ? t.value.trim() || false : text || 'yes'))); b.append(t, f); });
  }
  return { open, confirm, close: () => close(false), get on() { return !!box; }, get at() { return box ? at : null; } };
}
