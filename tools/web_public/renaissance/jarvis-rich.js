/* THE ANSWER ON THE JARVIS PAGE (owner 2027-01-01: "the highest quality possible"): the words come in one by one, and what has a shape gets it: headings, lists, tables, code with Copy, maths, drawings, sources.
 * The drawing itself is ../jarvis/rich/ (no page knowledge there); this file is its place on the screen:
 *   a few words     stand where his short line always stood, the globe does not move (#ans[data-rich="line"])
 *   a whole answer  a pane of October glass under the small globe (#ans[data-rich="sheet"]). It begins at its first word. When it is longer than the glass it goes on by itself at reading speed;
 *                   while he speaks it goes where he is, and the part he says is lit. His finger, the wheel or a key takes over at once; the round arrow goes on
 *   under it        sources as small chips, which brain answered, Listen and Copy as two signs, the next two questions as chips
 * Answers of his own pages without markdown stay as they were (one line, More). window.JRICH = { put(text, md, live) -> true when it drew them (live only), end(reply, text) -> true, card(text) -> true (one of this sitting comes back), dress(reply), kind, clear() }
 * Called by more.html (put, land) and jarvis-ask.js (dress). What a reply may carry: docs/os/brief/day-0101p/RICH.md. Test: tests/test_p0101_screen_page.cjs */
import { firstSentence } from '../jarvis/short.js?v=3';
import { createRich, shaped, copyOf, nextOf, okLink, okPic } from '../jarvis/rich/index.js?v=1';
const D = document, R = D.documentElement, $ = (id) => D.getElementById(id), box = $('ans'), words = $('ansa'), LINE = 190;
const el = (t, c, x) => { const e = D.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; }, moves = () => { try { return !matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return true; } };
const PC = () => R.dataset.oct === '1' && innerWidth > 1020, relay = () => dispatchEvent(new Event('resize'));
let L3 = null; const light3 = () => L3 || (L3 = import('./jarvis-rich-light.js?v=2').catch(() => { L3 = null; return null; }));      // its charts and its picture in light
let host = null, rich = null, kind = '', mine = true, glide = 0, gt = 0, y = null, lit = null, litK = 0, pace = 0, whole = false, spoke = false, hadMd = false;

/* ------------------------------------------------------------------ the pieces under the words */
const src = el('div', 'rsrc'), by = el('span', 'rby'), down = el('button', 'rdown'), big = el('button', 'rbig'); src.hidden = by.hidden = down.hidden = big.hidden = true; down.type = big.type = 'button'; down.setAttribute('aria-label', 'Go on reading'); big.setAttribute('aria-label', 'Wider'); big.setAttribute('aria-pressed', 'false');
down.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M6 13l6 6 6-6"/></svg>';
big.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 4h6v6M20 4l-7 7M10 20H4v-6M4 20l7-7"/></svg>';
words.after(src); $('atools').append(by); $('dock').before(down); box.insertBefore(big, $('ansX').nextSibling);
big.addEventListener('click', () => { const on = !R.hasAttribute('data-rwide'); R.toggleAttribute('data-rwide', on); big.setAttribute('aria-pressed', String(on)); relay(); setTimeout(see, 60); });

/* ------------------------------------------------------------------ where the glass is: on a phone the page moves, on a computer the pane does */
const scroller = () => (PC() ? { top: () => box.scrollTop, go: (v) => { box.scrollTop = v; }, end: () => box.scrollHeight - box.clientHeight, room: () => { const r = box.getBoundingClientRect(); return [r.top, r.bottom - 14]; } }
  : { top: () => scrollY, go: (v) => scrollTo(0, v), end: () => Math.max(0, box.getBoundingClientRect().bottom + scrollY - dockTop()), room: () => [$('toDesk').getBoundingClientRect().bottom + 10, dockTop() - 14] });
