"""Stage the previews for ONE Artifact publish: copies the folder to the scratchpad publish dir, turns index.html into the
page body (the Artifact host wraps the page in its own document skeleton), and prints the files list (JSON) for `files`."""
import json, pathlib, re, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import finalize
SRC = pathlib.Path(__file__).resolve().parent.parent
DST = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-0/s/180856994997/scratchpad/publish')
if DST.exists():
    shutil.rmtree(DST)
(DST / 'shots').mkdir(parents=True)
(DST / 'kit').mkdir()
files = []
for name in ['d1.html', 'd2.html', 'd3.html', 'd4.html', 'd5.html', 'fonts.html', 'dataroom.html']:
    if (SRC / name).exists():
        shutil.copy2(SRC / name, DST / name); files.append(name)
for name in ['kit.css', 'kit.js', 'dataroom-thumb.svg']:
    shutil.copy2(SRC / '_kit' / name, DST / 'kit' / name); files.append('kit/' + name)
for p in sorted((SRC / 'shots').iterdir()):
    if p.is_file() and not p.name.startswith('.') and p.suffix in ('.png', '.mp4'):
        shutil.copy2(p, DST / 'shots' / p.name); files.append('shots/' + p.name)
for name in [x for x in files if x.endswith('.html')]:
    finalize.process(DST / name, verbose=False)
page = (SRC / 'index.html').read_text(encoding='utf-8')
page = re.sub(r'(?is)<!doctype html>\s*', '', page)
page = re.sub(r'(?is)</?html[^>]*>\s*', '', page)
page = re.sub(r'(?is)</?head>\s*', '', page)
page = re.sub(r'(?is)</?body[^>]*>\s*', '', page)
page = re.sub(r'(?i)<meta charset="utf-8">\s*', '', page)
page = re.sub(r'(?i)<meta name="viewport"[^>]*>\s*', '', page)
(DST / 'index.html').write_text(page, encoding='utf-8')
# every referenced local file must be staged
missing = set()
for f in ['index.html'] + [x for x in files if x.endswith('.html')]:
    t = (DST / f).read_text(encoding='utf-8')
    for ref in re.findall(r'(?:src|href|poster)="((?!data:|https?:|#|javascript:|mailto:)[^"?#]+)', t):
        if not (DST / ref).exists() and ref not in ('index.html',):
            missing.add(f + ' -> ' + ref)
size = sum((DST / f).stat().st_size for f in files) + (DST / 'index.html').stat().st_size
print(json.dumps([{'path': f} for f in files]))
print('files', len(files), 'total MB', round(size / 1e6, 2), 'largest', max(((DST / f).stat().st_size, f) for f in files), file=sys.stderr)
if missing:
    print('MISSING:', sorted(missing), file=sys.stderr)
