/* YOUR OBSIDIAN, in the JARVIS page's Settings (more.html; it stood on the old supercomputer page until 2026-12-30). One row: connected or not, and the one thing to do.
 *   a computer (Chrome, Edge)   he picks the vault folder once; the notes are read from the disk
 *   an iPhone                   he pastes the key of the private copy once; it stays on this phone
 * All the work is jarvis/vault-link.js (the brain's own link, J.vault). Nothing of a note is shown or kept here. */
const $ = (id) => document.getElementById(id), el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const box = $('noteBox'); let vault = null;
const guess = () => { const m = /^([a-z0-9-]+)\.github\.io$/i.exec(location.hostname); return m ? m[1] + '/obsidian-vault' : ''; };
function draw(msg) {
  const s = vault.status(); box.hidden = false; $('noteS').textContent = s.on ? 'Connected' : 'Off'; const b = $('noteB'), f = $('noteF');
  $('noteM').textContent = msg || s.error || (s.on ? `${Number(s.notes || 0).toLocaleString('en-US')} notes. They stay on this device.` : s.needsClick ? 'Your browser asks once more before it opens the folder.' : s.canFolder ? 'Pick your vault folder once. JARVIS then answers from your notes.' : 'Paste the key Obsidian uses on this phone. JARVIS then answers from your notes.');
  b.textContent = s.on ? 'Disconnect' : s.needsClick ? 'Open my notes again' : 'Pick the folder'; b.hidden = !(s.on || s.needsClick || s.canFolder); f.hidden = s.on || s.canFolder;
}
async function boot() {
  const J = window.JARVIS_SMART; if (!J) return; try { await J.ready; } catch (_) { /* its own link then */ }
  vault = J.vault; if (!vault || !vault.status) return; if (vault.onChange) vault.onChange(() => draw()); try { await vault.ready; } catch (_) { /* off */ } draw();
  $('noteB').addEventListener('click', async () => { const s = vault.status(); draw(s.on ? '' : 'Reading your notes…'); try { if (s.on) await vault.disconnect(); else if (s.needsClick) await vault.resume(); else await vault.connectFolder(); draw(); } catch (e) { draw(e && e.name === 'AbortError' ? 'No folder picked.' : 'That folder did not open. Try again.'); } });
  $('noteR').value = guess();
  $('noteF').addEventListener('submit', async (e) => { e.preventDefault(); const k = $('noteK').value.trim(); $('noteK').value = ''; if (!k) { draw('Paste the key first.'); return; } draw('Reading your notes…'); try { await vault.connectGitHub({ repo: $('noteR').value.trim(), token: k }); } catch (_) { /* its status says why */ } draw(); });
}
if (box) { if (window.JARVIS_SMART) boot(); else addEventListener('jarvis:smart', boot, { once: true }); }
