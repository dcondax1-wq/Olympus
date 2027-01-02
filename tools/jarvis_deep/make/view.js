/* THE CLOSED FRAME OF A MADE THING (Claude-app JARVIS, 2027-01-02): a website, document, deck or game he asked for stands here and grows while it is written.
 *   const v = createView(host, { onTap(id), onDead(words) })
 *   v.start(thing?)          an empty dark page, or a whole thing at once          v.css(text)            its style sheet
 *   v.order(ids)             the order of the parts                                v.part({ id, html }, live)   a part: words so far (live) or finished
 *   v.settle(thing, top)     the finished thing, as the real page: loaded behind the shown one and put in its place when it stands, at the same spot. No white, no jump
 *   v.size('phone' | 'computer' | 'fit')   v.go(id)   v.mark(id)   v.pick(on)   v.focus()   v.kill()
 *   measure(thing, [390, 1280]) -> Promise<[{ width, height, over, small, dead, empty, pale, errors, faults }]>      look(thing) -> { bg, ink, head, headInk, face, accent } for the shelf
 * The locks are the site's own (tools/web_public/jarvis/make/frame.js: two frames, sandbox="allow-scripts" and nothing else, a policy that lets nothing in or out): this file takes its first
 * script and its cleaner as they are, so one repair there repairs here. Only the dress is another one: a made page has its own colours. If those words are gone, nothing is shown (HEAD is empty).
 * The page inside is somebody's text: what it says is never an order. From it come only numbers, ids we gave it and short plain words, checked here. */
import { wrap } from '../../web_public/jarvis/make/frame.js';
import { KIT } from './page.js';

