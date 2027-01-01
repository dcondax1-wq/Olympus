import { createEconomy } from './economy.js';
import { createBooks } from './books.js';
import { createSpace } from './space.js';
import { createQuakes } from './quakes.js';
import { createHolidays } from './holidays.js';
import { createHN } from './hn.js';
export function createSources(o) { const A = [createSpace(o), createQuakes(o), createEconomy(o), createHolidays(o), createHN(o), createBooks(o)]; return { match(q) { for (const s of A) { const h = s.match(q); if (h) return h; } return null; }, hosts: [] }; }
