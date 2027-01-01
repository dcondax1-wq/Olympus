// The looks of the 60-second website, in the order a sentence is matched: the narrow trades first, "shop" last.
import { A } from './looks-a.js?v=1';
import { B } from './looks-b.js?v=2';
import { C } from './looks-c.js?v=1';
import { D } from './looks-d.js?v=1';
const ORDER = ['detailer', 'groomer', 'barber', 'florist', 'dentist', 'hvac', 'electrician', 'plumber', 'roofer', 'cleaner', 'landscaper', 'mechanic', 'painter', 'photographer', 'lawyer', 'gym', 'bakery', 'cafe', 'salon', 'restaurant', 'contractor', 'shop'];
const all = [...A, ...B, ...C, ...D];
export const LOOKS = ORDER.map((id) => all.find((l) => l.id === id));
