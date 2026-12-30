// The colour themes of the recording: seven areas (front, cerebellum, back, temple, crown, stem, top), the spine and body, the dark behind, the light of the page itself.
const c = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
// ink: how black the glass is (0 = lit through, 1 = black, only its edges and folds carry light). air: the glow in the dark behind. shell: a glass colour of its own, so only the notes wear the area colours.
// blood: the vessels. calm: his trading notes that are not trades step back to the body's colour, because the theme's own trading colour looks like a win or a loss.
export const LOOKS = {
  obsidian: { name: 'Obsidian', areas: ['#8a56ff', '#5470ff', '#b04dff', '#ecc9ff', '#f05cff', '#7fa0ff', '#cbb9ff'], body: '#a79fd0', bg: '#000000', mid: '#06030d', accent: '#a884ff', blood: '#e58bff', ink: 1, air: .30 },
  blackout: { name: 'Blackout', areas: ['#22e39b', '#4a86ff', '#9a6cff', '#f0f44a', '#ff4f86', '#ff8a4a', '#ffffff'], shell: '#a9b6c2', body: '#8f9aa3', bg: '#000000', mid: '#040506', accent: '#e4eaee', blood: '#c9d8e2', calm: 1, ink: 1, air: .22 },
  deep: { name: 'Deep', areas: ['#2f86ff', '#25c8ff', '#5f6dff', '#b4ecff', '#7fb0ff', '#2fe0e0', '#e6f3ff'], body: '#86a6cc', bg: '#000000', mid: '#01060f', accent: '#5aa8ff', blood: '#8fe4ff', ink: 1, air: .28 },
  aurora: { name: 'Aurora', areas: ['#22e39b', '#4a78ff', '#7d5cff', '#f0f44a', '#ff4f86', '#ff8a4a', '#f2f6f6'], body: '#d9e8e6', bg: '#040809', mid: '#0a1f1d', accent: '#2ee6a4', calm: 1 },
  ember: { name: 'Ember', areas: ['#ff6a2b', '#ff9a52', '#ff4a5e', '#ffb08a', '#ff7a6a', '#ff3f3f', '#fff1ea'], body: '#ecd9d0', bg: '#0b0504', mid: '#2c100a', accent: '#ff7a3c', calm: 1 },
  ice: { name: 'Ice', areas: ['#62d2ff', '#3f83ff', '#9ab4ff', '#dff4ff', '#4fb0ff', '#a9c4ff', '#f4faff'], body: '#cfe0f4', bg: '#030713', mid: '#0a1d42', accent: '#5fb4ff' },
  synthwave: { name: 'Synthwave', areas: ['#ff3fa6', '#2fd6e6', '#a45bff', '#ff86d2', '#6a6bff', '#ff4f7a', '#fff2fb'], body: '#e6d3ee', bg: '#08030d', mid: '#280a36', accent: '#ff4fb4', calm: 1 },
  classic: { name: 'Classic', areas: ['#8b6cff', '#3f7dff', '#c06bff', '#f08ad8', '#ff5f9e', '#5fb8ff', '#f3f0ff'], body: '#dcd8ee', bg: '#050409', mid: '#170f33', accent: '#9a78ff' },
  mono: { name: 'Mono', areas: ['#e8edf0', '#a9b4bb', '#c9d2d8', '#ffffff', '#dfe5e8', '#98a3aa', '#ffffff'], body: '#cfd6da', bg: '#050606', mid: '#15181a', accent: '#e8edf0' },
};
export const WON = '#2fe3a0', LOST = '#ff4d6d';
export const COLOURS = ['#ff3b30', '#ff7a2b', '#f0f44a', '#2fd676', '#20cfe0', '#3f7dff', '#8f5bff', '#ff4fa8', '#ffffff'];
const mix = (a, b, k) => a.map((x, i) => x + (b[i] - x) * k);
/** the theme as numbers; with a colour of his own: every area a shade of it */
export function look(id, own) {
  const L = LOOKS[id] || LOOKS.obsidian, o = { id, ink: L.ink || 0, air: L.air || 1, shell: L.shell && !own ? c(L.shell) : null, areas: L.areas.map(c), body: c(L.body), bg: c(L.bg), mid: c(L.mid), accent: L.accent, areaHex: L.areas.slice(), calm: !!L.calm, up: c(WON), down: c(LOST), blood: mix(c(own || L.blood || L.accent), [1, 1, 1], L.blood && !own ? 0 : .3) };
  if (own) { const b = c(own), w = [1, 1, 1], k = [[0, 1], [.28, 1], [0, .72], [.55, 1], [.15, .85], [0, .6], [.88, 1]]; o.areas = k.map(([l, d]) => mix(b.map((x) => x * d), w, l)); o.mid = b.map((x) => (L.ink ? x * .035 : .012 + x * .13)); o.bg = b.map((x) => (L.ink ? 0 : .008 + x * .022)); o.body = mix(b, w, .82); o.accent = own; o.areaHex = o.areas.map((v) => '#' + v.map((x) => Math.round(Math.min(1, x) * 255).toString(16).padStart(2, '0')).join('')); }
  return o;
}
export const hue = (t) => { const S = [[.28, .42, 1], [.35, .85, .95], [.35, .95, .6], [1, .55, .75], [1, .95, .92]], x = Math.max(0, Math.min(.9999, t)) * (S.length - 1), i = Math.floor(x); return mix(S[i], S[i + 1], x - i); };