const dockTop = () => $('ask').getBoundingClientRect().top, wordsEnd = () => { let b = words.getBoundingClientRect().bottom; if (whole) for (const e of box.children) if (e !== big && e.id !== 'ansX' && e.offsetHeight) b = Math.max(b, e.getBoundingClientRect().bottom); return b; };
/** is there more below the glass: then the arrow */
function see() { if (kind !== 'sheet' || box.dataset.empty === '1' || R.dataset.jm !== 'answer') { down.hidden = true; return; } const s = scroller(), more = box.lastElementChild && wordsEnd() > s.room()[1] + 24; down.hidden = !more; }
/** how far it may go by itself. First: until the answer's beginning stands at the top of the glass. Then at the speed he reads, or where the voice is */
function aim(now) {
  const s = scroller(), [a, b] = s.room(), e = wordsEnd(), t = s.top(); if (e <= b) return t; const need = t + e - b + 8, head = PC() ? 0 : Math.max(0, t + box.getBoundingClientRect().top - a + 2);
  if (lit && spoke) { const r = lit.getBoundingClientRect(), want = t + r.top - (a + (b - a) * .3); return Math.max(Math.min(head, need), Math.min(want, need)); } if (t < head - 1) return Math.min(head, need); if (!pace) pace = now + Math.min(9000, 1500 + (b - a) / 26 * 1900 * .55); return now > pace ? Math.min(need, t + 60) : t;
}
function step(now) {
  glide = 0; if (!mine || kind !== 'sheet' || R.dataset.jm !== 'answer' || D.hidden) { y = null; return; } const s = scroller(), t = s.top(), dt = Math.min(.05, (now - gt) / 1000 || .016); gt = now; if (y === null || Math.abs(y - t) > 3) y = t; const to = aim(now), slow = pace && now > pace && !(lit && spoke);
  if (to > y + .4 || (lit && spoke && Math.abs(to - y) > 1)) { y = slow ? Math.min(to, y + dt * (PC() ? 11 : 15)) : y + (to - y) * Math.min(1, dt * 6.5); s.go(y); } else if (!rich.busy && !(pace && now < pace) && !(lit && spoke)) { y = null; see(); return; } see(); glide = requestAnimationFrame(step);
}
const go = () => { if (!glide && mine && moves() && kind === 'sheet') { gt = performance.now(); glide = requestAnimationFrame(step); } };
const his = (e) => { if (!kind || (e.type === 'keydown' && !/^(Arrow|Page|Home|End| )/.test(e.key))) return; if (e.type === 'keydown' && /^(INPUT|TEXTAREA)$/.test((e.target || {}).tagName)) return; if (e.target && e.target.closest && e.target.closest('#dock, .rm-top, #oct .hd')) return; mine = false; setTimeout(see, 80); }; for (const k of ['touchmove', 'wheel', 'keydown']) addEventListener(k, his, { passive: true }); addEventListener('scroll', () => kind && see(), { passive: true }); box.addEventListener('scroll', see, { passive: true });
down.addEventListener('click', () => { mine = false; const s = scroller(), [a, b] = s.room(); const to = Math.min(s.top() + (b - a) * .82, s.end()); if (PC()) box.scrollTo({ top: to, behavior: moves() ? 'smooth' : 'auto' }); else scrollTo({ top: to, behavior: moves() ? 'smooth' : 'auto' }); });

