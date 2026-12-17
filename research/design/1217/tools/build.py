"""Inline the kit into a direction source: _src/<name>.src.html -> <name>.html (markers /*@KIT_CSS*/, /*@KIT_JS*/, /*@CW_JS*/)."""
import sys, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
css = (root / '_kit/kit.css').read_text(encoding='utf-8')
js = (root / '_kit/kit.js').read_text(encoding='utf-8')
cw = (root / '_kit/cw.js').read_text(encoding='utf-8')
for name in sys.argv[1:]:
    src = (root / '_src' / f'{name}.src.html').read_text(encoding='utf-8')
    out = src.replace('/*@KIT_CSS*/', css).replace('/*@KIT_JS*/', js).replace('/*@CW_JS*/', cw)
    (root / f'{name}.html').write_text(out, encoding='utf-8')
    print('built', name, len(out))
