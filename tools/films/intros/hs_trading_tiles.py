"""Two stills of the Trading film for the home screen's tiles: riding along the lit path. python3 hs_trading_tiles.py OUT"""
import sys
from trading import render
from PIL import Image
import numpy as np
for n, t in (('room', 1.05), ('trainer', 2.05)):
    a = (render(t, 1072, 1200, 40, 1e-4) >> 8).astype(np.uint8); Image.fromarray(a).resize((536, 600), Image.LANCZOS).save(f'{sys.argv[1]}/hs-trading-{n}.webp', quality=84)
