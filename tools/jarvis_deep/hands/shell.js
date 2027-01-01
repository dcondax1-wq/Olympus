/* JARVIS as an app on his computer (APPHANDS): his icon, his window, the menu bar item (Windows: the tray), the keys that bring him up, notices, floating.
 * Only what the person allowed is switched on, and nothing asks by itself when the page loads: the first ask comes from something he did (index.js, allow()).
 * The system refuses a global key with one modifier, so Option+Space and Alt+J cannot be had: Option+Shift+Space on the Mac, Alt+Shift+J on the PC. */
export const PERMISSIONS = ['full-access', 'overlay', 'shortcuts', 'notifications', 'menu-bar'];
const CHORDS = { mac: ['Alt+Shift+Space', 'Alt+Shift+J'], win: ['Alt+Shift+J', 'Control+Shift+Space'] };
const WORDS = { mac: { Alt: 'Option', Control: 'Control' }, win: { Control: 'Ctrl' } };
/** the violet machine on black, as an icon; template = black on nothing, for the menu bar */
export function icon(doc, size, template) {
  const c = doc.createElement('canvas'); c.width = c.height = size; const g = c.getContext('2d'); if (!g) return ''; const k = size / 256, r = (x) => x * k;
  g.translate(size / 2, size / 2); const ring = (rad, w, col, a0 = 0, a1 = Math.PI * 2) => { g.beginPath(); g.lineWidth = r(w); g.strokeStyle = col; g.arc(0, 0, r(rad), a0, a1); g.stroke(); };
  if (template) { const b = '#000'; ring(104, 16, b, 0.35, 5.6); ring(66, 12, b); g.fillStyle = b; g.beginPath(); g.arc(0, 0, r(30), 0, 7); g.fill(); return c.toDataURL('image/png'); }
  const R = r(104), q = r(46); g.fillStyle = '#05030b'; g.beginPath(); g.moveTo(-R + q, -R); g.arcTo(R, -R, R, R, q); g.arcTo(R, R, -R, R, q); g.arcTo(-R, R, -R, -R, q); g.arcTo(-R, -R, R, -R, q); g.closePath(); g.fill();
  const h = g.createRadialGradient(0, 0, 0, 0, 0, r(92)); h.addColorStop(0, '#f3ecff'); h.addColorStop(0.16, '#b794ff'); h.addColorStop(0.42, 'rgba(124,58,237,.55)'); h.addColorStop(1, 'rgba(76,29,149,0)'); g.fillStyle = h; g.beginPath(); g.arc(0, 0, r(92), 0, 7); g.fill();
  ring(78, 4, '#a78bfa'); for (let i = 0; i < 12; i++) ring(66, 9, i % 3 ? '#7c3aed' : '#c4b5fd', i * Math.PI / 6 + 0.06, (i + 1) * Math.PI / 6 - 0.06); ring(48, 3, '#ddd6fe'); g.fillStyle = '#fbf9ff'; g.beginPath(); g.arc(0, 0, r(20), 0, 7); g.fill();
  return c.toDataURL('image/png');
}
export function createShell({ desktop, kind, doc, store, site, onSummon, say, run, now = Date.now }) {
  let chord = '', tray = false; const ok = async (p) => { try { return (await desktop.permissions.state(p)) === 'granted'; } catch (e) { return false; } }, quiet = (p) => Promise.resolve(p).catch(() => null);
  const look = (float) => (float ? { frame: false, alwaysOnTop: true, backgroundColor: '#000000', width: 430, height: 660, minWidth: 340, minHeight: 420 } : { backgroundColor: '#000000', width: 1280, height: 820, minWidth: 380, minHeight: 560 });
  /** the same options on every load, or the window rebuilds for ever: three rebuilds within a minute = leave it as it is */
  async function dress() {
    const float = !!store.get('float') && await ok('overlay'), W = (store.get('win') || []).filter((t) => now() - t < 60000); if (W.length >= 3) return false;
    const r = await quiet(desktop.window.setOptions(look(float))); if (r && r.reloading) { store.set('win', [...W, now()]); return true; }
    if (doc.documentElement) { doc.documentElement.dataset.app = kind; doc.documentElement.dataset.float = float ? '1' : '0'; handle(float); }
    if (float) { await quiet(desktop.window.place({ anchor: 'top_right', margin: 18 })); await quiet(desktop.window.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true })); } return false;
  }
  /** without a frame he still needs something to hold the window by, and a way back */
  function handle(on) {
    const was = doc.getElementById && doc.getElementById('jhold'); if (!on) { if (was) was.remove(); return; } if (was || !doc.body || !doc.body.append) return;
    const b = doc.createElement('div'), x = doc.createElement('button'), g = doc.createElement('i'); b.id = 'jhold'; x.type = 'button'; x.textContent = '\u00D7'; x.setAttribute('aria-label', 'Back to a normal window'); x.addEventListener('click', () => float(false)); b.append(g, x);
    /* between the page's own round buttons (left 8 to 56, right 326 to 422 of a 430 px window), so none of them is covered */
    b.style.cssText = 'position:fixed;top:0;left:60px;right:110px;height:34px;z-index:2147483000;display:flex;align-items:flex-start;justify-content:center;padding-top:5px;box-sizing:border-box;app-region:drag;-webkit-app-region:drag'; g.style.cssText = 'width:46px;height:4px;border-radius:2px;background:rgba(196,181,253,.5)';
    x.style.cssText = 'position:absolute;left:0;top:0;width:44px;height:44px;border:0;background:none;color:#ddd6fe;font:400 22px/1 system-ui;cursor:pointer;app-region:no-drag;-webkit-app-region:no-drag'; doc.body.append(b);
  }
  const show = () => quiet(desktop.window.show()), hide = () => quiet(desktop.window.hide());
  /** the keys or the menu: he comes up and listens; once more = he goes away */
  async function summon(text) { if (!text && doc.hasFocus && doc.hasFocus() && doc.visibilityState === 'visible') return hide(); await show(); onSummon({ text: text || '' }); }
  async function keys() { if (chord || !await ok('shortcuts')) return chord; for (const k of CHORDS[kind]) if (await quiet(desktop.globalShortcut.register(k, () => summon()))) { chord = k; break; } return chord; }
  async function bar() {
    if (!await ok('menu-bar')) return false; const ask = (t) => () => summon(t), quietly = (t) => () => quiet(run(t)), S = String(site || '').replace(/\/$/, ''), page = (label, p) => ({ label, href: S + '/renaissance/' + p });
    tray = !!await quiet(desktop.tray.set({ icon: icon(doc, 64, true), toolTip: 'JARVIS' + (chord ? ', ' + keyWords() : ''), menu: [{ label: 'Talk to JARVIS', click: () => summon() }, { label: 'Look at my screen', click: ask('look at my screen') }, { type: 'separator' }, { label: 'Play or pause', click: quietly('computer_music') }, { label: 'Next song', click: quietly('next') }, { type: 'separator' },
      { label: 'Float over my windows', type: 'checkbox', checked: !!store.get('float'), click: () => float(!store.get('float')) }, ...(S ? [{ label: 'Olympus', submenu: [page('Home', 'index.html'), page('Trading', 'trading.html'), page('Planner', 'planner.html')] }] : [])] })); return tray;
  }
  async function float(on) {
    if (on && !await ok('overlay')) { const r = await quiet(desktop.permissions.request(['overlay'])); if (!r || r.overlay !== 'granted') return { ok: false, text: 'You have not let me float yet.' }; }
    store.set('float', !!on); store.set('win', []); setTimeout(() => dress().then(() => bar()), 900); return { text: on ? 'Floating. Say "stop floating" to put me back.' : 'Back to a normal window.' };
  }
  async function notice(body) { if (await ok('notifications')) { await quiet(desktop.notification.show({ body: String(body).slice(0, 300) })); if (doc.visibilityState === 'visible') say(body); } else { await show(); say(body); } }
  function keyWords() { return chord.split('+').map((k) => WORDS[kind][k] || k).join(' + '); }
  return {
    async start() { const u = icon(doc, 256); if (u) quiet(desktop.app.dock.setIcon(u)); if (await dress()) return; await keys(); await bar(); },
    after: async () => { await keys(); await bar(); }, show, hide, summon, float, notice, get keys() { return chord ? keyWords() : ''; }, get tray() { return tray; },
  };
}
