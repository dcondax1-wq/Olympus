/* Videos: paste links, Google watches them, each becomes a note in Obsidian. mount(el, OS). The work is core/tools_video.py; this only shows it and hands over what he types. */
import { button, line } from './parts.js?v=1';
import { box, field, p } from './today.js?v=3';
const CSS = `.vd-top{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px 28px;margin:22px 0 6px}.vd-top b{display:block;font-size:clamp(26px,3.4vw,40px);font-weight:600;letter-spacing:-.03em;line-height:1.1}.vd-top span{font-size:15px;color:var(--ink3)}.vd-bar{height:6px;border-radius:3px;background:var(--fill2);overflow:hidden;margin:14px 0 26px}.vd-bar i{display:block;height:100%;background:var(--a)}
.vd textarea{display:block;width:100%;min-height:92px;padding:14px 18px;border-radius:18px;border:1px solid var(--line);background:var(--fill);color:var(--ink);font:inherit;resize:vertical}.vd label{display:block;font-weight:600;margin:0 0 8px}.vd .acts{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 0}.vd .btn{min-height:44px}.vd .acts input{flex:1 1 180px;height:44px;padding:0 18px;border-radius:22px;border:1px solid var(--line);background:var(--fill)}
.vd .row .acts{margin:0;flex-wrap:nowrap}.vd a{color:var(--ink)}.vd-say{min-height:24px;margin:18px 0;font-weight:500;white-space:pre-line}.vd .ask{max-width:none}.vd .ask a{white-space:nowrap}@media(max-width:600px){.vd-top{gap:8px 14px}.vd .body{padding-top:20px!important}}`;

