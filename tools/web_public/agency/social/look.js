/* THE LOOK of each trade (a-social 12-26): four colours, a headline face. The owner can swap any colour for the client's own. */
export const TRADES = ['barber', 'salon', 'restaurant', 'cafe', 'bakery', 'plumber', 'roofer', 'landscaper', 'auto', 'gym', 'dentist', 'medspa', 'groomer', 'law'];
/* bg = the quiet field, ink = type on it, main = the loud field, pop = the object / the second colour, soft = a cool helper */
export const LOOK = {
  barber: { face: 'Anton', up: 1, sets: [['Red and navy', '#F2E9E1', '#13203B', '#D63F2E', '#A9C4E0'], ['Green and cream', '#EFE6DF', '#17342A', '#1F6B4C', '#E9A08C'], ['Black and red', '#F4F1EE', '#141414', '#C92A2A', '#B9BEC4']] },
  salon: { face: 'Bricolage', sets: [['Blush and pine', '#F8E4DD', '#123A38', '#E8604F', '#B9D5CC'], ['Berry', '#F9E9EC', '#3A1024', '#C2325E', '#E7C3CF'], ['Sea glass', '#E7F1EC', '#15332F', '#2E8C7B', '#F2B8A5']] },
  restaurant: { face: 'Bricolage', sets: [['Tomato and basil', '#FBEEE2', '#2A1512', '#CF3A24', '#A9CBAE'], ['Basil', '#F1F3E6', '#16301F', '#2C7A47', '#F0A68F'], ['Night kitchen', '#EFE9E4', '#1B1A1F', '#E04E2C', '#B7BBC6']] },
  cafe: { face: 'Bricolage', sets: [['Terracotta', '#F6EADF', '#2B1A12', '#C4573A', '#A9C2B0'], ['Sage', '#EDF1E9', '#1E2C24', '#4E7F68', '#E9B49F'], ['Blue cup', '#EAF0F4', '#14263A', '#2F6FA3', '#EFC1AC']] },
  bakery: { face: 'Bricolage', sets: [['Raspberry and cream', '#FFF2E8', '#43201A', '#C02A55', '#F3BFC9'], ['Mint box', '#E6F4EE', '#173A33', '#2A8F78', '#F6B9B0'], ['Cornflower', '#EDF1FB', '#1B2550', '#3D5FC4', '#F5C1C5']] },
  plumber: { face: 'Archivo', sets: [['Blue and signal', '#E1F0FA', '#07233F', '#0F64B0', '#FF8A66'], ['Signal red', '#EEF2F5', '#14222E', '#E0452B', '#9CC7E6'], ['Teal', '#E1F2F1', '#0B2E33', '#0C7A80', '#FF9C7C']] },
  roofer: { face: 'Anton', up: 1, sets: [['Brick and sky', '#DCEAF4', '#1C2A36', '#B9432C', '#9FC3DC'], ['Slate', '#ECEFF1', '#1B242C', '#3F5F78', '#F0967A'], ['Cedar green', '#EBEFE6', '#1B2B20', '#3C6B47', '#E89F80']] },
  landscaper: { face: 'Archivo', sets: [['Fresh cut', '#E4F3DE', '#103323', '#3E9A48', '#A5D8F0'], ['Deep garden', '#EEF1E4', '#17301F', '#256B45', '#F3A98C'], ['Terracotta pots', '#F7ECE2', '#2C231C', '#BE5B38', '#A8C79A']] },
  auto: { face: 'Anton', up: 1, sets: [['Red and graphite', '#E9ECEF', '#17191D', '#DE2F2A', '#8FA1B3'], ['Garage blue', '#E6ECF2', '#0F1C2B', '#1F62B5', '#FF8C6B'], ['Green flag', '#EAEFEB', '#14201A', '#1F8A54', '#B7C4C0']] },
  gym: { face: 'Anton', up: 1, sets: [['Volt', '#F1F3EE', '#101113', '#A8E02A', '#7D868F'], ['Red line', '#F2F1F0', '#121214', '#E8382F', '#8D949C'], ['Electric blue', '#EEF2F6', '#0D1220', '#2C7BFF', '#9AA8BC']] },
  dentist: { face: 'Manrope', sets: [['Aqua and coral', '#E1F5F3', '#0B2B3A', '#0E8791', '#FF9682'], ['Sky', '#E6F1FB', '#10284A', '#2C74D0', '#FFB2A3'], ['Fresh mint', '#E6F6EC', '#103328', '#25966A', '#A9DCF0']] },
  medspa: { face: 'Manrope', sets: [['Clay and moss', '#F7EDE7', '#23423A', '#C67A68', '#C6D6CC'], ['Quiet blue', '#ECF1F4', '#1D3242', '#5A8AA6', '#EFCFC4'], ['Eucalyptus', '#EDF3EE', '#1C3630', '#4F8A78', '#EFC9BB']] },
  groomer: { face: 'Bricolage', sets: [['Sky and tomato', '#DDF0FB', '#12324A', '#E5533D', '#8FD0EE'], ['Mint tub', '#E0F4EE', '#12352F', '#1F9A85', '#FFB09C'], ['Bubblegum', '#FCE8EE', '#3B1530', '#D9447A', '#A5DCEB']] },
  law: { face: 'Manrope', sets: [['Ink and oxblood', '#EFF0EE', '#13233A', '#8A2432', '#A7BACB'], ['Navy', '#EDF1F5', '#0F1E33', '#24508A', '#D9A79A'], ['Forest', '#EDF0EC', '#14281F', '#2B5E47', '#B9C7C9']] },
};
export const FACE = { Anton: ['Anton', 400, .98, 0], Bricolage: ['Bricolage', 700, .98, -.025], Archivo: ['Archivo Black', 400, 1, -.03], Manrope: ['Manrope', 800, 1.02, -.04] };
const F = [['Anton', 'anton', 400], ['Bricolage', 'bricolage', 700], ['Archivo Black', 'archivo-black', 400], ['Manrope', 'manrope-500', 500], ['Manrope', 'manrope-700', 700], ['Manrope', 'manrope-800', 800]];
let loading = {};
/* only the faces a page needs: the trade's headline face + Manrope */
export function loadFonts(face) {
  const need = F.filter(f => f[0] === 'Manrope' || f[0] === FACE[face][0]);
  return Promise.all(need.map(([n, file, w]) => loading[file] || (loading[file] = (async () => { try { const f = new FontFace(n, `url(${new URL('fonts/' + file + '.woff2', import.meta.url)})`, { weight: String(w) }); await f.load(); document.fonts.add(f); } catch (e) { delete loading[file]; } })())));
}