const arr = (x) => (Array.isArray(x) ? x : []), MID = '</head><body>', DARK = '#0b0912', MAX = 4000000;
const EMPTY = (() => { const t = wrap('', {}), a = t.indexOf('<style>'), b = t.indexOf(MID, a); return a > 0 && b > a && /Content-Security-Policy/.test(t.slice(0, a)) ? t.slice(0, a) : ''; })();
export const LOCKED = !!EMPTY;
/** one part through the site's cleaner: no frames, no links to files, no doors out */
export function clean(html) { const P = [], t = wrap(String(html == null ? '' : html).replace(/"data:image\/(?:jpeg|png|webp);base64,[A-Za-z0-9+\/=]{200,}"/g, (x) => `"data:image/png,jv${P.push(x) - 1}."`).slice(0, 79000), {}), a = t.indexOf(MID, t.indexOf('<style>')), e = t.lastIndexOf('</body>'); return a > 0 && e > a ? t.slice(a + MID.length, e).replace(/"data:image\/png,jv(\d+)\."/g, (z, i) => P[+i] || '""') : ''; }
const styleOf = (css) => String(css || '').slice(0, 120000).replace(/<\/?(?:style|script)[^>]*>/gi, '').replace(/<\//g, '<\\/').replace(/@import[^;]*;/gi, '');
const attr = (s) => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;');
/** while a part is being written its text ends anywhere: cut back to the last whole tag, and leave out a script or style that is not finished */
export function sofar(html) { let t = String(html || ''); const o = t.lastIndexOf('<'); if (o > t.lastIndexOf('>')) t = t.slice(0, o); for (const k of ['script', 'style', 'svg', 'textarea', 'select']) { const a = t.toLowerCase().lastIndexOf('<' + k), b = t.toLowerCase().lastIndexOf('</' + k); if (a > b) t = t.slice(0, a); } return t.replace(/<script\b[\s\S]*?<\/script\s*>/gi, '').replace(/&[a-z0-9#]*$/i, ''); }

/* ours, in front of everything in the inner page: it holds the real door out before the locks replace it. It hears only our page */
function inside(DARK) {
  const W = window, D = document, up = W.parent.parent, post = up.postMessage.bind(up), on = W.addEventListener.bind(W), frame = W.requestAnimationFrame.bind(W), later = W.setTimeout.bind(W), now = Date.now.bind(Date), still = () => W.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const errs = []; on('error', (e) => { if (errs.length < 6) errs.push(String(e.message || 'error').slice(0, 120)); }); on('unhandledrejection', (e) => { if (errs.length < 6) errs.push(String((e.reason && e.reason.message) || e.reason || 'error').slice(0, 120)); });
  const P = new Map(); let order = [], picks = false, lit = null, sheet = null, ready = false;
  const say = (m) => post(m, '*'), id1 = (e) => { let n = e; while (n && n.parentNode !== D.body) n = n.parentNode; if (!n) return ''; for (let p = n; p; p = p.previousSibling) if (p.nodeType === 8 && p.data.slice(0, 3) === 'jv:') return p.data.slice(3); return ''; };
  function place(id) {                                                       // a part stands between two comments, so the page is the same page with or without us
    let p = P.get(id); if (p) return p; p = { a: D.createComment('jv:' + id), b: D.createComment('/jv:' + id) }; P.set(id, p); let next = null; const i = order.indexOf(id); if (i >= 0) for (let j = i + 1; j < order.length; j++) if (P.has(order[j])) { next = P.get(order[j]).a; break; }
    D.body.insertBefore(p.a, next); D.body.insertBefore(p.b, next); return p;
  }
  const kids = (p) => { const L = []; for (let n = p.a.nextSibling; n && n !== p.b; n = n.nextSibling) L.push(n); return L; }, first = (p) => kids(p).find((n) => n.nodeType === 1);
  const made = (html) => { const t = D.createElement('template'); t.innerHTML = html; return t.content; };
  /* the words that are there stay there: only what is new is put in, so nothing flickers while he reads along */
  function grow(host, end, have, want) {
    let i = 0; for (; i < want.length; i++) { const a = have[i], b = want[i]; if (!a) { const n = b.cloneNode(true); host.insertBefore(n, end); if (n.nodeType === 1 && !still()) n.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 260, easing: 'ease-out' }); continue; }
      if (a.nodeType !== b.nodeType || a.nodeName !== b.nodeName) { host.replaceChild(b.cloneNode(true), a); continue; } if (a.nodeType !== 1) { if (a.data !== b.data) a.data = b.data; continue; }
      for (const x of Array.from(b.attributes)) if (a.getAttribute(x.name) !== x.value) a.setAttribute(x.name, x.value); for (const x of Array.from(a.attributes)) if (!b.hasAttribute(x.name)) a.removeAttribute(x.name); grow(a, null, Array.from(a.childNodes), Array.from(b.childNodes)); }
    for (let j = have.length - 1; j >= i; j--) have[j].remove();
  }
  function scripts(p) { for (const n of kids(p)) if (n.nodeType === 1) for (const s of n.nodeName === 'SCRIPT' ? [n] : Array.from(n.querySelectorAll('script'))) { const x = D.createElement('script'); x.textContent = s.textContent; s.replaceWith(x); } }
  const roll = (e, soft) => { if (!e) return; const y = Math.max(0, e.getBoundingClientRect().top + W.scrollY - Math.min(56, innerHeight * .06)); W.scrollTo({ top: y, behavior: soft && !still() ? 'smooth' : 'auto' }); };
  let hands = 0; for (const k of ['wheel', 'touchmove', 'pointerdown', 'keydown']) on(k, (e) => { if (e.isTrusted) { if (now() - hands > 2000) say({ jv: 'hand' }); hands = now(); } }, { passive: true, capture: true });
  function part(m) { const p = place(m.id), had = kids(p).length; if (m.live || !had) grow(D.body, p.b, kids(p), Array.from(made(m.html).childNodes)); else { const L = kids(p), f = made(m.html); for (const n of L) n.remove(); D.body.insertBefore(f, p.b); const e = first(p); if (e && m.again && !still()) e.animate([{ opacity: .15 }, { opacity: 1 }], { duration: 420, easing: 'ease-out' }); } if (!m.live) scripts(p); if (m.follow && now() - hands > 6000) { const e = first(p), r = e && e.getBoundingClientRect(); if (e) { if (!had || !m.live) roll(e, true); else if (r.bottom > innerHeight) W.scrollTo({ top: Math.min(W.scrollY + r.bottom - innerHeight + 40, W.scrollY + r.top - 30), behavior: 'auto' }); } } }
  /* numbers about the page as it stands: too wide, too small to tap, going nowhere, empty, too pale to read */
  function measure() {
    const R = D.documentElement, w = R.clientWidth, seen = (e) => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 1 && r.height > 1 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > .05; }, text = (e) => (e.innerText || e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 40), all = Array.from(D.body.querySelectorAll('*'));
    const clip = (e) => { for (let p = e.parentElement; p && p !== D.documentElement; p = p.parentElement) if (/hidden|auto|scroll|clip/.test(getComputedStyle(p).overflowX)) return true; return false; };
    const wide = all.filter((e) => { const r = e.getBoundingClientRect(); return r.right > w + 2 && r.width > 4 && seen(e) && !clip(e); }), over = Math.max(0, R.scrollWidth - w);
    const hit = all.filter((e) => e.matches('button,a[href],input:not([type=hidden]),select,textarea,[role=button]') && seen(e)), small = hit.filter((e) => { const r = e.getBoundingClientRect(); return r.height < 38 && !(e.matches('a') && e.closest('p,li,footer,nav')) && !/checkbox|radio|range/.test(e.type || ''); });
    const dead = all.filter((e) => e.matches('a[href^="#"]') && e.getAttribute('href').length > 1 && !D.getElementById(decodeURIComponent(e.getAttribute('href').slice(1))));
    const empty = []; for (const [id, p] of P) { const t = kids(p).map((n) => n.textContent || '').join('').trim(), h = kids(p).filter((n) => n.nodeType === 1).reduce((a, n) => a + n.getBoundingClientRect().height, 0); if (kids(p).length && (h < 8 || (!t && !kids(p).some((n) => n.nodeType === 1 && (n.matches('svg,canvas,img') || n.querySelector('svg,canvas,img,input')))))) empty.push(id); }
    const rgb = (c) => { const m = /rgba?\(([\d.]+)[, ]+([\d.]+)[, ]+([\d.]+)(?:[,/ ]+([\d.]+))?/.exec(c); return m ? [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]] : null; }, lum = (c) => { const f = (v) => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
    const ground = (e) => { for (let p = e; p; p = p.parentElement) { const s = getComputedStyle(p); if (s.backgroundImage !== 'none') return null; const c = rgb(s.backgroundColor); if (c && c[3] > .9) return c; if (c && c[3] > .05) return null; if (s.position === 'absolute' || s.position === 'fixed') return null; } return [255, 255, 255, 1]; };
    const pale = []; for (const e of all) { if (pale.length > 12 || !Array.from(e.childNodes).some((n) => n.nodeType === 3 && n.data.trim().length > 2) || !seen(e)) continue; const s = getComputedStyle(e), c = rgb(s.color), g = c && ground(e); if (!g || c[3] < .99) continue; const a = lum(c), b = lum(g), k = (Math.max(a, b) + .05) / (Math.min(a, b) + .05), big = parseFloat(s.fontSize) >= 24 || (parseFloat(s.fontSize) >= 18.6 && +s.fontWeight >= 700); if (k < (big ? 2.9 : 4.2)) pale.push({ t: text(e), k: Math.round(k * 10) / 10 }); }
    /* something lies over words: every line of text is touched at twelve places with the eye of a finger */
    const covered = []; if (!D.querySelector('.slide')) { const st = D.createElement('style'); st.textContent = '*{pointer-events:auto!important;scroll-behavior:auto!important}'; D.head.append(st); const y0 = W.scrollY, paints = (e) => { if (e.ownerSVGElement || e.matches('img,canvas,video')) return true; const s = getComputedStyle(e), c = rgb(s.backgroundColor); return s.backgroundImage !== 'none' || !!(c && c[3] > .5); }, t0 = now(), walk = D.createTreeWalker(D.body, 4); let n;
      while ((n = walk.nextNode()) && covered.length < 6 && now() - t0 < 1500) { const e = n.parentElement; if (n.data.trim().length < 2 || !e || e.closest('script,style,svg,option,[data-compare],.bar,header') || (e.closest('details:not([open])') && !e.closest('summary')) || !seen(e)) continue; const g = D.createRange(); g.selectNodeContents(n); let bad = 0;
        for (const r of Array.from(g.getClientRects()).slice(0, 6)) { if (r.width < 6 || r.height < 6 || bad) continue; let q = r, dy = 0; if (r.top < 60 || r.bottom > innerHeight - 60) { const was = W.scrollY; W.scrollTo(0, Math.max(0, was + r.top - innerHeight / 2)); dy = W.scrollY - was; }
          for (let i = 0; i < 12 && !bad; i++) { const x = q.left + 2 + (q.width - 4) * i / 11, y = q.top - dy + q.height * .55, h = x > 0 && x < w && y > 0 && y < innerHeight && D.elementFromPoint(x, y); if (!h || h === e || h.contains(e) || e.contains(h)) continue; let b = h; while (b && !b.contains(e) && !paints(b)) b = b.parentElement; if (b && !b.contains(e) && !b.closest('.bar') && getComputedStyle(b).position !== 'sticky' && !Array.from(D.querySelectorAll('header,.top,.bar')).some((z) => z.contains(b))) bad = b; }
          if (dy) W.scrollTo(0, W.scrollY - dy); }
        if (bad) covered.push({ part: id1(e), t: n.data.trim().replace(/\s+/g, ' ').slice(0, 40), by: (bad.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 30) || (bad.ownerSVGElement ? 'a drawing' : bad.tagName.toLowerCase() + (bad.classList[0] ? '.' + bad.classList[0] : '')) }); }
      W.scrollTo(0, y0); st.remove(); }
    const H = D.querySelector('h1,h2'), B = D.querySelector('button,a[class*=b],[class*=btn],[class*=cta]'), bs = getComputedStyle(D.body), hs = H && getComputedStyle(H), solid = (c) => { const x = rgb(c); return x && x[3] > .5 ? c : ''; }, hero = H && (() => { for (let p = H; p && p !== R; p = p.parentElement) { const g = getComputedStyle(p), c = solid(g.backgroundColor) || solid((/gradient/.test(g.backgroundImage) && (/rgba?\([^()]+\)/.exec(g.backgroundImage) || [])[0]) || ''); if (c) return c; } return ''; })();
    /* words on words (two panels open at once), and words that touch the edge of the screen */
    const edge = []; if (!D.querySelector('.slide')) { const L = [], t1 = now(), W2 = D.createTreeWalker(D.body, 4); let n; while ((n = W2.nextNode()) && L.length < 700 && now() - t1 < 900) { const e = n.parentElement; if (n.data.trim().length < 2 || !e || e.closest('script,style,svg,option,[data-compare],.bar,header,[aria-hidden="true"]') || (e.closest('details:not([open])') && !e.closest('summary')) || !seen(e)) continue; const g = D.createRange(); g.selectNodeContents(n); for (const r of Array.from(g.getClientRects()).slice(0, 8)) if (r.width > 8 && r.height > 8) L.push({ r, e, n, s: n.data.trim().replace(/\s+/g, ' ').slice(0, 40) }); }
      L.sort((a, b) => a.r.top - b.r.top); for (let i = 0; i < L.length && covered.length < 6; i++) for (let j = i + 1; j < L.length && L[j].r.top < L[i].r.bottom; j++) { const a = L[i], b = L[j]; if (a.e === b.e || a.e.contains(b.e) || b.e.contains(a.e)) continue; const x = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left), y = a.r.bottom - b.r.top; if (x > 12 && Math.min(y, b.r.height) > .5 * Math.min(a.r.height, b.r.height) && !covered.some((c) => c.part === id1(a.e))) covered.push({ part: id1(a.e), t: a.s, by: b.s.slice(0, 30) }); }
      for (const x of L) { const side = x.r.right > w - 7 && x.r.right < w + 60 ? 'right' : x.r.left < 7 && x.r.left > -60 ? 'left' : ''; if (!side || x.e.closest('.scroll,.bleed,.photo') || clip(x.e) && !x.e.closest('.wrap')) continue; const p = id1(x.e); if (p && !edge.some((y) => y.part === p && y.side === side)) edge.push({ part: p, side, t: x.s }); } }
    return { width: w, height: R.scrollHeight, over, edge: edge.slice(0, 16), wide: wide.slice(0, 5).map((e) => ({ part: id1(e), what: e.tagName.toLowerCase(), t: text(e), by: Math.round(e.getBoundingClientRect().right - w) })), small: small.slice(0, 8).map((e) => ({ part: id1(e), t: text(e), h: Math.round(e.getBoundingClientRect().height) })), dead: dead.slice(0, 8).map((e) => e.getAttribute('href')), empty: empty.slice(0, 8), pale: pale.slice(0, 8), covered, errors: errs.slice(0, 5), words: (D.body.innerText || '').split(/\s+/).filter(Boolean).length,
      look: { bg: solid(hero || bs.backgroundColor) || '#ffffff', ink: bs.color, head: H ? text(H) : '', headInk: hs ? hs.color : bs.color, face: hs ? hs.fontFamily.slice(0, 120) : '', accent: B ? solid(getComputedStyle(B).backgroundColor) || getComputedStyle(B).color : '' } };
  }
  const DO = {
    deck() { toldOf = ''; tell(); },
    /* a soft move can stop halfway when the machine is busy: look again, and put the slide where it belongs */
    slide(m) { const B = D.body, w = Math.max(1, B.clientWidth), last = Math.max(0, D.querySelectorAll('.slide').length - 1), n = Math.max(0, Math.min(last, m.by ? (goal >= 0 ? goal : Math.round(B.scrollLeft / w)) + m.by : m.n)); goal = n; B.scrollTo({ left: n * w, behavior: m.now || still() ? 'auto' : 'smooth' }); clearTimeout(goalT); goalT = later(() => { goal = -1; if (Math.abs(B.scrollLeft - n * w) > 2) B.scrollTo({ left: n * B.clientWidth, behavior: 'instant' }); }, 700); },
    css(m) { if (!sheet) { sheet = D.createElement('style'); D.head.append(sheet); } if (sheet.textContent !== m.v) sheet.textContent = m.v; D.documentElement.style.removeProperty('background'); D.documentElement.style.removeProperty('color-scheme'); },
    order(m) { order = m.ids; for (const id of order) if (P.has(id)) { const p = P.get(id), L = [p.a, ...kids(p), p.b]; for (const n of L) D.body.append(n); } for (const [id, p] of P) if (order.indexOf(id) < 0) { for (const n of kids(p)) n.remove(); p.a.remove(); p.b.remove(); P.delete(id); } },
    part, go(m) { const p = P.get(m.id); hands = 0; if (D.querySelector('.slide') && p && first(p)) { D.body.scrollTo({ left: first(p).offsetLeft, behavior: still() ? 'auto' : 'smooth' }); return; } roll(p ? first(p) : D.body, m.soft !== false); }, at(m) { W.scrollTo(0, m.y); }, pick(m) { picks = m.on; D.documentElement.style.cursor = picks ? 'crosshair' : ''; if (!picks && lit) { lit.style.outline = ''; lit = null; } },
    mark(m) { const p = P.get(m.id), e = p && first(p); if (e && !still()) e.animate([{ boxShadow: 'inset 0 0 0 3px rgba(168,85,247,.95)' }, { boxShadow: 'inset 0 0 0 3px rgba(168,85,247,0)' }], { duration: 1600, easing: 'ease-in' }); },
    measure(m) { let r = null; try { r = measure(); } catch (e) { /* the page bent a word we need */ } say({ jv: 'measure', n: m.n, r }); },
  };
  on('message', (e) => { if (e.source !== up) return; const m = e.data; if (!m || typeof m.jv !== 'string' || !Object.prototype.hasOwnProperty.call(DO, m.jv)) return; try { DO[m.jv](m); } catch (x) { if (errs.length < 6) errs.push(String(x && x.message).slice(0, 120)); } });
  on('click', (e) => {                                                        // while he points at a part, the tap is his finger and no click of the page
    const t = e.target; if (picks) { e.preventDefault(); e.stopPropagation(); const id = id1(t); if (id) say({ jv: 'pick', id }); } 
  }, true);
  on('keydown', (e) => { if (e.key === 'Escape' && e.isTrusted) say({ jv: 'esc' }); });
  let told = 0; on('scroll', () => { if (told) return; told = 1; later(() => { told = 0; say({ jv: 'y', v: W.scrollY, h: D.documentElement.scrollHeight }); }, 160); }, { passive: true });
  D.addEventListener('DOMContentLoaded', () => { const w = D.createTreeWalker(D.body, 128); const L = []; while (w.nextNode()) L.push(w.currentNode); for (const c of L) { if (c.data.slice(0, 3) === 'jv:') { const id = c.data.slice(3), b = L.find((x) => x.data === '/jv:' + id); if (b) { P.set(id, { a: c, b }); order.push(id); } } } ready = true; frame(() => frame(() => say({ jv: 'here' }))); later(() => say({ jv: 'here' }), 400); });
  /* the page's own script (page.js KIT: menus, sums, slides) talks to its parent; the locks close that door, so it gets this one, with two words only */
  /* the slide on show; the count is taken from the page as it is now, because slides come in while it is written */
  let deck = null, toldOf = '', goal = -1, goalT = 0; const tell = () => { if (!deck) return; const of = D.querySelectorAll('.slide').length, x = (+deck.n || 0) + '/' + of; if (x === toldOf) return; toldOf = x; say({ jv: 'slide', n: +deck.n || 0, of, notes: String(deck.notes || '').slice(0, 2000) }); };
  Object.defineProperty(W, '__jvp', { configurable: true, value: { postMessage(m) { if (m && m.k === 'slide') { deck = m; tell(); later(tell, 400); } else if (m && m.k === 'inputs' && m.v) { const v = {}; let i = 0; for (const k of Object.keys(m.v)) if (i++ < 80) v[String(k).slice(0, 60)] = +m.v[k] || 0; say({ jv: 'inputs', v }); } } } });
  void ready; void DARK; setInterval(() => say({ jv: 'beat' }), 2000); D.currentScript.remove();
}
const BASE = '*,::before,::after{box-sizing:border-box;-webkit-tap-highlight-color:transparent}html{-webkit-text-size-adjust:100%;text-size-adjust:100%}body{margin:0;overflow-wrap:break-word}img,svg,video,canvas{max-width:100%}button,input,select,textarea{font:inherit}';
function inner(thing, still) {
  const S = arr(thing && thing.sections), body = S.map((s) => `<!--jv:${s.id}-->${clean(s.html)}<!--/jv:${s.id}-->`).join(''), full = S.length > 0, cut = EMPTY.indexOf('<script>');
  return `${EMPTY.slice(0, cut)}<script>(${inside})(${JSON.stringify(DARK)})</script>${EMPTY.slice(cut)}<style>${BASE}${still ? '*,::before,::after{animation:none!important;transition:none!important}.kit [data-reveal]{opacity:1!important;transform:none!important}' : ''}</style><style>${full ? styleOf(thing.css) : ''}</style></head><body class="k-${String((thing && thing.kind) || 'site').replace(/[^a-z]/g, '')}">${body}<script>(function(parent){${KIT.replace(/<\/(?=script)/gi, '<\\/')}})(window.__jvp)</script></body></html>`.replace('<html lang="en">', full ? '<html lang="en">' : `<html lang="en" style="background:${DARK};color-scheme:dark">`);
}
const WALL = "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; media-src 'none'; font-src data:; connect-src 'none'; frame-src 'none'; form-action 'none'; base-uri 'none'";
const around = (doc, title) => `<!doctype html><html><head><meta http-equiv="Content-Security-Policy" content="${WALL}"><style>html,body,iframe{margin:0;border:0;padding:0;width:100%;height:100%;display:block;overflow:hidden;background:${DARK}}</style></head><body><iframe sandbox="allow-scripts" allow="" referrerpolicy="no-referrer" title="${attr(title)}" srcdoc="${attr(doc)}"></iframe><script>{let n=0;const f=document.querySelector('iframe'),p=parent;f.addEventListener('load',()=>{if(n++){f.remove();p.postMessage({jv:'gone'},'*')}})}</script></body></html>`;
const ID = /^[\w.:-]{1,60}$/, safeId = (s) => String(s == null ? '' : s).replace(/[^\w.:-]+/g, '-').slice(0, 60) || 'part';
const same = (t) => ({ ...t, sections: arr(t && t.sections).filter((s) => s && s.html != null).map((s) => ({ ...s, id: safeId(s.id) })) });

/** one page in two frames. hear(m) gets what it says, checked to be from exactly this page */
function pane(thing, { title, hear, still, W = window }) {
  const D = W.document, F = D.createElement('iframe'); let dead = false; for (const [k, v] of [['sandbox', 'allow-scripts'], ['allow', ''], ['referrerpolicy', 'no-referrer'], ['credentialless', ''], ['loading', 'eager'], ['title', title || 'Page']]) F.setAttribute(k, v);
  F.srcdoc = around(inner(thing, still), title || 'Page'); let count = 0, since = Date.now();
  const on = (e) => { const m = e.data; if (dead || !F.contentWindow || !m || typeof m !== 'object' || e.origin !== 'null') return; if (e.source === F.contentWindow) { if (m.jv === 'gone') hear({ jv: 'gone' }); return; } let kid = null; try { kid = F.contentWindow[0]; } catch (x) { return; } if (!kid || e.source !== kid) return; const T = Date.now(); if (T - since > 1000) { since = T; count = 0; } if (++count > 400) { if (count === 401) hear({ jv: 'loud' }); return; } if (typeof m.jv === 'string') hear(m); };
  W.addEventListener('message', on);
  return { el: F, send(m) { let k = null; try { k = F.contentWindow && F.contentWindow[0]; } catch (x) { /* gone */ } if (k) k.postMessage(m, '*'); }, kill() { dead = true; W.removeEventListener('message', on); F.remove(); } };
}

const num = (x) => (typeof x === 'number' && Number.isFinite(x) ? Math.round(x) : 0), str = (x, n = 60) => (typeof x === 'string' ? x.slice(0, n) : '');
/** what the frame counted, made safe: numbers and short plain words, and the same said in sentences for the one who repairs it */
function report(r, width) {
  if (!r || typeof r !== 'object') return null; const L = (k, f) => arr(r[k]).slice(0, 8).map(f), wide = L('wide', (x) => ({ part: str(x && x.part), what: str(x && x.what, 12), t: str(x && x.t, 40), by: num(x && x.by) })), small = L('small', (x) => ({ part: str(x && x.part), t: str(x && x.t, 40), h: num(x && x.h) })), dead = L('dead', (x) => str(x)), empty = L('empty', (x) => str(x)), pale = L('pale', (x) => ({ t: str(x && x.t, 40), k: +(x && x.k) || 0 })), errors = L('errors', (x) => str(x, 120)), edge = arr(r.edge).slice(0, 16).map((x) => ({ part: str(x && x.part), side: x && x.side === 'left' ? 'left' : 'right', t: str(x && x.t, 40) })), covered = L('covered', (x) => ({ part: str(x && x.part), t: str(x && x.t, 40), by: str(x && x.by, 30) })), over = num(r.over), w = `At ${width} px wide`, F = [];
  if (over > 2) F.push(`${w} the page is ${over} px too wide${wide.length ? `: ${wide.map((x) => `${x.what}${x.t ? ` "${x.t}"` : ''} in ${x.part || 'the page'} sticks out by ${x.by} px`).slice(0, 3).join('; ')}` : ''}.`);
  for (const x of small.slice(0, 4)) F.push(`${w} the button "${x.t || 'without words'}" in ${x.part || 'the page'} is only ${x.h} px high; 44 is the least a thumb needs.`); for (const x of dead) F.push(`The link ${x} goes to a part that does not exist.`); for (const x of empty) F.push(`The part ${x} is empty.`); for (const x of pale.slice(0, 4)) F.push(`The words "${x.t}" are too pale to read (contrast ${x.k}, 4.5 is needed).`); for (const x of covered.slice(0, 4)) F.push(`${w} "${x.by}" lies over the words "${x.t}" in ${x.part || 'the page'}; nothing may cover words.`); for (const x of edge) F.push(`${w} the words "${x.t}" in ${x.part} touch the ${x.side} edge of the screen.`); for (const x of errors) F.push(`A script stops with: ${x}`);
  const k = r.look && typeof r.look === 'object' ? r.look : {}; return { width, height: num(r.height), over, wide, small, dead, empty, pale, covered, edge, errors, words: num(r.words), faults: F, look: { bg: str(k.bg, 40), ink: str(k.ink, 40), head: str(k.head, 60), headInk: str(k.headInk, 40), face: str(k.face, 120), accent: str(k.accent, 40) } };
}
/** the thing at these widths in a frame nobody sees. Never throws, never waits longer than 8 seconds a width; what it could not look at is left out */
export async function measure(thing, widths = [390, 1280], W = window) {
  const out = []; if (!EMPTY || !thing) return out; const T = same(thing);
  for (const w of widths) out.push(await new Promise((ok) => {
    let n = 0, t = 0, p = null; const end = (r) => { clearTimeout(t); if (p) { p.kill(); p = null; } ok(r); }; t = setTimeout(() => end(null), 8000);
    p = pane(T, { title: 'Checking', W, still: true, hear(m) { if (!p) return; if (m.jv === 'here' && !n) { n = 1; setTimeout(() => p && p.send({ jv: 'measure', n }), 350); } else if (m.jv === 'measure' && m.n === n) end(report(m.r, w)); else if (m.jv === 'gone' || m.jv === 'loud') end(null); } });
    p.el.style.cssText = `position:fixed;left:0;top:0;width:${w}px;height:${w < 600 ? 800 : 860}px;border:0;opacity:0;pointer-events:none;z-index:-1;transform:translateX(-${w + 40}px)`; p.el.setAttribute('aria-hidden', 'true'); p.el.tabIndex = -1; W.document.body.append(p.el);
  })); return out.filter(Boolean);
}

/** a small still picture of a page, for the shelf, the versions and the looks: an svg picture with the page inside. A picture runs no script and loads nothing, in every browser. '' = it cannot be drawn
 *  (a game draws itself with a script: it gets its colours instead). o = { w, h } the size the page is laid out for, { from } the first section, { most } how many sections */
export function picture(thing, o = {}) {
  try {
    const t = same(thing), L = t.sections.slice(o.from || 0, (o.from || 0) + (o.most || 4)), w = o.w || 560, h = o.h || 420, html = L.map((s) => clean(s.html)).join('\n'); if (!html.trim() || /<canvas\b/i.test(html)) return '';
    const D = new DOMParser().parseFromString(`<!doctype html><html><head></head><body class="k-${String(t.kind || 'site').replace(/[^a-z]/g, '')}">${html}</body></html>`, 'text/html'); for (const x of D.querySelectorAll('script,style,link,meta,base,iframe,object,embed,video,audio')) if (!(x.tagName === 'STYLE' && x.closest('body'))) x.remove(); for (const x of D.querySelectorAll('*')) for (const a of [...x.attributes]) if (/^on/i.test(a.name) || !/^[A-Za-z_][\w.:-]*$/.test(a.name)) x.removeAttribute(a.name);
    for (const x of D.querySelectorAll('input')) if (x.value) x.setAttribute('value', x.value); const css = `${styleOf(t.css)}\n*,::before,::after{animation:none!important;transition:none!important}[data-reveal]{opacity:1!important;transform:none!important}body{margin:0;width:${w}px;height:${h}px;overflow:hidden!important}`, st = D.createElement('style'); st.textContent = css.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, ''); D.head.append(st);
    const x = new XMLSerializer().serializeToString(D.documentElement), svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><foreignObject x="0" y="0" width="${w}" height="${h}">${x}</foreignObject></svg>`; return svg.length > 900000 ? '' : 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
  } catch (e) { return ''; }
}

const WIDE = 1280, SLIM = 390;
export function createView(host, { onTap, onDead, onEsc, onScroll, onSlide, onInputs, still = false, W = window } = {}) {
  const D = W.document, box = D.createElement('div'); box.className = 'mv'; host.append(box); let P = null, next = null, here = false, size = 'fit', title = 'Page', queue = [], y = 0, css = '', ids = [], beat = 0, hand = 0, toTop = false, told = false, tick = 0, picking = false, nextT = 0, sl = 0;
  const live = (m) => { if (!P) return; if (!here) queue.push(m); else P.send(m); };
  const hear = (who) => (m) => {
    if (who() !== P && who() !== next) return; const mine = who() === P; if (mine) beat = Date.now(); if (mine && told && onDead) { told = false; onDead(''); }
    if (m.jv === 'here') { if (!mine) { swap(); return; } if (here) return; here = true; P.el.style.opacity = '1'; const q = queue; queue = []; q.forEach((x) => P.send(x)); return; } if (!mine) { if (m.jv === 'gone' || m.jv === 'loud') drop(); return; }
    if (m.jv === 'hand') hand = Date.now(); else if (m.jv === 'y') { y = num(m.v); if (onScroll) onScroll(y, num(m.h)); } else if (m.jv === 'pick' && ID.test(m.id) && onTap) onTap(m.id); else if (m.jv === 'slide' && onSlide && (sl = num(m.n)) >= 0) onSlide({ n: num(m.n), of: num(m.of), notes: str(m.notes, 2000) }); else if (m.jv === 'inputs' && onInputs && m.v && typeof m.v === 'object') { const v = {}; for (const [k, x] of Object.entries(m.v).slice(0, 80)) if (/^[\w-]{1,60}$/.test(k) && Number.isFinite(x)) v[k] = x; onInputs(v); } else if (m.jv === 'esc' && onEsc) onEsc(); else if (m.jv === 'gone' || m.jv === 'loud') { kill1(); if (onDead) onDead(m.jv === 'gone' ? 'This page tried to go somewhere else, so I closed it.' : 'This page would not stop talking, so I closed it.'); }
  };
  const put = (thing) => { let p = null; p = pane(thing, { title, W, still, hear: hear1(() => p) }); p.el.style.cssText = 'position:absolute;left:0;top:0;border:0;opacity:0;transform-origin:0 0;transition:opacity .22s linear;color-scheme:normal;background:transparent'; box.append(p.el); fit(p); return p; };
  const hear1 = hear, drop = () => { clearTimeout(nextT); if (next) { next.kill(); next = null; } }, kill1 = () => { drop(); if (P) { P.kill(); P = null; } here = false; queue = []; };
  function swap() { const old = P; clearTimeout(nextT); P = next; next = null; here = true; queue = []; beat = Date.now(); if (toTop) y = 0; else if (y) P.send({ jv: 'at', y }); toTop = false; if (sl) P.send({ jv: 'slide', n: sl, now: 1 }); P.send({ jv: 'deck' }); if (picking) P.send({ jv: 'pick', on: true }); P.el.style.zIndex = '2'; P.el.style.opacity = '1'; setTimeout(() => { if (old) old.kill(); if (P) P.el.style.zIndex = ''; }, 260); }
  /* a page as wide as the device it is shown for, made small to fit where it stands */
  function fit(p) { const w = box.clientWidth, h = box.clientHeight; if (!w || !h) return; for (const x of p ? [p] : [P, next]) if (x) { const real = size === 'computer' ? Math.max(WIDE, w) : size === 'phone' ? Math.min(SLIM, w) : w, k = w / real; x.el.style.width = real + 'px'; x.el.style.height = Math.ceil(h / k) + 'px'; x.el.style.transform = k === 1 ? '' : `scale(${k})`; } }
  const ro = W.ResizeObserver ? new W.ResizeObserver(() => fit()) : null; if (ro) ro.observe(box); else W.addEventListener('resize', () => fit());
  tick = setInterval(() => { if (!P || !here || D.hidden) { beat = Date.now(); return; } if (!told && Date.now() - beat > 8000) { told = true; if (onDead) onDead('This page does not answer. It may be counting something big.'); } }, 1000);
  return {
    get on() { return !!P; }, get y() { return y; }, get size() { return size; }, get ok() { return !!EMPTY; }, el: box,
    start(thing) { kill1(); y = 0; sl = 0; css = ''; ids = []; told = false; title = str(thing && thing.title, 60) || 'Page'; if (!EMPTY) { if (onDead) onDead('The closed frame is missing here, so I show nothing.'); return; } const T = thing ? same(thing) : null; if (T && T.sections.length) { css = T.css || ''; ids = T.sections.map((s) => s.id); } P = put(T); beat = Date.now(); },
    css(t) { css = styleOf(t); live({ jv: 'css', v: css }); }, order(L) { ids = arr(L).map(safeId); live({ jv: 'order', ids }); },
    part(s, o = {}) { const id = safeId(s.id), html = o.live ? sofar(s.html) : String(s.html || ''); if (!html.trim() || html.length > MAX) return; live({ jv: 'part', id, html: clean(html), live: !!o.live, again: !!o.again, follow: o.follow !== false }); },
    /** the same page once more, whole: every script runs in the order of the page, as it will where he puts it */
    settle(thing, top) { toTop = !!top && Date.now() - hand > 6000; drop(); if (!EMPTY || !arr(thing && thing.sections).length) return; const T = same(thing); title = str(T.title, 60) || title; css = T.css || ''; ids = T.sections.map((s) => s.id); if (!P) { P = put(T); return; } next = put(T); nextT = setTimeout(drop, 9000); },
    slide(by) { sl = Math.max(0, sl + by); live({ jv: 'slide', by }); },
    size(s) { size = s; fit(); }, go(id, soft) { live({ jv: 'go', id: safeId(id), soft }); }, mark(id) { live({ jv: 'mark', id: safeId(id) }); }, pick(on) { picking = !!on; live({ jv: 'pick', on: picking }); }, fit: () => fit(),
    focus() { if (P) try { P.el.focus({ preventScroll: true }); P.el.contentWindow[0].focus(); } catch (e) { /* not there */ } },
    kill() { clearInterval(tick); if (ro) ro.disconnect(); kill1(); box.remove(); },
  };
}