export function mount(el, OS) {
  const css = document.createElement('style'); css.textContent = CSS; el.classList.add('vd');
  const say = p(''), top = box('div'), keys = box('section'), add = box('form'), lists = box('div'), now = box('section'), ask = box('section', 'Ask the videos'), found = box('div'); say.className = 'vd-say'; say.setAttribute('role', 'status');
  let S = null; const run = async (tool, args) => { const r = await OS.run(tool, args); say.textContent = r.say; await draw(); return r; };
  const link = (text, to) => { const a = document.createElement('a'); a.textContent = text; a.href = to; a.target = '_blank'; a.rel = 'noopener'; return a; };

  const ta = document.createElement('textarea'), la = document.createElement('label'), sub = document.createElement('input'), go = button('Watch', async () => { if (!ta.value.trim()) return ta.focus(); say.textContent = 'Looking them up.'; const r = await run('video_add', { links: ta.value, subject: sub.value.trim() }); if (r.ok) ta.value = ''; }, 'main'), row = box('div', '', sub, go);
  la.textContent = 'YouTube links, one or a hundred. A playlist or channel works too.'; la.htmlFor = ta.id = 'vlinks'; ta.spellcheck = false; ta.placeholder = 'Paste them here'; sub.placeholder = 'Subject (optional)'; sub.setAttribute('aria-label', 'Subject, if you want one'); row.className = 'acts'; add.append(la, ta, row, lists); lists.className = 'acts'; add.onsubmit = (e) => { e.preventDefault(); go.click(); };
  ask.append(field('What do you want to know from the videos?', 'Pricing, cold calls, drawdown', 'Ask', async (about) => { const r = await OS.run('video_said', { about }); found.replaceChildren(p((r.say || '').split('\n')[0]), ...(r.rows || []).map((x) => line(x.text, [x.title, x.channel, x.at, x.claimed && 'said without proof'].filter(Boolean).join(' · '), link('Watch', x.url)))); }), found);

  const old = () => { try { const j = JSON.parse(localStorage.getItem('jarvis.smart') || '{}'); return (localStorage.getItem('lit.videos.key') || (j.keys && j.keys.gemini) || '').trim(); } catch (e) { return ''; } };          // a key he already gave JARVIS or the videos page in this browser
  function key() {
    if (S.state !== 'key' && !(S.state === 'hold' && /refused/.test(S.line))) return keys.dataset.on === '' ? 0 : (keys.dataset.on = '', keys.replaceChildren());
    if (keys.dataset.on) return; keys.dataset.on = 1;                                      // drawn once: what he is typing stays
    const f = field('Your Google key', 'Paste your Google key', 'Save', async (k) => { const r = await run('video_key', { key: k }); if (r.ok) i.value = ''; }), i = f.querySelector('input'), o = old(); i.type = 'password'; i.autocomplete = 'off';
    keys.replaceChildren(...(S.can_keep ? [box('section', 'First, your free Google key', p('Make one at Google, copy it, paste it here. It stays in this computer\'s own safe place and only goes to Google.')), f, link('Get a free key from Google', 'https://aistudio.google.com/apikey'), ...(o ? [button('Use the key JARVIS already has', () => run('video_key', { key: o }))] : [])] : [p('This computer has no safe place for a key, so videos cannot run here.')]));
  }
  const ST = { watching: 'Google is watching', waiting: 'Waits', done: 'Note written', there: 'Note was already there', failed: '' };
  const one = (v) => { const a = []; if (v.note && S.folder) a.push(Object.assign(link('Open note', 'obsidian://open?path=' + encodeURIComponent(`${S.folder}/${v.note}`)), { target: '_self' })); if (['waiting', 'failed'].includes(v.status)) { const b = button('Take out', () => run('video_drop', { id: v.id })); b.setAttribute('aria-label', 'Take out: ' + (v.title || v.vid)); a.push(b); }
    return line(v.title || `Video ${v.vid}`, [v.status === 'done' && !v.note ? 'Watched, waits for the notes folder' : ST[v.status], v.channel, v.length, v.subject, v.why].filter(Boolean).join(' · '), ...a); };
  const num = (n, t) => { const d = box('div'), b = document.createElement('b'), s = document.createElement('span'); b.textContent = n; s.textContent = t; d.append(b, s); return d; };

  async function draw() {
    const r = await OS.run('video_screen'); if (!r.ok) { say.textContent = r.say; return; } S = r; key();
    const nums = box('div', '', num(r.done, 'watched'), num(r.left, r.left ? `left, about ${r.days} day${r.days === 1 ? '' : 's'}` : 'left'), num(r.hours.left.toFixed(1), `of ${r.hours.day} free hours left today`)), bar = box('div'), i = document.createElement('i'); nums.className = 'vd-top'; bar.className = 'vd-bar'; i.style.width = 100 * r.done / Math.max(1, r.done + r.left) + '%'; bar.append(i);
    const head = line(r.line, [!r.vault && 'No Obsidian folder on this computer yet: notes wait here.', r.folder_say, r.unwritten && `${r.unwritten} waiting to be written.`].filter(Boolean).join(' '), ...(r.state === 'paused' || r.state === 'hold' ? [button('Go on', () => run('video_go'), 'main')] : r.left && r.state !== 'key' ? [button('Pause', () => run('video_pause', { on: true }))] : [])); head.style.borderTop = 0; top.replaceChildren(nums, bar, head);
    lists.replaceChildren(...(r.first ? [button(`Start the first list (${r.first})`, () => run('video_first', { which: 'list' }))] : []), ...(r.lit ? [button(`Add the LIT videos (${r.lit})`, () => run('video_first', { which: 'lit' }))] : []));
    const y = document.activeElement, keep = y && now.contains(y) ? y.getAttribute('aria-label') : '', open = [...now.querySelectorAll('details[open]')].map((d) => d.dataset.k), part = (k, t, L, n) => { if (!L.length) return null; const d = box('details', `${t} (${n || L.length})`, L.map(one), n > L.length && p(`And ${n - L.length} more.`)); d.dataset.k = k; d.open = open.includes(k); return d; };
    now.replaceChildren(...[r.watching.length && box('section', 'Now', r.watching.map(one)), r.done_rows.length && box('section', 'Newest notes', r.done_rows.slice(0, 6).map(one)), part('more', 'More notes', r.done_rows.slice(6), r.done - 6), part('wait', 'Waiting', r.waiting, r.left - r.watching.length), r.failed && box('section', 'Did not work', r.failed_rows.map(one), button('Try them again', () => run('video_retry')))].filter(Boolean));
    if (keep) [...now.querySelectorAll('[aria-label]')].find((b) => b.getAttribute('aria-label') === keep)?.focus();
  }
  const left = box('div', '', keys, add, say, now), right = box('div', '', ask), two = box('div', '', left, right); left.className = right.className = 'col'; two.className = 'body'; two.style.padding = '34px 0 0'; el.replaceChildren(css, top, two);
  draw(); setInterval(() => document.hidden || draw(), 5000);
}
