"""JARVIS's call list: the 120 best businesses to call, ranked with plain reasons, from the published town files.

    python -X utf8 tools/bizpack_list.py            writes tools/web_public/jarvis/bizpack/calllist.json (about 40 KB; the towns are 4 MB)

Why a small file: his phone never loads 4 MB to answer "who do I call". Only facts of the town files (agency/leads/towns/*.json,
OpenStreetMap + Overture); no email, no note, nothing he typed. The points are RULES (POINTS below), an order to call in, never odds of a sale.
Do not call: only businesses still on the caller list (agency/portal/calllist.json, after agency/dnc_scrub.py) are kept. A phone number is written
only when that list says "scrubbed"; dnc_scrub rebuilds this file each time, so a number that left the list cannot come back through JARVIS.
Left out: a working site (also one a later check found: agency/leads/checked.json), no phone, a chain (the same name in 3 or more towns, or a known brand), do-not-contact (agency/suppress.txt),
trades a small website does not fit. Hours, his marks and "do not call" are checked again on the phone at the moment he asks (leads.js).
"""
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'tools', 'web_public', 'agency', 'leads', 'towns')
CHECKED = os.path.join(ROOT, 'tools', 'web_public', 'agency', 'leads', 'checked.json')
OUT = os.path.join(ROOT, 'tools', 'web_public', 'jarvis', 'bizpack', 'calllist.json')
MON = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
PORTAL = os.path.join(ROOT, 'tools', 'web_public', 'agency', 'portal', 'calllist.json')
KEEP, PER_TRADE, PER_TOWN = 120, 14, 30

# (trade id, plain name, points for the size of one job, the words that find it in the category or the name)
TRADES = [
    ('roofer', 'Roofer', 25, r'roof|gutter|exteriors'),
    ('hvac', 'Heating and cooling', 25, r'hvac|heating|cooling|air condition'),
    ('plumber', 'Plumber', 24, r'plumb|septic|well drilling'),
    ('electrician', 'Electrician', 22, r'electrician|\belectric(al)?\b(?!.*supply)'),
    ('remodeler', 'Remodeler or builder', 22, r'remodel|contractor|construction|carpenter|masonry|concrete|paving|countertop|drywall|flooring|foundation|waterproof|painting|painter|windows? install'),
    ('landscaper', 'Landscaper', 20, r'landscap|lawn|tree service|excavat|pool (cleaning|and hot)|swimming pool'),
    ('dentist', 'Dentist', 18, r'dent(al|ist)|orthodont|periodont|endodont'),
    ('auto', 'Auto shop', 16, r'auto(motive)? (repair|body|service|detail|glass|custom|restor)|car repair|tire|transmission|truck repair|windshield|car wash|window tint|oil change|towing'),
    ('cleaner', 'Cleaning company', 14, r'clean|janitor'),
    ('mover', 'Mover or hauler', 14, r'\bmover|junk'),
    ('medspa', 'Med spa or day spa', 14, r'medical spa|day spa|\bspa\b|skin care|laser hair|massage'),
    ('gym', 'Gym or studio', 12, r'\bgym\b|fitness|dance studio|dojo|yoga|pilates'),
    ('salon', 'Salon or barber', 10, r'salon|barber|hair|nail|eyelash|waxing|beauty'),
    ('groomer', 'Pet groomer or vet', 10, r'groom|veterinar|pet boarding|dog walker'),
    ('restaurant', 'Restaurant or cafe', 8, r'restaurant|cafe|bakery|coffee|caterer|deli|diner|pizza|ice cream|bagel'),
]
NOT = re.compile(r'store|supply|weight loss|health care|clinic|counsel|insurance|carwash equipment|dry clean', re.I)
CHAINS = re.compile(r'\b(jiffy lube|midas|meineke|great clips|supercuts|sport clips|hair cuttery|massage envy|planet fitness|anytime fitness|aamco|firestone|goodyear|pep boys|'
                    r'mister sparky|roto-?rooter|servpro|molly maid|merry maids|two men and a truck|u-?haul|safelite|maaco|valvoline|mr\.? tire|ntb|jerry\'?s subs|subway|dunkin|starbucks|'
                    r'mcdonald|petsmart|petco|orangetheory|f45|crunch|gold\'?s gym|european wax|ratner|walmart|costco|home depot|lowe\'?s|sears|comfort dental|aspen dental|1-?800|'
                    r'stanley steemer|chem-?dry|monro|just tires|caliber|gerber|costco|onelife|la fitness|ymca|county|city of|school|university|church|hospital)\b', re.I)


def trade_of(x):
    cat, name = str(x.get('category') or ''), str(x.get('name') or '')
    if NOT.search(cat) and not re.search(r'beauty salon', cat, re.I):
        return None
    for text in (name, cat):       # "BPM Heating" filed under "contractor" is a heating company
        for t in TRADES:
            if re.search(t[3], text, re.I):
                return t if text is cat or re.search(r'contract|service|repair|clean|professional|home|construct|' + t[3], cat, re.I) else None
    return None


