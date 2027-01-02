"""Lab only: every word about the icon style in the system's own files (fast: memory map, no patterns)."""
import glob, mmap, re, sys, collections
n = collections.Counter(); ok = re.compile(rb'[\x21-\x7e]+')
for f in sorted(glob.glob('/System/Volumes/Preboot/Cryptexes/OS/System/Library/dyld/dyld_shared_cache_*')) + glob.glob('/System/Library/ExtensionKit/Extensions/Appearance*.appex/Contents/MacOS/*') + ['/System/Library/CoreServices/Dock.app/Contents/MacOS/Dock', '/System/Library/CoreServices/Finder.app/Contents/MacOS/Finder']:
    if f.endswith(('.map', '.symbols', '.atlas', '.dylddata', '.dyldlinkedit')): continue
    try: h = open(f, 'rb'); m = mmap.mmap(h.fileno(), 0, access=mmap.ACCESS_READ)
    except Exception as e: print('#', f, e); continue
    for w in (b'IconAppearance', b'IconTint', b'AppleIcon', b'TintedDark', b'dock.prefchanged'):
        i = m.find(w)
        while i >= 0:
            a = m.rfind(b'\0', max(0, i - 160), i); b = m.find(b'\0', i, i + 160); s = m[(a + 1) if a >= 0 else max(0, i - 60):b if b >= 0 else i + 60]
            k = ok.findall(s); n[(f.rsplit('/', 1)[1][:28], b' '.join(k)[:170].decode())] += 1; i = m.find(w, i + len(w))
for (f, s), c in sorted(n.items(), key=lambda x: (x[0][1], x[0][0])): print(c, f, s, sep='\t')
