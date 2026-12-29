// The change desk. Everything stays in this browser; he approves every change before it is written into the client's file.
import { $, $$, esc, themeButton, toast, copy, download } from '../portal/kit.js?v=2';
import * as DS from '../portal/deskstore.js?v=2';
import { sample } from '../portal/sample.js?v=2';
import { read } from './changecore.js?v=1';
import * as S from './sitecore.js?v=1';
import * as W from './show.js?v=1';
import { nextFor } from './row.js?v=1';
const K = DS.K, app = $('#app'), LOG = 'agency.changes.v1', q = new URLSearchParams(location.search), today = K.today();
let B, L = [], p = null, ex = false, media = {}, now = null, pend = null, page = 'index.html', side = 'after', text = '';
themeButton($('#theme'));

// ---- photos: too big for the list, so they lie in this browser's own store
const db = () => new Promise((ok, no) => { const r = indexedDB.open('agency-live', 1); r.onupgradeneeded = () => r.result.createObjectStore('p'); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
const store = async (mode, f) => { const d = await db(); return new Promise((ok, no) => { const t = d.transaction('p', mode), r = f(t.objectStore('p')); t.oncomplete = () => ok(r.result); t.onerror = () => no(t.error); }); };
const getMedia = async (id) => { try { return (await store('readonly', (s) => s.get(id))) || {}; } catch { return {}; } };
async function shrink(file, max = 1600) {
  const u = URL.createObjectURL(file), i = new Image(); try { i.src = u; await i.decode(); } finally { URL.revokeObjectURL(u); }
  const k = Math.min(1, max / Math.max(i.naturalWidth, i.naturalHeight)), c = document.createElement('canvas'); c.width = Math.round(i.naturalWidth * k); c.height = Math.round(i.naturalHeight * k); c.getContext('2d').drawImage(i, 0, 0, c.width, c.height);
  const png = max < 1000 && /png|svg/.test(file.type); return { src: c.toDataURL(png ? 'image/png' : 'image/jpeg', 0.82), w: c.width, h: c.height };
}
const logs = () => { try { const o = JSON.parse(localStorage.getItem(LOG) || '{}'); return o && typeof o === 'object' ? o : {}; } catch { return {}; } };
let exLog = [];
const log = () => (ex ? exLog : Array.isArray(logs()[p.id]) ? logs()[p.id] : []);
function addLog(e) { if (ex) { exLog = [...exLog, e]; return; } const o = logs(); o[p.id] = [...log(), e].slice(-60); localStorage.setItem(LOG, JSON.stringify(o)); }

function save() { if (ex) return true; try { L = DS.read(); const i = L.findIndex((x) => x.id === p.id); if (i < 0) { toast('This client is no longer on the client desk'); return false; } L[i] = p; DS.write(L); return true; } catch { toast('This phone could not save it'); return false; } }
const rebuild = async () => { now = await W.site(p.intake, media); };

function empty() {
  app.innerHTML = `<section class="lv-h" style="padding-top:32px"><h1>No client yet</h1><p class="soft" style="margin:12px 0 24px;max-width:44ch">When a shop says yes, tap it on the Agency page. Its finished website opens here, and you type the changes they ask for.</p><div class="row"><a class="btn main" href="?example=1">Try it with a made-up shop</a><a class="btn" href="../portal/desk.html">Client desk</a></div></section>`;
}
const frame = (id, name) => `<figure class="${id === 'fb' ? 'bef' : 'aft'}">${name ? `<figcaption>${name}</figcaption>` : ''}<div class="fr"><iframe id="${id}" title="${name || 'The website'}"></iframe></div></figure>`;
function draw() {
  document.title = p.intake.name; const it = p.intake, n = nextFor(p, B, today), H = log(), rounds = B.revision_rounds || 2, used = H.filter((x) => !x.undone).length, live = p.done.live, miss = now ? now.missing : [];
  const tip = ['Saturday 9 to 1', 'Closed January 18', 'Add Brunswick to the towns', 'New photo at the top'];
  app.innerHTML = `<div class="lv"><section class="lv-h"><h1>${esc(it.name)}</h1><p class="soft">${esc([it.trade === 'hvac' ? 'Heating and cooling' : it.trade.charAt(0).toUpperCase() + it.trade.slice(1), it.town].filter(Boolean).join(' in '))}${p.sample ? ' <span class="tag">Made up</span>' : ''}</p>${!ex && L.length > 1 ? `<label class="small" for="who" style="display:block;margin-top:14px">Client</label><select id="who" style="margin-top:4px">${L.map((x) => `<option value="${esc(x.id)}"${x.id === p.id ? ' selected' : ''}>${esc(x.intake.name)}</option>`).join('')}</select>` : ''}</section>
<div class="stack"><section class="say"><h2><label for="t">What do they want changed?</label></h2><p class="soft">Paste their message. Plain words are fine.</p><textarea id="t" placeholder="Saturday 9 to 1. New phone (301) 555-0177.">${esc(text)}</textarea>
<div class="row"><button class="btn main" id="go" type="button">Show me</button>${pend ? '<button class="btn quiet" id="drop" type="button">Forget it</button>' : ''}</div>${text || pend ? '' : `<div class="chips">${tip.map((x) => `<button class="chip" type="button" data-tip="${esc(x)}">${esc(x)}</button>`).join('')}</div>`}<div id="res" aria-live="polite">${pend ? result() : ''}</div></section>
${pend ? '' : `<section class="now"><h2>Next: ${esc(n.title)}</h2><p class="soft">${esc(n.why)}</p><div class="row">${n.step ? `<button class="btn" type="button" data-step="${n.step}">${esc(n.done || 'Done')}</button>` : ''}${now && (n.step === 'draft' || n.step === 'changes') ? '<button class="btn" id="link" type="button">Copy the link for them</button>' : ''}${ex ? '' : `<a class="btn quiet" href="../portal/desk.html#${encodeURIComponent(p.id)}">Open on the client desk</a>`}</div>${now && (n.step === 'draft' || n.step === 'changes') && ((media.photos || []).length || media.logo) ? '<p class="soft small">Pictures are too big for the link. Show those on your phone, or send screenshots.</p>' : ''}</section>
<section><h2>Put it online</h2>${ex ? '<p class="soft">A made-up shop never goes live. With a real client, the finished site is saved here as one file.</p>' : !now ? '<p class="soft">The site maker saves this one.</p>' : miss.length ? `<p class="soft">Still missing:</p><ul class="need">${miss.map((x) => `<li>${esc(x)}</li>`).join('')}</ul><a class="btn" style="margin-top:8px" href="../portal/desk.html#${encodeURIComponent(p.id)}/info">Type it in</a>${miss.some((x) => /^their yes/.test(x)) ? '<label class="tick" style="margin-top:12px"><input type="checkbox" id="prom"><span>I read them these promises and they said yes.</span></label>' : ''}` : `<p class="soft" style="margin-bottom:12px">Everything is there. Save the file, then drop it on the host (app.netlify.com/drop).</p><button class="btn main" id="zip" type="button">Save the finished site</button>`}
${ex ? '' : '<p style="margin-top:12px"><button class="btn quiet sm" id="file" type="button">Save the client file for Claude</button></p>'}</section>
<section><h2>Changes so far</h2>${H.length ? `<p class="soft">${live ? `Small edits are in the care plan, up to ${B.care_plan.edit_minutes} minutes a month.` : used > rounds ? `Round ${used}. ${rounds} are included: agree a price before more.` : `Round ${used} of ${rounds} included.`}</p><ul class="log">${[...H].reverse().slice(0, 12).map((x) => `<li><span class="d">${esc(K.niceDay(x.d))}</span><br>${x.undone ? '<s>' : ''}${x.did.map(esc).join('<br>')}${x.undone ? '</s> taken back' : ''}</li>`).join('')}</ul>${H[H.length - 1].before && !H[H.length - 1].undone ? '<button class="btn quiet sm" id="undo" type="button">Take the last one back</button>' : ''}` : '<p class="soft">None yet.</p>'}</section>`}</div>
<section class="view" aria-label="The website">${now ? `<div class="tabs" role="group" aria-label="Page">${W.PAGES.map(([f, t]) => `<button type="button" data-pg="${f}" aria-pressed="${f === page}" aria-selected="${f === page}">${t}</button>`).join('')}</div>${pend && pend.after ? `<div class="ba" role="group" aria-label="Before or after"><button type="button" data-side="before" aria-pressed="${side === 'before'}">Before</button><button type="button" data-side="after" aria-pressed="${side === 'after'}">After</button></div><div class="two2 pair" data-on="${side}">${frame('fb', 'Before')}${frame('fa', 'After')}</div>` : `<div class="two2">${frame('fa', '')}</div>`}` : `<p class="soft">We have no draft look for this trade yet. <a href="../factory/make.html?client=${encodeURIComponent(p.id)}">Make this site with the site maker</a>.</p>`}</section></div>`;
  frames();
}
function frames() {
  if (!now) return; const go = (f) => { if (W.PAGES.some((x) => x[0] === f)) { page = f; $$('[data-pg]').forEach((b) => { const on = b.dataset.pg === f; b.setAttribute('aria-pressed', on); b.setAttribute('aria-selected', on); }); frames(); } };
  const a = $('#fa'), b = $('#fb'), at = pend && pend.at; if (b) W.draw(b, now.files, page, go, at); if (a) W.draw(a, (pend && pend.after ? pend.after : now).files, page, go, at); fit();
}
const fit = () => $$('.fr').forEach((f) => { if (f.clientWidth) f.firstElementChild.style.transform = `scale(${f.clientWidth / 390})`; });
addEventListener('resize', fit);

function result() {
  const R = pend.r, wait = pend.need.filter((x) => !x.ok); let h = '<ul class="did">';
  for (const d of R.done) h += `<li><b>${esc(d.what)}</b>${d.from === 'nothing' ? '' : `<span class="was">${esc(d.from)}</span><br>`}${esc(d.to)}${d.note ? `<p class="nt">${esc(d.note)}</p>` : ''}</li>`;
  pend.need.forEach((x, i) => {
    const pl = S.placesOf(now.look), opt = [...pl.map((k) => [k, S.PLACE_NAMES[k]]), ...(media.photos || []).map((m, j) => (pl.includes(m.place) ? null : ['was:' + j, `photo ${j + 1} under Our work`])).filter(Boolean), ['more', 'a new one under Our work']], rm = (media.photos || []).map((m, j) => ['was:' + j, pl.includes(m.place) ? S.PLACE_NAMES[m.place] : `photo ${j + 1} under Our work`]);
    h += `<li><b>${esc(x.what)}</b>${x.ok ? esc(x.ok) : x.photo === 'remove' ? (rm.length ? `<div class="pickp"><label class="small" for="w${i}">Which one?</label><select id="w${i}">${rm.map(([v, t]) => `<option value="${v}">${esc(t)}</option>`).join('')}</select><button class="btn" type="button" data-rm="${i}">Take it off</button></div>` : '<p class="nt">There is no photo of theirs on the site yet.</p>')
      : `<div class="pickp">${x.photo === 'logo' ? '' : `<label class="small" for="w${i}">Which picture?</label><select id="w${i}">${opt.map(([v, t]) => `<option value="${v}"${v === x.place ? ' selected' : ''}>${esc(t)}</option>`).join('')}</select>${x.place && !pl.includes(x.place) ? '<p class="nt">The top of this look is its own moving scene, so the photo goes here instead.</p>' : ''}`}<label class="btn filebtn">Choose the picture<input type="file" accept="image/*" data-file="${i}"></label></div>`}</li>`; });
  if (R.left.length) h += `<li class="hand"><b>I could not do this one</b>${R.left.map((x) => `<p>${esc(x)}</p>`).join('')}<p class="nt">Say it another way, or give it to Claude.</p><button class="btn quiet sm" type="button" id="hand">Copy it for Claude</button></li>`;
  h += '</ul>'; if (pend.after) h += `<div class="ok"><button class="btn main" id="yes" type="button">Approve</button><button class="btn" id="no" type="button">Not like this</button></div>${wait.length ? '<p class="soft small" style="margin-top:8px">The picture is not in yet. You can approve the rest now.</p>' : ''}`;
  return h;
}
async function show() {
  text = $('#t').value.trim(); if (!text) { $('#t').focus(); return; } const r = read(text, p.intake, { today, page: now ? W.wordsOf(now.files) : '' });
  pend = { r, need: r.need, media: { ...media, photos: [...(media.photos || [])] }, after: null, at: '' }; await prepare(r.done[0] && r.done[0].at); draw();
  const res = $('#res'); if (res && innerWidth < 900) res.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' });
}
async function prepare(at) { const any = pend.r.done.length || pend.need.some((x) => x.ok); pend.after = any ? await W.site(pend.r.next, pend.media) : null; pend.at = at || ''; if (at && W.PLACE[at]) page = W.PLACE[at]; side = 'after'; }
async function approve() {
  const before = JSON.parse(JSON.stringify(p.intake)), did = [...pend.r.done.map((d) => `${d.what}: ${d.to}`), ...pend.need.filter((x) => x.ok).map((x) => x.ok)], pic = pend.need.some((x) => x.ok), wait = pend.need.filter((x) => !x.ok).map((x) => x.said), old = p.intake;
  p.intake = pend.r.next; if (!save()) { p.intake = old; return; } if (pic) { media = pend.media; if (!ex) try { await store('readwrite', (s) => s.put(media, p.id)); } catch { toast('The words are saved. This phone could not keep the picture.'); } }
  const all = log(); if (all.length && all[all.length - 1].before) delete all[all.length - 1].before; if (!ex && all.length) { const o = logs(); o[p.id] = all; localStorage.setItem(LOG, JSON.stringify(o)); }
  addLog({ d: today, said: text.slice(0, 600), did, ...(pic ? {} : { before }) }); text = [...wait, ...pend.r.left.filter((x) => !x.startsWith('The list holds'))].join('\n'); pend = null; await rebuild(); draw(); toast(ex ? 'Approved. Only here, it is an example' : 'Approved and saved');
}
async function saveSite() {
  const b = $('#zip'); b.disabled = true; b.textContent = 'Making it';
  try {
    const { zipBytes } = await import('../factory/engine.js?v=1'), names = {}, ext = (u) => (/^data:image\/png/.test(u) ? 'png' : 'jpg'), bin = (u) => Uint8Array.from(atob(u.split(',')[1]), (c) => c.charCodeAt(0)), files = {};
    const photos = (media.photos || []).map((m, i) => { const f = `img/photo-${i + 1}.${ext(m.src)}`; files[f] = bin(m.src); return { ...m, src: f }; }); let logo = ''; if (media.logo) { logo = `img/logo.${ext(media.logo)}`; files[logo] = bin(media.logo); }
    const r = await W.site(p.intake, { photos, logo }, { live: true, kit: '' }); Object.assign(files, r.files);
    await Promise.all(r.kit.map(async (f) => { const x = await fetch('../f/kit/' + f); if (!x.ok) throw new Error('A file did not arrive. Try again with a better signal.'); files[f] = new Uint8Array(await x.arrayBuffer()); names[f] = 1; }));
    download(`${r.slug}-website.zip`, zipBytes(files), 'application/zip'); toast('Saved. Now drop it on the host');
  } catch (e) { toast(e.message || 'That did not work'); if (/Check first/.test(e.message)) { const c = document.createElement('div'); c.innerHTML = `<p class="err">${esc(e.message)}</p><label class="tick"><input type="checkbox" id="proof"><span>I saw the proof.</span></label>`; b.after(c); $('#proof').onchange = () => { p.intake.site = { ...(p.intake.site || {}), proof_ok: true }; save(); c.remove(); }; } }
  b.disabled = false; b.textContent = 'Save the finished site';
}
app.addEventListener('click', async (e) => {
  const b = e.target.closest('button'); if (!b) return; const d = b.dataset;
  if (d.tip) { $('#t').value = d.tip; return show(); }
  if (d.pg) { page = d.pg; if (pend) pend.at = ''; $$('[data-pg]').forEach((x) => { x.setAttribute('aria-pressed', x === b); x.setAttribute('aria-selected', x === b); }); return frames(); }
  if (d.side) { side = d.side; $('.two2').dataset.on = side; $$('[data-side]').forEach((x) => x.setAttribute('aria-pressed', x === b)); return fit(); }
  if (d.step) { K.setStep(p, d.step, true, today); if (save()) { draw(); toast('Ticked. You can take it back on the client desk'); } return; }
  if (d.rm) { const x = pend.need[+d.rm], j = +$('#w' + d.rm).value.slice(4), was = pend.media.photos[j]; pend.media.photos = pend.media.photos.filter((m) => m !== was); x.ok = 'Picture taken off'; await prepare(); return draw(); }
  switch (b.id) {
    case 'go': return show();
    case 'drop': case 'no': pend = null; if (b.id === 'drop') text = ''; else text = $('#t').value; draw(); if (b.id === 'no') $('#t').focus(); return;
    case 'yes': b.disabled = true; return approve();
    case 'hand': return copy(`Website change for ${p.intake.name} that the change desk could not read:\n${pend.r.left.join('\n')}`, 'Copied. Paste it to Claude');
    case 'undo': { const H = log(), l = H[H.length - 1]; p.intake = l.before; if (!save()) return; l.undone = true; delete l.before; if (!ex) { const o = logs(); o[p.id] = H; localStorage.setItem(LOG, JSON.stringify(o)); } await rebuild(); draw(); return toast('Taken back'); }
    case 'link': return copy(new URL('see.html#f=' + await K.encodeIntake(p.intake), location.href).href, 'Link copied. You send it yourself');
    case 'file': return download(`${(now && now.slug) || 'client'}-intake.json`, JSON.stringify({ ...p.intake, ...(media.photos && media.photos.length ? { photos: media.photos.map((m) => ({ src: m.src, place: m.place || '' })) } : {}), ...(media.logo ? { logo: media.logo } : {}) }, null, 1));
    case 'zip': return saveSite();
  }
});
app.addEventListener('change', async (e) => {
  const t = e.target; if (t.id === 'who') { location.search = '?client=' + encodeURIComponent(t.value); return; }
  if (t.id === 'prom') { p.intake.site = { ...(p.intake.site || {}), promises_ok: true }; if (save()) { now = await W.site(p.intake, media); draw(); } return; } if (!t.dataset.file || !t.files[0]) return;
  const i = +t.dataset.file, x = pend.need[i], w = x.photo === 'logo' ? 'logo' : $('#w' + i).value;
  try { const s = await shrink(t.files[0], w === 'logo' ? 480 : 1600), P = pend.media.photos; let at = 'gallery';
    if (w === 'logo') { pend.media.logo = s.src; at = ''; x.ok = 'New logo'; } else if (w === 'more') { P.push({ ...s, place: '' }); x.ok = 'New picture under Our work'; } else if (w.startsWith('was:')) { P[+w.slice(4)] = { ...s, place: P[+w.slice(4)].place }; x.ok = 'Picture swapped under Our work'; } else { pend.media.photos = P.filter((m) => m.place !== w).concat([{ ...s, place: w }]); x.ok = `New picture: ${S.PLACE_NAMES[w].replace(/^the /, '')}`; at = 'photo:' + w; }
    await prepare(at); draw();
  } catch { toast('This picture could not be read. Try a jpg or a screenshot'); }
});

(async () => {
  try { B = await DS.book(); } catch { app.innerHTML = '<p class="err" style="padding-top:32px">No signal. Try again in a moment.</p>'; return; }
  try { L = DS.read(); } catch { app.innerHTML = '<p class="err" style="padding-top:32px">The client list on this phone could not be read. Bring back a backup on the client desk.</p>'; return; }
  if (q.has('example')) { ex = true; p = sample(B, today, 'build'); p.sample = true; p.intake = K.clean({ ...p, intake: { ...p.intake, site: { look: 'asks', seed: 0 } } }).intake; } else p = L.find((x) => x.id === q.get('client')) || L[0];
  if (!p) return empty(); if (!ex) media = await getMedia(p.id); await W.fixLook(p.intake); await rebuild(); draw();
})();
