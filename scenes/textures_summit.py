"""Textures du héros en mouvement (hors Blender) : clavier de l'ordinateur.

python3 textures_summit.py <dossier tex>
"""
import sys
from pathlib import Path

BASE_W, BASE_D = 0.3125, 0.2212


def keyboard_texture(path):
    """Clavier noir et pavé tactile, vus de dessus : un PNG 2048 × 1450 (format du socle)."""
    from PIL import Image, ImageDraw

    W, H = 2048, round(2048 * BASE_D / BASE_W)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = W / BASE_W  # px par mètre
    kw, gap = 0.0168 * s, 0.0021 * s
    x0, y0 = 0.0175 * s, 0.012 * s
    rows = [14, 14, 14, 13, 12, 11]
    for r, count in enumerate(rows):
        y = y0 + r * (kw * (0.62 if r == 0 else 1) + gap) - (kw * 0.38 if r > 0 else 0)
        hgt = kw * (0.62 if r == 0 else 1)
        if r > 0:
            y = y0 + kw * 0.62 + gap + (r - 1) * (kw + gap)
        width_total = W - 2 * x0
        unit = (width_total - (count - 1) * gap) / count
        for k in range(count):
            w = unit
            x = x0 + k * (unit + gap)
            d.rounded_rectangle([x, y, x + w, y + hgt], radius=0.0016 * s, fill=(14, 14, 16, 255))
    # Pavé tactile.
    tw, th = 0.135 * s, 0.083 * s
    ty = H - 0.008 * s - th
    d.rounded_rectangle([(W - tw) / 2, ty, (W + tw) / 2, ty + th], radius=0.007 * s, outline=(120, 122, 126, 160), width=3)
    img.save(path)
    return path



if __name__ == '__main__':
    out = Path(sys.argv[1])
    print(keyboard_texture(out / 'clavier.png'))
