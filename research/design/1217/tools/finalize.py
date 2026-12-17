"""Make every preview self-contained before a commit (run from anywhere; idempotent):
- the 4 emblem layers become base64 data URIs (no ../../../ paths left), so a page works wherever it is copied;
- d1-d4 get the ?font= switch (try any direction in another font: ?font=inter|jakarta|manrope|source|plex|figtree|dmsans|public|system);
- prints anything that still points outside the folder."""
import base64, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT.parent.parent.parent / 'tools/web_public/renaissance/assets'
URI = {k: 'data:image/webp;base64,' + base64.b64encode((ASSETS / f'emblem-{k}.webp').read_bytes()).decode() for k in ('base', 'core', 'r0', 'r1')}
PAT = re.compile(r"(?:\.\./)+tools/web_public/renaissance/assets/emblem-(base|core|r0|r1)\.webp(?:\?v=\w+)?")

FONT_JS = """<script id="oly-font">(function(){var m={inter:['Inter','Inter:opsz,wght@14..32,400..700'],jakarta:['Plus Jakarta Sans','Plus+Jakarta+Sans:wght@400;500;600;700'],manrope:['Manrope','Manrope:wght@400;500;600;700;800'],source:['Source Sans 3','Source+Sans+3:wght@400;500;600;700'],plex:['IBM Plex Sans','IBM+Plex+Sans:wght@400;500;600;700'],figtree:['Figtree','Figtree:wght@400;500;600;700'],dmsans:['DM Sans','DM+Sans:opsz,wght@9..40,400..700'],public:['Public Sans','Public+Sans:wght@400;500;600;700'],system:['system',null]};var f=(new URLSearchParams(location.search).get('font')||'').toLowerCase(),e=m[f];if(!e)return;if(e[1]){var l=document.createElement('link');l.rel='stylesheet';l.href='https://fonts.googleapis.com/css2?family='+e[1]+'&display=swap';document.head.appendChild(l);}var fam=e[1]?'"'+e[0]+'",system-ui,sans-serif':'-apple-system,"SF Pro Text",system-ui,sans-serif';var s=document.createElement('style');s.textContent=':root{--font:'+fam+'}body,button,input,select,textarea,.device,.device *:not(svg):not(use){font-family:'+fam+'!important}';document.head.appendChild(s);})();</script>"""

TITLES = {'d1': 'Board preview', 'd2': 'Glance preview', 'd3': 'Sections preview', 'd4': 'Desk preview', 'd5': 'Deck preview',
          'fonts': 'Font comparison', 'dataroom': 'Data room preview', 'index': 'Olympus app directions'}
def process(f, verbose=True):
    s = f.read_text(encoding='utf-8')
    n0 = len(s)
    s, k = PAT.subn(lambda m: URI[m.group(1)], s)
    if f.stem in TITLES:
        s = re.sub(r'<title>[^<]*</title>', '<title>' + TITLES[f.stem] + '</title>', s, count=1)
    if re.match(r'd\d\.html$', f.name) and 'id="oly-font"' not in s:
        s = s.replace('</body>', FONT_JS + '\n</body>', 1)
    f.write_text(s, encoding='utf-8')
    left = sorted(set(re.findall(r'(?:src|href)="((?!data:|https?:|#|mailto:)[^"]+)"', s)))
    outside = [x for x in left if x.startswith('../') or x.startswith('/')]
    if verbose:
        print(f'{f.name}: {n0} -> {len(s)} bytes, emblem refs inlined {k}' + (f', OUTSIDE REFS: {outside}' if outside else ''))
    return outside


if __name__ == '__main__':
    ONLY = set(sys.argv[1:])
    for f in sorted(ROOT.glob('*.html')):
        if ONLY and f.stem not in ONLY:
            continue
        process(f)
