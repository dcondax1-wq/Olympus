// The looks of the 60-second website, in the order a sentence is matched: the narrow trades first, "shop" last.
import { A } from './looks-a.js?v=1';
import { B } from './looks-b.js?v=1';
import { C } from './looks-c.js?v=1';
const ORDER = ['detailer', 'groomer', 'barber', 'florist', 'dentist', 'hvac', 'electrician', 'plumber', 'roofer', 'cleaner', 'landscaper', 'mechanic', 'photographer', 'lawyer', 'gym', 'bakery', 'cafe', 'salon', 'restaurant', 'contractor', 'shop'];
const all = [...A, ...B, ...C];
export const LOOKS = ORDER.map((id) => all.find((l) => l.id === id));
