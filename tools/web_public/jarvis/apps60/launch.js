// OPENING THE APP FROM A WEB PAGE ON AN iPHONE (team PHONE, 2027-01-01). What iOS really does, with sources: apps60/PHONE.md.
//   A fresh tap + the maker's https link = the app opens, no question asked; without the app the same link is the web page. That is the first choice.
//   A custom address (spotify:, photos-redirect:) = iOS asks "Open in ...?" first. No tap behind it (he talked): a page cannot open an app, so a real button stands there, as big as his thumb.
//   Nobody tells the page whether it worked. It sees one thing: the page goes out of sight. That is kept per app, so the better way is taken next time.
// createLauncher({ win, mem }) -> { tapped(), open(door, { by }) -> 'web' | 'app' | '' , button(door) -> <a>, show(door), stop() }      mem = { have(id, yes?) }
const LOOK = 2600, D = (w) => w.document;
export function createLauncher({ win, mem, later = (f, ms) => setTimeout(f, ms), note = () => {} }) {
  let plate = null, timer = 0, watch = null, turn = 0;
  /** did his own finger do something a moment ago? Only then an iPhone lets a page open an app */
  const tapped = () => { const u = win.navigator && win.navigator.userActivation; return !!(u && u.isActive); };
  /** the page goes out of sight = the app is there. Still in sight = it is not, or iOS is asking him: only the first is certain */
  function look(door, how, on) {
    if (watch) watch(); const d = D(win); let over = false, t = 0; const end = () => { over = true; d.removeEventListener('visibilitychange', gone); win.removeEventListener('pagehide', gone); clearTimeout(t); watch = null; };
    function gone() { if (over || (d.visibilityState && d.visibilityState !== 'hidden')) return; end(); if (how === 'app') mem.have(door.id, true); note({ id: door.id, opened: true }); } d.addEventListener('visibilitychange', gone); win.addEventListener('pagehide', gone); watch = end;
    t = later(() => { if (over) return; end(); if (on) on(); }, LOOK);
  }
  const away = (href) => { if (win.__jdoors) win.__jdoors.push(href); if (/^https:/i.test(href)) { const w = win.open(href, '_blank', 'noopener'); return w !== undefined; } win.location.href = href; return true; };
  /** opens at once where the phone allows it -> which address was used, '' = the button has to do it */
  function open(door, op) {
    const o = op || {}, t = o.tap || tapped(), known = mem.have(door.id); let how = door.first; if (known === false && door.web) how = 'web'; if (how === 'web' && !door.web) how = 'app'; if (how === 'app' && !door.app) how = 'web';
    if (!t && !(how === 'app' && known === true)) { if (!(door.app && known === true)) return ''; how = 'app'; }          // he talked: only an address that worked on this phone before is tried by itself
    look(door, how, () => { if (how === 'app' && t) late(door); }); return away(how === 'web' ? door.web : door.app) ? how : '';
  }
  /** the app's own address did nothing for two and a half seconds (or iOS is still asking him): the web page stands beside it */
  function late(door) { if (!door.web) return; const a = [...D(win).querySelectorAll('a[data-door]')].find((x) => x.dataset.door === door.id && x.getClientRects().length); if (!a || a.parentNode.querySelector('a[data-door$=":web"]')) return; a.after(button({ ...door, id: door.id + ':web', app: '', first: 'web', label: 'On the web' })); }
  function dress(a, door) {
    const known = mem.have(door.id), web = door.web && (door.first === 'web' || known === false || !door.app); a.dataset.door = door.id; a.dataset.how = web ? 'web' : 'app'; a.classList.add('jgo', ...(door.fold ? ['jbig'] : ['keep', 'jdoor']));          // jbig = the page shows it only after "More"
     a.textContent = door.label; a.href = web ? door.web : door.app; if (web && !door.here) { a.target = '_blank'; a.rel = 'noopener'; }
    a.addEventListener('click', () => { if (door.pick) door.pick(); if (door.here) return hide(); if (win.__jdoors) win.__jdoors.push(a.href); const how = a.dataset.how; look(door, how, () => { if (how === 'app') late(door); }); hide(); }); return a;          // the tap itself is the link's: an iPhone trusts nothing more than that
  }
  const button = (door) => dress(D(win).createElement('a'), door);
  const CSS = '.jacts:has(>.jdoor){justify-content:center}.jdoor{display:inline-flex!important;align-items:center;justify-content:center;min-height:56px!important;padding:0 26px!important;border-radius:28px!important;font-size:19px!important;text-decoration:none}#jdoor{position:fixed;left:16px;right:16px;bottom:calc(112px + env(safe-area-inset-bottom));z-index:60;display:flex;justify-content:center}#jdoor .jdoor{min-height:60px;min-width:220px;background:#7c3aed;color:#fff;font:700 19px/1.2 system-ui,-apple-system,sans-serif;box-shadow:0 0 0 1px rgba(196,160,255,.5)}#jdoor[hidden]{display:none}';
  const style = () => { if (!D(win).getElementById('jdoor-css')) { const s = D(win).createElement('style'); s.id = 'jdoor-css'; s.textContent = CSS; D(win).head.append(s); } };
  function hide() { clearTimeout(timer); if (plate) { plate.remove(); plate = null; } }
  /** the button stands under the answer; where no answer is drawn (a live talk, another page) it stands by itself over the bottom */
  function show(door, more) {
    hide(); style(); const mine = ++turn, seen = () => [...D(win).querySelectorAll('a[data-door]')].some((a) => a.dataset.door === door.id && a.getClientRects().length), box = D(win).querySelector('#ans .jacts');
    const draw = () => { if (mine !== turn || !box || seen()) return; const mineToo = [door, ...(more || [])].flatMap((d) => [d.web, d.app]).filter(Boolean); for (const a of [...box.querySelectorAll('a.jgo')]) if (mineToo.includes(a.href) || mineToo.includes(a.getAttribute('href'))) a.remove();          // the page drew them from r.apps: each stands there once
       box.prepend(button(door)); (more || []).forEach((x) => box.append(button(x))); box.hidden = false; };
    const drawn = () => { win.removeEventListener('jarvis:reply', drawn); draw(); }; win.addEventListener('jarvis:reply', drawn); later(() => win.removeEventListener('jarvis:reply', drawn), 20000);          // the page clears its buttons when the answer comes: ours go in right after
    timer = later(() => { if (mine === turn && D(win).getElementById('ans') && D(win).getElementById('ans').dataset.busy !== '1') draw(); if (mine !== turn || seen() || !D(win).body) return; plate = D(win).createElement('div'); plate.id = 'jdoor'; plate.append(button(door)); D(win).body.append(plate); timer = later(hide, 30000); }, 1100);
  }
  return { tapped, open, button, show, hide, stop() { hide(); if (watch) watch(); } };
}
