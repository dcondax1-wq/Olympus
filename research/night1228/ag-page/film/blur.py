"""The first blink of the Agency page: four tiny blurred copies of the house, written into agency-one.css between the blur marks. Run it after the stills in roof/ change."""
import base64, io, os, re
from PIL import Image, ImageFilter
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools/web_public/renaissance'); V = {}
for k in ('bare-dark', 'bare-light', 'bare-dark-wide', 'bare-light-wide'):
    im = Image.open(f'{R}/roof/{k}.webp').convert('RGB'); w = 64 if 'wide' in k else 40
    im = im.filter(ImageFilter.GaussianBlur(im.width / w * 1.0)).resize((w, round(im.height * w / im.width)), Image.BOX); b = io.BytesIO(); im.save(b, 'WEBP', quality=50, method=6)
    V[k] = 'url(data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode() + ')'; print(k, im.size, len(b.getvalue()), 'bytes')
css = f"""/* blur: film/blur.py */
.a1-sky {{ --blur: {V['bare-dark']}; }} html[data-scheme="light"] .a1-sky {{ --blur: {V['bare-light']}; }}
@media (min-width: 1000px), (min-width: 700px) and (max-height: 520px) {{ .a1-sky {{ --blur: {V['bare-dark-wide']}; }} html[data-scheme="light"] .a1-sky {{ --blur: {V['bare-light-wide']}; }} }}
/* /blur */"""
p = f'{R}/agency-one.css'; s = open(p, encoding='utf-8').read(); s, n = re.subn(r'/\* blur: film/blur\.py \*/.*?/\* /blur \*/', lambda m: css, s, flags=re.S); assert n == 1; open(p, 'w', encoding='utf-8').write(s)
