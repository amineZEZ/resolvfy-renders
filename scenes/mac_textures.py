"""Textures du portable (hors Blender, PIL) : légendes du clavier AZERTY et grilles des haut-parleurs.

  python3 mac_textures.py tex   ->  tex/mac_legendes.png, tex/mac_grille.png

Les légendes couvrent exactement la grille du clavier (KB_W × KB_D de mac_layout.py) :
blanc sur fond transparent, posées sur les touches noires par le matériau.
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mac_layout as L  # noqa: E402

PX = 25600  # pixels par mètre (25,6 px/mm)
FONT = '/System/Library/Fonts/SFNS.ttf'
SYMBOLS = '/System/Library/Fonts/Apple Symbols.ttf'  # ⇥ et ↩, absents de SF
INK = (236, 236, 238, 255)


def mm(v):
    return v * PX / 1000.0


def font(size_mm, weight=None):
    f = ImageFont.truetype(FONT, round(mm(size_mm) / 0.72))
    if weight:
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
    return f


def text(d, xy, s, f, anchor):
    if s in ('⇥', '↩'):
        f = ImageFont.truetype(SYMBOLS, round(f.size * 1.25))
    d.text(xy, s, font=f, fill=INK, anchor=anchor)


def icon(d, name, cx, cy, s):
    """Icônes de la rangée de fonctions, tracées au trait (s : taille de référence en px)."""
    w = max(2, round(s * 0.085))
    if name in ('F1', 'F2'):
        r = s * (0.16 if name == 'F1' else 0.2)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=INK, width=w)
        for k in range(8):
            a = k * math.pi / 4
            r0, r1 = r * 1.55, r * (2.05 if name == 'F2' else 1.85)
            d.line([cx + r0 * math.cos(a), cy + r0 * math.sin(a), cx + r1 * math.cos(a), cy + r1 * math.sin(a)], fill=INK, width=w)
    elif name == 'F3':
        bw, bh = s * 0.3, s * 0.22
        for x0, y0, x1, y1 in ((-0.34, -0.24, -0.04, -0.03), (0.04, -0.24, 0.34, -0.03), (-0.34, 0.04, 0.34, 0.25)):
            d.rounded_rectangle([cx + x0 * s, cy + y0 * s, cx + x1 * s, cy + y1 * s], radius=w, outline=INK, width=w)
    elif name == 'F4':
        r = s * 0.2
        d.ellipse([cx - r - s * 0.06, cy - r - s * 0.06, cx + r - s * 0.06, cy + r - s * 0.06], outline=INK, width=w)
        d.line([cx + r * 0.6, cy + r * 0.6, cx + s * 0.3, cy + s * 0.3], fill=INK, width=w + 1)
    elif name == 'F5':
        d.rounded_rectangle([cx - s * 0.09, cy - s * 0.32, cx + s * 0.09, cy + s * 0.06], radius=s * 0.09, outline=INK, width=w)
        d.arc([cx - s * 0.2, cy - s * 0.18, cx + s * 0.2, cy + s * 0.2], 0, 180, fill=INK, width=w)
        d.line([cx, cy + s * 0.2, cx, cy + s * 0.32], fill=INK, width=w)
    elif name == 'F6':
        r = s * 0.26
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=INK)
        d.ellipse([cx - r * 0.35, cy - r * 1.25, cx + r * 1.55, cy + r * 0.55], fill=(0, 0, 0, 0))
    elif name in ('F7', 'F8', 'F9'):
        h = s * 0.17
        if name == 'F8':
            d.polygon([(cx - s * 0.3, cy - h), (cx - s * 0.3, cy + h), (cx - s * 0.06, cy)], fill=INK)
            for x in (cx + s * 0.06, cx + s * 0.18):
                d.rectangle([x, cy - h, x + s * 0.06, cy + h], fill=INK)
        else:
            sgn = -1 if name == 'F7' else 1
            for k in (0, 1):
                x0 = cx + sgn * (s * 0.02 + k * s * 0.22) - sgn * s * 0.2
                d.polygon([(x0, cy - h), (x0, cy + h), (x0 + sgn * s * 0.22, cy)], fill=INK)
    elif name in ('F10', 'F11', 'F12'):
        x0 = cx - s * 0.3
        d.polygon([(x0, cy - s * 0.08), (x0 + s * 0.1, cy - s * 0.08), (x0 + s * 0.24, cy - s * 0.2),
                   (x0 + s * 0.24, cy + s * 0.2), (x0 + s * 0.1, cy + s * 0.08), (x0, cy + s * 0.08)], fill=INK)
        if name == 'F10':
            d.line([cx + s * 0.04, cy - s * 0.1, cx + s * 0.24, cy + s * 0.1], fill=INK, width=w)
            d.line([cx + s * 0.04, cy + s * 0.1, cx + s * 0.24, cy - s * 0.1], fill=INK, width=w)
        else:
            for k in range(1 if name == 'F11' else 3):
                r = s * (0.12 + 0.1 * k)
                d.arc([x0 + s * 0.24 - r, cy - r, x0 + s * 0.24 + r, cy + r], -50, 50, fill=INK, width=w)


def globe(d, cx, cy, r):
    w = max(2, round(r * 0.16))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=INK, width=w)
    d.ellipse([cx - r * 0.45, cy - r, cx + r * 0.45, cy + r], outline=INK, width=w)
    d.line([cx - r, cy, cx + r, cy], fill=INK, width=w)
    for k in (-0.5, 0.5):
        hw = r * math.sqrt(1 - k * k)
        d.line([cx - hw, cy + k * r, cx + hw, cy + k * r], fill=INK, width=w)


def legends(path):
    W, H = round(L.KB_W * PX), round(L.KB_D * PX)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    big, mid, small, tiny = font(3.05), font(2.45), font(1.9), font(1.45)
    sym = font(2.6)
    inset = mm(1.9)
    for k in L.keys():
        x0, y0, x1, y1 = (v * PX for v in k['box'])
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        for s, pos in k['labels']:
            if pos == 'c':
                text(d, (cx, cy), s, big, 'mm')
            elif pos == 't':
                text(d, (cx, cy - mm(3.1)), s, mid, 'mm')
            elif pos == 'b':
                text(d, (cx, cy + mm(3.1)), s, mid, 'mm')
            elif pos in ('bl', 'br', 'tl', 'tr'):
                f = sym if len(s) == 1 else small
                x = x0 + inset if pos[1] == 'l' else x1 - inset
                y = y1 - inset if pos[0] == 'b' else y0 + inset
                anchor = ('l' if pos[1] == 'l' else 'r') + ('d' if pos[0] == 'b' else 'a')
                if s == 'globe':
                    r = mm(1.2)
                    globe(d, x + r, y - r, r)
                elif s == 'esc':
                    text(d, (x, y), s, small, 'ld')
                else:
                    text(d, (x, y), s, f, anchor)
            elif pos == 'fn':
                icon(d, s, cx, cy - mm(1.6), mm(7.0))
                text(d, (cx, y1 - mm(1.5)), s, tiny, 'md')
            elif pos == 'arrow':
                h = mm(0.85)
                if s in ('◀', '▶'):
                    sg = -1 if s == '◀' else 1
                    d.polygon([(cx + sg * h, cy), (cx - sg * h, cy - h), (cx - sg * h, cy + h)], fill=INK)
                else:
                    sg = -1 if s == '▲' else 1
                    d.polygon([(cx, cy + sg * h * 0.85), (cx - h, cy - sg * h * 0.85), (cx + h, cy - sg * h * 0.85)], fill=INK)
        if k['labels'] and k['labels'][0][0] == '⇪':  # témoin de verrouillage (éteint)
            r = mm(0.45)
            d.ellipse([x0 + inset - r, y0 + inset, x0 + inset + r, y0 + inset + 2 * r], fill=(90, 92, 96, 255))
    img.save(path)
    return path


def grille(path):
    """Perforations des haut-parleurs : trous noirs (opaques) en quinconce, fond transparent."""
    px = 40000
    W, H = round(L.GRILLE_W * px), round((L.KB_D + 2 * L.WELL_PAD) * px)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pitch, r = 0.00105 * px, 0.00029 * px
    rows = int(H / (pitch * 0.866))
    for j in range(rows):
        y = (j + 0.5) * pitch * 0.866
        off = pitch / 2 if j % 2 else 0
        x = pitch / 2 + off
        while x < W - pitch / 2 + 1:
            d.ellipse([x - r, y - r, x + r, y + r], fill=(0, 0, 0, 255))
            x += pitch
    img.save(path)
    return path


if __name__ == '__main__':
    out = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent / 'tex')
    print(legends(out / 'mac_legendes.png'))
    print(grille(out / 'mac_grille.png'))
