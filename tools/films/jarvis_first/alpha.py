"""The photo of make.cjs on black -> light with transparency (webp), so it can stand on any ground."""
import os, tempfile
import numpy as np
from PIL import Image
a = np.asarray(Image.open(os.path.join(tempfile.gettempdir(), "jarvis-still.png")).convert("RGB")).astype(float) / 255
k = a.max(2, keepdims=True); al = np.clip((k - .012) / .988, 0, 1) ** .85; rgb = np.where(al > 0, a / np.maximum(al, 1e-3), 0)
im = Image.fromarray((np.clip(np.concatenate([rgb, al], 2), 0, 1) * 255).astype("uint8"), "RGBA").resize((600, 600), Image.LANCZOS)
out = os.path.join(os.path.dirname(__file__), "..", "..", "web_public", "renaissance", "jarvis-reactor-still.webp"); im.save(out, quality=74, alpha_quality=70, method=6); print(os.path.getsize(out), "bytes")