/* ------------------------------------------------------------------ the words */
let tall = 0;      // a word more in the same line moves nothing: the page measures again only when a line was added
function grown() { if (kind === 'line') { const h = words.offsetHeight; if (h !== tall) { tall = h; relay(); } } else { go(); if (!glide) see(); } }
function be(k) { if (k === kind) return; const rise = k === 'sheet' && box.dataset.busy === '1' && moves() && box.animate; kind = k; if (k) box.dataset.rich = k; else delete box.dataset.rich; box.dataset.few = '0'; big.hidden = !(k === 'sheet' && PC()); relay(); setTimeout(relay, 320); if (rise) box.animate([{ opacity: 0, transform: 'translateY(46px)' }, { opacity: 1, transform: 'none' }], { duration: 380, easing: 'cubic-bezier(.2, .8, .2, 1)' }); }
function clear() { if (rich) rich.clear(); if (host) host.remove(); host = rich = null; cancelAnimationFrame(glide); glide = 0; y = null; lit = null; litK = 0; pace = 0; mine = true; spoke = false; whole = false; hadMd = false; src.textContent = ''; src.hidden = by.hidden = down.hidden = big.hidden = true; if (kind) be(''); }
const sort = (s) => (kind === 'sheet' || shaped(s) || s.length > LINE || /\n\s*\n/.test(s.trim()) && s.length > 120 ? 'sheet' : 'line');
/** the words so far -> true = they are on the screen. live = more is coming */
function put(text, md, live) {
  const s = nextOf(md || text || '', true).md; if (!live || !s) { clear(); return false; } if (host && !md && rich.md && hadMd) return true; hadMd = !!md;      // one beat without its shape (a check is still running on it): the words on the glass stay
  if (!host) { words.textContent = ''; host = el('div', 'rc'); words.append(host); rich = createRich(host, { motion: moves, onGrow: grown, onEnd: () => { whole = true; box.dataset.done = '1'; grown(); const my = host, md = rich && rich.md; if (/```chart/.test(md || '')) light3().then((m) => { if (m && host === my) m.dressUp(my, md); }); } }); box.dataset.done = '0'; }
  words.dataset.wait = '0'; be(sort(s)); rich.words(s); return true;
}
/** the answer is whole: the final words with their sources */
/** an answer about the world or from a mind on his device (no key) stands there whole too, never as half a sentence with "…" */
const known = (x) => !x.pending && (/^(?:(?:world|local|look)(?:_|$)|wit_(?:how|joke|fact|roast|game|story|song)|m_learned)/.test(x.intent || '') || /^(?:world|local)$/.test(x.src || x.team || ''));
/** plain words without a shape: the first sentence leads, the rest stands under it */
const prose = (t) => { if (t.length <= LINE || /\n/.test(t)) return t; const a = firstSentence(t); return a.length > 24 && a.length < 200 && a.length < t.length - 20 ? `${a}\n\n${t.slice(a.length).trim()}` : t; };
function end(r, text0) { const x = r || {}, cut = nextOf(typeof x.md === 'string' ? x.md : ''), md = cut.md.trim() ? cut.md : '', text = nextOf(text0).md; if (!md && !host && !known(x) && !(x.smart && (x.provider || x.brain) && !x.pending)) return false; const all = md || (host ? text : prose(text)); if (!put(text, all, true)) return false; const S = sources(x); be(sort(all)); rich.done(all, { sources: S }); ahead(x, cut.next, md); if (md) keep(text, { ...x, md }); return true; }
function keep(text, x) { const k = String(text || '').slice(0, 300); if (!k) return; kept.delete(k); kept.set(k, x); if (kept.size > 30) kept.delete(kept.keys().next().value); }
/** what he may ask now: what came with the answer; else the part it only touched, by its own heading. Short answers without one stay short */
function ahead(x, next, md) { if ((Array.isArray(x.follow) && x.follow.length) || x.pending) return; let l = next; if (!l.length && md) { const H = (md.replace(/```[\s\S]*?(?:```|$)/g, '').match(/^#{2,3}\s+.+$/gm) || []).map((h) => h.replace(/^#+\s+|[*_`:?.]|\s+#+$/g, '').trim()).filter((h) => h.length > 3 && h.length < 34 && !/^(?:summary|conclusion|answer|sources?|tips?|notes?|example)/i.test(h)); if (H.length > 1) l = H.slice(-2).map((h) => `Tell me more about ${/^(?:[A-Z][a-z]+|[A-Z])(?:\s|$)/.test(h) && !/\s[A-Z]/.test(h) ? h[0].toLowerCase() + h.slice(1) : h}`); } if (l.length) try { x.follow = l; } catch (e) { /* a frozen reply has none */ } }
/** an answer of this sitting comes back (earlier answers, the open line): with its shape, at once. Only in memory, gone with the page */
const kept = new Map(); addEventListener('jarvis:words', (e) => { const d = e.detail || {}; if (d.done && d.md && d.text && !kept.has(String(d.text).slice(0, 300))) { const c = nextOf(d.md); if (shaped(c.md)) keep(d.text, { md: c.md, follow: c.next, private: d.private }); } });      // the open line asks by itself and brings only the words: its answers get their shape here
function card(text) { const x = kept.get(String(text || '').slice(0, 300)); if (!x) return false; clear(); if (!put(text, x.md, true)) return false; rich.done(x.md, { sources: sources(x), now: true }); setTimeout(() => host && dress(x), 0); return true; }

/* ------------------------------------------------------------------ what came with it */
const sources = (r) => (Array.isArray(r.sources) ? r.sources : []).map((s) => (s && okLink(s.url || s.href) ? { url: okLink(s.url || s.href), title: String(s.title || '').replace(/\s+/g, ' ').trim().slice(0, 80), age: String(s.age || '').slice(0, 20) } : null)).filter((s) => s && /^https:/.test(s.url)).slice(0, 8);
const site = (u) => { try { return new URL(u).hostname.replace(/^(?:www|en|m)\./, ''); } catch (e) { return ''; } };
const BY = { groq: 'Groq', gemini: 'Gemini', openrouter: 'OpenRouter', anthropic: 'Claude', local: 'This device', device: 'This device' };
/** sources, the picture that came along, the brain's name (jarvis-ask.js calls it with every reply, also the plain ones: a fact from the net names its page there too) */
function dress(r) {
  const x = r || {}, S = sources(x); src.textContent = ''; S.slice(0, 5).forEach((s, i) => { const a = el('a', 'rs'), d = site(s.url); a.href = s.url; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.title = s.title || d; a.append(el('i', '', String(i + 1)), el('b', '', s.title && s.title.length <= 34 ? s.title : d)); if (s.age) a.append(el('small', '', s.age)); src.append(a); }); src.hidden = !S.length;
  const b = String(x.brain || BY[x.provider] || (x.smart ? 'AI' : '')).replace(/\s+/g, ' ').trim().slice(0, 18); by.textContent = b; by.hidden = !b; if (x.smart && /^From: The AI brain/.test($('ansFrom').textContent)) $('ansFrom').hidden = true;
  if (host) { if (Array.isArray(x.pictures) && x.pictures.length) pics(x.pictures); else if (!x.private) { const w = S.map((s) => /^https:\/\/en\.(?:m\.)?wikipedia\.org\/wiki\/([^?#:]+)$/.exec(s.url)).filter(Boolean)[0], n = w ? '' : about(x, $('ansq').textContent); if (w) face(w[1]); else if (n) face(encodeURIComponent(n.replace(/ /g, '_')), true); } }
}
/** whom a short answer about a person is about: the name it starts with. Only when it came from the phone's own general knowledge or the encyclopedia, so nothing of his can be in it */
const WHO = /^\W*(?:(?:hey |ok(?:ay)? )?jarvis\W+)?(?:who\b|who['’]?s\b|tell me about|how old (?:is|was)|when (?:was|did) .+ (?:born|die))/i, NAME = /^((?:[A-Z]|[a-z]{1,3}[A-Z]|[dO]['’][A-Z])[\p{L}'’.-]*(?: (?:(?:de|da|di|del|du|van|von|der|den|la|le|bin|al) )*(?:[A-Z]|[a-z]{1,3}[A-Z]|[dO]['’][A-Z])[\p{L}'’.-]*){0,4})(?=[,.;:]| [a-z(\d]|$)/u, NOBODY = /^(?:The|An?|In|On|At|By|As|For|From|After|Before|When|There|He|She|It|They|We|You|I|His|Her|Their|Nobody|No|None|Yes|One|Two|Three|Four|Five|Most|About|Around|Only|All|This|That|Both|Some|Many|Several|Not|Every|Each|If|To|With)$/;
export function about(x, q) { if (!x || x.private || x.smart || !WHO.test(String(q || '')) || !/^(?:From: )?(?:General knowledge on this phone|(?:Simple English )?Wikipedia)/.test(String(x.from || ''))) return ''; const m = NAME.exec(String(x.text || '').trim()), n = m ? m[1].replace(/['’]s$|[.'’]+$/g, '') : ''; return n.length > 3 && n.length < 50 && !NOBODY.test(n.split(' ')[0]) ? n : ''; }
/** the encyclopedia's own short line says it is a person: "English mathematician (1815-1852)" */
const human = (j) => /\((?:born|b\.|died|d\.|c\.|fl\.)|\(\d{1,4}(?: BC)? ?[-\u2013] ?\d{1,4}|from \d{3,4} to \d{3,4}|(?:president|minister|king|queen|emperor|pope) .*since \d{4}/i.test(String((j && j.description) || ''));
/** a source on Wikipedia brings its own picture: the page's public title goes there, nothing of his. Few words (one) = the face stands up by itself beside them, on a phone above them */
function face(title, one) { const my = host, c = typeof AbortController === 'function' ? new AbortController() : null; setTimeout(() => c && c.abort(), 5000); fetch(`https://en.wikipedia.org/api/rest_v1/page/summary/${title}`, { signal: c && c.signal, referrerPolicy: 'no-referrer', credentials: 'omit' }).then((r) => (r.ok ? r.json() : null)).then((j) => { const t = j && j.type === 'standard' && j.thumbnail; if (!t || !t.source || host !== my || (one && !human(j))) return; const P = { src: j.originalimage && j.originalimage.width > 520 ? t.source.replace(/\/\d+px-/, '/500px-') : t.source, was: t.source, alt: j.title, credit: 'Wikipedia', href: `https://en.wikipedia.org/wiki/${title}` }; if (one && kind === 'line') light3().then((m) => (m ? m.stand(P, () => host === my && kind === 'line') : false)).then((up) => { if (!up && host === my) pics([P]); }); else pics([P]); }).catch(() => { /* the words are enough */ }); }
function pics(list) {
  const P = list.map((p) => ({ src: okPic(p && p.src), was: okPic(p && p.was), alt: String((p && p.alt) || '').slice(0, 120), credit: String((p && p.credit) || '').slice(0, 60), href: okLink(p && p.href) })).filter((p) => p.src).slice(0, 3), my = host; if (!P.length || !host) return; const f = el('figure', 'rpic'), pics1 = []; let left = P.length;
  const stand = () => { if (host !== my) return; if (rich.busy || !whole) { setTimeout(stand, 120); return; }      // it never pushes what he reads: it opens under the words, or before the first part that is still below the glass
    const w = el('div', 'rpics'), n = el('div'), c = P.map((p) => p.credit).filter(Boolean)[0]; f.dataset.n = f.children.length; n.append(f); if (c) n.append(el('small', '', c)); w.append(n); be('sheet'); const end = scroller().room()[1] + 10, at = [...host.children].slice(1).find((x) => x.getBoundingClientRect().top > end); host.insertBefore(w, at || null); void w.offsetWidth; w.dataset.on = '1'; setTimeout(grown, 420); light3().then((m) => { pics1.forEach(([i, p], n) => { if (!m || host !== my || !m.form(i)) i.style.opacity = ''; if (m && host === my && !n && pics1.length === 1) m.face(i, f, p); }); }); };
  const ready = () => { if (!--left && f.children.length) stand(); };
  P.forEach((p) => { const i = el('img'), a = p.href ? Object.assign(el('a'), { href: p.href, target: '_blank', rel: 'noopener noreferrer' }) : el('span'); i.alt = p.alt; i.decoding = 'async'; i.referrerPolicy = 'no-referrer'; i.crossOrigin = 'anonymous'; i.onload = () => { if (i.naturalHeight > i.naturalWidth) a.dataset.tall = '1'; a.append(i); f.append(a); i.style.opacity = '0'; pics1.push([i, p]); ready(); }; i.onerror = () => { if (p.was && i.src !== p.was) i.src = p.was; else ready(); }; i.src = p.src; });
}

/** Copy takes the answer as he sees it: lists with their dashes, a table in columns, the code as it is, no marks */
$('aCopy').addEventListener('click', (e) => { if (!kind || !rich || !rich.md) return; e.stopImmediatePropagation(); const b = e.currentTarget, s = b.querySelector('span'), ok = (t) => { s.textContent = t; b.dataset.ok = '1'; clearTimeout(b.t0); b.t0 = setTimeout(() => { s.textContent = 'Copy'; delete b.dataset.ok; }, 1600); }; (navigator.clipboard ? navigator.clipboard.writeText(copyOf(rich.md)) : Promise.reject(new Error('no clipboard'))).then(() => ok('Copied'), () => ok('Hold the text to copy')); }, true);

/* ------------------------------------------------------------------ while he says it: the part he is at is lit and stays in view */
const bare = (s) => String(s || '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
addEventListener('jarvis:said', (e) => {
  if (!host || kind !== 'sheet') return; const d = e.detail || {}; if (d.end) { if (lit) lit.classList.remove('sp'); lit = null; spoke = false; host.removeAttribute('data-say'); pace = 0; see(); return; } const w = bare(d.text).split(' '); if (w.length < 3) return; const t = w.slice(-4).join(' ');
  const B = [...host.querySelectorAll('p, h3, h4, li, tr, .ch-b')].filter((x) => !(x.tagName === 'LI' && x.querySelector('li'))); let k = -1; for (let i = litK; i < B.length; i++) if (bare(B[i].textContent).includes(t)) { k = i; break; } if (k < 0) return; litK = k; if (B[k] === lit) return; if (lit) lit.classList.remove('sp'); lit = B[k]; lit.classList.add('sp'); host.setAttribute('data-say', '1'); spoke = true; go();
});
addEventListener('jarvis:ask', clear); new MutationObserver(() => { if (box.dataset.empty === '1') { down.hidden = true; R.removeAttribute('data-rwide'); big.setAttribute('aria-pressed', 'false'); } }).observe(box, { attributes: true, attributeFilter: ['data-empty'] }); new MutationObserver(see).observe(R, { attributes: true, attributeFilter: ['data-jm'] }); addEventListener('resize', () => { big.hidden = !(kind === 'sheet' && PC()); setTimeout(see, 60); });
window.JRICH = { put, end, card, dress, clear, get kind() { return kind; }, get busy() { return !!rich && rich.busy; }, get md() { return rich ? rich.md : ''; } };
