/* In the Claude app no page may ask the computer for its numbers, so nobody is asked (on the site: renaissance/reactor-stats.js asks 127.0.0.1).
 * The hands (Mac / PC, installed) or the page itself put numbers in with window.JSTATS({ on, cpu, ram, disk, battery, name }). Same shape as the site's watch(). */
export function watch(tell) {
  let on = true, last = window.JSTATS_LAST || { on: false, asked: true, cpu: null, ram: null, disk: null, battery: null };
  window.JSTATS = (s) => { last = window.JSTATS_LAST = { on: false, asked: true, cpu: null, ram: null, disk: null, battery: null, ...s }; if (on) tell(last); dispatchEvent(new Event('jarvis:stats')); };
  setTimeout(() => on && tell(last), 0);
  return { rest() {}, stop() { on = false; } };
}
export const read = () => null;
export const upFor = (s) => { if (s == null) return ''; const d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60); return d ? `${d}d ${h}h` : h ? `${h}h ${m}m` : `${m}m`; };
