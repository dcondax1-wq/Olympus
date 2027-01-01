// THE NATIONAL DEBT, to the penny (2027-01-01). Leaves the phone: nothing.
// Terms https://fiscaldata.treasury.gov/api-documentation/#license-and-authorization : "offered free, without restriction", no account or key, no stated limit; source U.S. Treasury, Fiscal Data.
import { MON, money, ear } from './kit.js';
const U = 'https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/debt_to_penny?fields=record_date,tot_pub_debt_out_amt&sort=-record_date&page%5Bsize%5D=262';
const RX = /^(?:(?:what is|how much is|how big is|how high is|how large is|tell me) )?(?:the )?(?:current |total )?(?:(?:us|u s|american|americas|united states) )?(?:(?:national|federal|government) debt|debt of the (?:us|united states|us government))(?: (?:of|in) (?:the )?(?:us|united states|america))?(?: (?:right now|now|today|at the moment|currently|this year))?$|^how much (?:debt (?:does (?:the )?(?:us|united states|america|us government|government) have|is (?:the )?(?:us|united states|america|us government) in)|(?:money )?does (?:the )?(?:us|united states|america|us government) owe)(?: (?:right now|now|today))?$/;
export function createDebt({ net }) {
  async function run() {
    const d = await net.json(U), R = ((d && d.data) || []).filter((r) => +r.tot_pub_debt_out_amt > 1e12); if (!R.length) return null; const a = R[0], [y, m, day] = a.record_date.split('-').map(Number), v = +a.tot_pub_debt_out_amt, back = `${y - 1}-${a.record_date.slice(5)}`, o = R.find((r) => r.record_date <= back), on = `${MON[m - 1]} ${day}, ${y}`, up = o ? v - +o.tot_pub_debt_out_amt : 0;
    const t = `The United States owed about ${money(v)} on ${on}${o ? `, ${money(Math.abs(up))} ${up >= 0 ? 'more' : 'less'} than a year before` : ''}.`; return { text: t, say: ear(t), from: `U.S. Treasury, ${on}`, links: [{ href: 'https://fiscaldata.treasury.gov/datasets/debt-to-the-penny/debt-to-the-penny', label: 'Debt to the Penny' }] };
  }
  return { match: (q) => (RX.test(q) ? { id: 'debt', subject: 'the national debt', run } : null) };
}