def points(x, t):
    """-> (points, [plain reasons]) the same rules for everyone"""
    web, p, why = x.get('web') or {}, 0, []
    if web.get('verdict') == 'site_down':
        p += 40
        day = re.search(r'(\d{4}-\d\d-\d\d)', str(web.get('checked3') or web.get('checked') or ''))
        when = f"{MON[int(day[1][5:7]) - 1]} {int(day[1][8:])}" if day else ''
        why.append('Their website did not open' + (f' when checked {when}' if when else ''))
    else:
        p += 28
        why.append('No website found on two maps')
    p += t[2]
    if t[2] >= 20:
        why.append('One job there can be worth more than the whole site')
    if str(x.get('hours') or '').strip():
        p += 6
        why.append('Opening hours are listed, so it is active')
    if x.get('mailable'):
        p += 5
        why.append('A real street address')
    if x.get('facebook'):
        p += 4
        why.append('Already on Facebook, so they care about being found')
    if x.get('town') == 'Frederick':
        p += 6
        why.append('In Frederick: you can offer to stop by')
    elif x.get('town') in ('Walkersville', 'Middletown', 'Urbana', 'Brunswick', 'Thurmont', 'Mount Airy'):
        p += 4
        why.append('Close to Frederick')
    return p, why


def suppressed():
    f = os.path.join(ROOT, 'agency', 'suppress.txt')
    if not os.path.exists(f):
        return set()
    rows = [r.split('#')[0].strip() for r in open(f, encoding='utf-8')]
    return {re.sub(r'\D', '', r)[-10:] or r.lower() for r in rows if r}


def has_site():
    """listings a later look found a working site for (python -m agency.leads_top)"""
    try:
        return set(json.load(open(CHECKED, encoding='utf-8')).get('sites') or {})
    except (OSError, ValueError, AttributeError):
        return set()


def portal():
    """-> ({phones still on the caller list}, checked against the registry?, date). No list = nobody."""
    try:
        d = json.load(open(PORTAL, encoding='utf-8'))
    except (OSError, ValueError):
        d = {}
    on = set()
    for r in d.get('leads') or []:
        on.add(re.sub(r'\D', '', str(r.get('phone') or ''))[-10:])
    on.discard('')
    return on, d.get('dnc') == 'scrubbed' and bool(d.get('dnc_date')), str(d.get('dnc_date') or '')


def build():
    rows, towns = [], {}
    on, checked, dnc_date = portal()
    for f in sorted(glob.glob(os.path.join(SRC, '*.json'))):
        for x in json.load(open(f, encoding='utf-8')).get('leads', []):
            rows.append(x)
            towns.setdefault(re.sub(r'\W+', ' ', x['name'].lower()).strip(), set()).add(x.get('town'))
    no, seen, out, online = suppressed(), set(), [], has_site()
    for x in rows:
        phone, web = re.sub(r'\D', '', x.get('phone') or '')[-10:], x.get('web') or {}
        key = re.sub(r'\W+', ' ', x['name'].lower()).strip()
        if x['id'] in online or len(phone) != 10 or web.get('verdict') not in ('none', 'site_down') or phone not in on or phone in no or key in no or phone in seen:
            continue
        if CHAINS.search(x['name']) or re.search(r'suppl(y|ies)|distribut|nutrition', x['name'], re.I) or len(towns[key]) > 2:
            continue
        t = trade_of(x)
        if not t:
            continue
        seen.add(phone)
        p, why = points(x, t)
        r = {'id': x['id'], 'name': x['name'][:60], 'town': x.get('town', ''), 'state': x.get('state') or 'MD', 'trade': t[0], 'kind': t[1], 'phone': x['phone'], 'pts': p, 'why': why,
             'site': 'down' if web.get('verdict') == 'site_down' else 'none', 'checked': web.get('checked', '')}
        if web.get('proof'):
            r['proof'] = str(web['proof'])[:200]
        if x.get('hours'):
            r['hours'] = str(x['hours'])[:70]
        out.append(r)
    pool = len(out)
    out.sort(key=lambda r: (-r['pts'], r['name']))
    kept, nt, nw = [], {}, {}
    for r in out:                   # a list he can really work: not all one trade, not all one town
        if nt.get(r['trade'], 0) >= PER_TRADE or nw.get(r['town'], 0) >= PER_TOWN:
            continue
        nt[r['trade']] = nt.get(r['trade'], 0) + 1
        nw[r['town']] = nw.get(r['town'], 0) + 1
        kept.append(r)
        if len(kept) >= KEEP:
            break
    if not checked:
        for r in kept:
            r.pop('phone', None)
    dates = sorted({r['checked'] for r in kept if r['checked']})
    return {'v': 1, 'kind': 'jarvis-call-list', 'as_of': dates[-1] if dates else '', 'read': len(rows), 'fit': pool, 'n': len(kept), 'dnc': 'scrubbed' if checked else 'unchecked', 'dnc_date': dnc_date,
            'rule': 'Points order the calls: site down 40 or no site 28, size of one job 8 to 25, hours 6, address 5, Facebook 4, near Frederick 4 to 6. They are not odds of a sale.',
            'credit': 'Data (c) OpenStreetMap contributors (ODbL) and Overture Maps Foundation (CDLA-Permissive-2.0 / ODbL)', 'leads': kept}


if __name__ == '__main__':
    j = build()
    if not j['n']:                  # no town files or no caller list on this machine: keep what is there, never an empty list
        raise SystemExit('[FIX] nothing to write: the town files or agency/portal/calllist.json are missing')
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        head = {k: v for k, v in j.items() if k != 'leads'}
        f.write(json.dumps(head, ensure_ascii=False)[:-1] + ', "leads": [\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in j['leads']) + '\n]}\n')
    print(f"{j['n']} to call, from {j['fit']} that fit, {j['read']} read; {os.path.getsize(OUT) // 1024} KB")
