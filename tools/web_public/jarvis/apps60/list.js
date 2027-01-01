// EVERY APP HE CAN SAY (team PHONE, 2027-01-01): three files of data, one list. What each link may do and where it is proven: apps60/PHONE.md.
import { APPS as media } from './apps-media.js';
import { APPS as go } from './apps-go.js';
import { APPS as work } from './apps-work.js';
const seen = new Set(), ID = { disneyplus: 'disney', hbomax: 'max', googledrive: 'drive', googledocs: 'docs', googlesheets: 'sheets', googlemeet: 'meet' }, EAR = { max: ['max'], camera: ['the camera'], waze: ['ways'], primevideo: ['prime'] };
export const APPS = [...media, ...go, ...work].map((a) => { const id = ID[a.id] || a.id; return { ...a, id, say: [...(a.say || []), ...(EAR[id] || [])], own: /^(?:clock|camera|calculator|tradingview)$/.test(id) ? false : !!a.own }; }).filter((a) => a.id && !seen.has(a.id) && seen.add(a.id));
