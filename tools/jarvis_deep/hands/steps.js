/* Key presses, as a checked list (APPHANDS). Discord calls are not made here: their fixed script comes from CALLS (jarvis/calls/steps.json). This is for the player's own
 * search box and for putting a text he has read into the window behind JARVIS. Five verbs, few keys; the machine looks who is in front before EVERY key (mac.js, win.js). */
import { Say, one, int, noTyping } from './guard.js';
const CODE = { return: 36, escape: 53, tab: 48, space: 49 }, SEND = { return: '{ENTER}', escape: '{ESC}', tab: '{TAB}', space: ' ' }, MODS = ['command', 'control', 'shift', 'option'];
/** every step again from nothing: an unknown verb, program or key stops the whole list */
export function check(L, kind) {
  if (!Array.isArray(L) || !L.length || L.length > 14) throw new Say('Those steps are not in order.');
  let app = '';
  return L.map((s) => {
    if (s.do === 'wait') return { do: 'wait', ms: int(s.ms, 50, 6000) };
    if (s.do === 'front') { if (s.app !== 'Spotify') throw new Say('I press keys only where you asked me to.'); app = s.app; return { do: 'front', app, ms: int(s.ms || 9000, 500, 20000) }; }
    if (s.do === 'here') { app = one(s.app, 80); if (!app || noTyping(app)) throw new Say(`I do not put text into ${app || 'that window'}.`); return { do: 'here', app }; }
    if (!app) throw new Say('Those steps are not in order.');
    if (s.do === 'type') { const t = one(s.text, 80).replace(/[^\p{L}\p{N} .,'&-]+/gu, ''); if (!t) throw new Say('Which one?'); return { do: 'type', text: t }; }
    if (s.do === 'key') {
      const key = String(s.key), mods = (s.mods || []).map((m) => (m === 'main' ? (kind === 'mac' ? 'command' : 'control') : m));
      if (!/^(?:k|v|return|escape|tab|space)$/.test(key) || mods.some((m) => !MODS.includes(m)) || (kind === 'win' && mods.includes('command')) || (key === 'return' && app !== 'Spotify')) throw new Say('I do not press that key.');
      return { do: 'key', key, mods, ...(CODE[key] != null ? { code: CODE[key] } : {}), send: SEND[key] || key };
    }
    throw new Say('Those steps are not in order.');
  });
}
/** Spotify's own quick search, then play the first hit; jobs.js looks what really plays afterwards */
export const spotifySteps = (q) => [{ do: 'front', app: 'Spotify', ms: 15000 }, { do: 'wait', ms: 600 }, { do: 'key', key: 'k', mods: ['main'] }, { do: 'wait', ms: 500 }, { do: 'type', text: q }, { do: 'wait', ms: 1600 }, { do: 'key', key: 'return', mods: ['shift'] }, { do: 'wait', ms: 1300 }];
/** one paste into the window that is in front now. Never Return: he sends, not I */
export const pasteSteps = (app) => [{ do: 'here', app }, { do: 'wait', ms: 150 }, { do: 'key', key: 'v', mods: ['main'] }];
