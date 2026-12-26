/* ONE CLIENT, EVERY TOOL (agency captain 2026-12-26). He adds a client once on the client desk (portal/desk.html, 'agency.clients.v1');
   every agency tool then offers that same client, so nothing is typed twice. A tool adds one line:
     import {offer} from '../oneclient.js?v=1'; offer('ads', intake => { ... });
   use(intake) gets a fresh copy of the intake (the shape of tests/fixtures/w26_made_up_client.json). Return false = he said no.
   The client desk links here with ?client=<id>: that client then opens by itself, with a way back.
   No client yet = nothing is drawn. Only names are shown; everything stays on this phone and nothing is sent. */
export const DESK = 'agency.clients.v1';
export function clients(raw) {
  try {
    const o = JSON.parse(raw === undefined ? localStorage.getItem(DESK) : raw), seen = new Set();
    return (o && Array.isArray(o.list) ? o.list : []).filter((p) => p && p.id && p.intake && typeof p.intake === 'object' && String(p.intake.name || '').trim() && !seen.has(p.id) && seen.add(p.id))
      .map((p) => ({ id: String(p.id), name: String(p.intake.name).trim().slice(0, 80), sample: !!(p.sample || p.intake.sample), intake: p.intake }));
  } catch (e) { return []; }
}
const CSS = `.onec{box-sizing:border-box;display:flex;flex-wrap:wrap;align-items:center;gap:8px;width:calc(100% - 32px);max-width:720px;margin:12px auto;padding:12px 16px;border:1px solid color-mix(in srgb,currentColor 22%,transparent);border-radius:14px;font-size:16px;line-height:1.35}
.onec label{flex:1 1 100%;font-size:15px;font-weight:600}.onec select{flex:1 1 180px;min-width:0;min-height:44px;padding:0 10px;border-radius:10px;border:1px solid color-mix(in srgb,currentColor 45%,transparent);background:Canvas;color:CanvasText;font:inherit;font-weight:500}
.onec button{min-height:44px;padding:0 18px;border:0;border-radius:10px;background:currentColor;font:inherit;font-weight:650;color:inherit;cursor:pointer}.onec button span{color:var(--onec-paper,Canvas)}
.onec a{flex:1 1 100%;display:inline-flex;align-items:center;min-height:44px;color:inherit;font-weight:600}.onec a[hidden]{display:none}
.onec select:focus-visible,.onec button:focus-visible,.onec a:focus-visible{outline:3px solid currentColor;outline-offset:2px}`;
export function offer(tool, use, before) {
  const L = clients(); if (!L.length) return null;
  const mk = (t, p) => Object.assign(document.createElement(t), p), box = mk('section', { className: 'onec' });
  box.setAttribute('aria-label', 'Your clients');
  const lab = mk('label', { htmlFor: 'onec-' + tool, textContent: 'Use one of your clients here' }), sel = mk('select', { id: 'onec-' + tool }), b = mk('button', { type: 'button' });
  const back = mk('a', { textContent: 'Back to this client on the client desk', hidden: true });
  b.append(mk('span', { textContent: 'Use' }));
  for (const c of L) sel.append(mk('option', { value: c.id, textContent: c.name + (c.sample ? ' (sample)' : '') }));
  const open = () => {
    const c = clients().find((x) => x.id === sel.value); if (!c) return;
    let ok = false; try { ok = use(JSON.parse(JSON.stringify(c.intake))) !== false; } catch (e) { lab.textContent = 'That client could not be opened here. Check the details on the client desk.'; return; }
    if (ok) { lab.textContent = c.name + ' is open here'; back.href = new URL('portal/desk.html#' + encodeURIComponent(c.id), import.meta.url).href; back.hidden = false; scrollTo({ top: 0 }); }
  };
  b.onclick = open;
  const st = mk('style', { textContent: CSS }), dark = document.documentElement.getAttribute('data-theme') === 'dark'; box.style.colorScheme = dark ? 'dark' : 'light';
  new MutationObserver(() => { box.style.colorScheme = document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light'; }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  document.head.append(st); box.append(lab, sel, b, back);
  const at = before && document.querySelector(before); if (at) at.before(box); else if (document.querySelector('main')) document.querySelector('main').after(box); else document.body.append(box);   // never inside main: tools redraw it
  const want = new URLSearchParams(location.search).get('client');
  if (want && L.some((c) => c.id === want)) { sel.value = want; history.replaceState(null, '', location.pathname + location.hash); open(); }   // once: a reload later never opens it over newer work
  return box;
}
