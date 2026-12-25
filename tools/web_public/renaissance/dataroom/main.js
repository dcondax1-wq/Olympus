/* Data room entry: the scene order (the reference edit's order), then start. A scene file that fails to load is skipped. */
import { register, start, H, D } from './core.js?v=10';

const ORDER = ['s_pulse', 's_signals', 's_vortex', 's_ring', 's_field', 's_brain', 's_feed', 's_tree', 's_city', 's_tunnel', 's_globe'];
D.H = H;
const mods = await Promise.all(ORDER.map((f) => import(`./${f}.js?v=4`).catch((e) => { console.warn('dataroom: no ' + f, e && e.message); return null; })));
for (const m of mods) if (m && m.default) register(m.default);
start();
