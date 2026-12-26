/* ADS SERVICE · everything a client gets, as files. Same list in the browser (zip) and in node (build.mjs). */
import {clean, slug, month, usd, missing, listed} from './adscore.js?v=1';
import {trade, SOURCES} from './trades.js?v=1';
import {searchAds, socialAds, editorCsv, planText, negatives} from './copy.js?v=1';
import {landing, landingName} from './landing.js?v=1';

import {proposal} from './proposal.js?v=1';

export function files(raw) {
  const i = clean(raw), t = trade(i.trade), out = [];
  out.push({name: 'START-HERE.txt', data: startHere(i)});
  out.push({name: 'proposal.html', data: proposal(raw)});
  out.push({name: 'plan.txt', data: planText(i)});
  out.push({name: 'google-ads-editor.csv', data: editorCsv(i)});
  out.push({name: 'words-to-leave-out.txt', data: negatives(i).join('\n') + '\n'});
  out.push({name: 'social/captions.txt', data: socialAds(i).map(a => `${a.id}\n${a.text}\nHeadline: ${a.head}\nButton: ${a.button}\nLink: ${a.url}\n`).join('\n')});
  for (const id of i.services) out.push({name: 'pages/' + landingName(i, id), data: landing(i, id)});
  out.push({name: 'intake.json', data: JSON.stringify(i, null, 1)});
  return out;
}
export const packName = i => slug(clean(i).business || 'client') + '-ads';
function startHere(i) {
  const x = month(i);
  return `${i.business || 'Client'}: ads pack${i.sample ? ' (SAMPLE, not a real business)' : ''}

NOTHING IS LIVE. Every line in the Google file arrives paused, and nobody has been charged.

${missing(i).length ? `NOT READY: the brief still needs ${listed(missing(i))}. Fill it in and make the pack again, or the ads say "your town" and point to example.com.\n\n` : ''}Before anything goes live
1. The client reads every ad and every page, and says each line is true.
2. The client opens the ad account in their own name, with their own card. You are added as a manager.
3. The pages go on the client's own website: ${i.site || 'put their address in the brief first, the file still says example.com'}
4. The call button is pressed on a real phone, and the form is sent once.

Google search
- Google Ads Editor (free, for a computer): Account, Import, From file, google-ads-editor.csv. Read the preview before you accept it.
- Set the place by hand: about ${i.miles} miles around ${i.town || 'the town'}, people IN the area only (not people interested in it).
- Daily budget ${usd(x.sSearch / 30.4, true)}. Google can spend twice that on one day and evens it out over the month.
- Turn on calls as a conversion, or the weekly report has nothing to count.
- Switch the campaign on only when the client says yes in writing.

Facebook and Instagram
- social/ holds the pictures (square, tall, story) and captions.txt the words.
- Pick the square or tall picture for the feed and the story picture for stories.

What the numbers are
Published averages for the trade, not a promise. Sources:
${[...new Set([x.bench.src, 'social', 'budget'])].map(k => '- ' + SOURCES[k].t + ' ' + SOURCES[k].u).join('\n')}
`;
}
