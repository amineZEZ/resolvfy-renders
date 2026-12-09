"""Rendus -> images du site (public/brand/3d) : AVIF + WebP, plusieurs largeurs.

python3 publish.py <dossier des rendus> <public/brand/3d>

Attend : hero_plate.png, hero_parcel.png (RGBA), sq_detect.png, sq_label.png,
sq_caps.png, sq_journal.png, wide_lineup.png. Ceux qui manquent sont ignorés.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageFilter

SRC = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
FRAME = (2880, 1620)


def grain(im, amount=0.7):
    """Grain très fin : casse les aplats et les bandes des dégradés du ciel."""
    noise = Image.effect_noise(im.size, 64).filter(ImageFilter.GaussianBlur(0.35))
    noise = noise.point(lambda v: 128 + (v - 128) * amount / 8)
    return _add(im, noise)


def _add(base, noise):
    import numpy as np

    a = np.asarray(base).astype(np.int16)
    n = np.asarray(noise).astype(np.int16)[..., None] - 128
    return Image.fromarray(np.clip(a + n, 0, 255).astype('uint8'))


def save(im, stem, widths, quality_avif=60, quality_webp=82):
    for w in widths:
        h = round(im.height * w / im.width)
        cur = im if w == im.width else im.resize((w, h), Image.LANCZOS)
        cur.save(OUT / f'{stem}-{w}.webp', 'WEBP', quality=quality_webp, method=6)
        cur.save(OUT / f'{stem}-{w}.avif', 'AVIF', quality=quality_avif, speed=4)
        print('  ', f'{stem}-{w}', cur.size)


def near_soften(im, start=0.42, radius=3.2, strength=0.9):
    """Flou progressif vers le bas du cadre (nuages proches) : la profondeur de champ
    d'un objectif, qui gomme aussi les taches du débruitage dans les ombres du volume."""
    import numpy as np

    h = im.height
    y = np.clip((np.arange(h) / h - start) / (1 - start), 0, 1)
    m = (y * y * (3 - 2 * y) * strength * 255).astype('uint8')
    mask = Image.fromarray(np.repeat(m[:, None], im.width, axis=1))
    return Image.composite(im.filter(ImageFilter.GaussianBlur(radius)), im, mask)


def plate():
    p = SRC / 'hero_plate.png'
    if not p.exists():
        return
    im = Image.open(p).convert('RGB')
    if im.size != FRAME:
        im = im.resize(FRAME, Image.LANCZOS)
    im = near_soften(im)
    im = grain(im)
    save(im, 'nuages', [2880, 1920, 1280], quality_avif=58)


def parcel():
    p = SRC / 'hero_parcel.png'
    if not p.exists():
        return None
    im = Image.open(p).convert('RGBA')
    if im.size != FRAME:
        im = im.resize(FRAME, Image.LANCZOS)
    alpha = im.split()[3]
    box = alpha.point(lambda v: 255 if v > 6 else 0).getbbox()
    pad = 6
    box = (max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, FRAME[0]), min(box[3] + pad, FRAME[1]))
    crop = im.crop(box)
    crop.save(OUT / 'colis-heros.webp', 'WEBP', quality=90, method=6)
    crop.save(OUT / 'colis-heros.avif', 'AVIF', quality=72, speed=4)
    res = {
        'left': round(box[0] / FRAME[0] * 100, 2),
        'top': round(box[1] / FRAME[1] * 100, 2),
        'width': round((box[2] - box[0]) / FRAME[0] * 100, 2),
        'px': crop.size,
    }
    print('  colis-heros', res)
    return res


def square(name, stem):
    p = SRC / f'{name}.png'
    if p.exists():
        save(Image.open(p).convert('RGB'), stem, [1600, 900])


def lineup():
    p = SRC / 'wide_lineup.png'
    if p.exists():
        save(Image.open(p).convert('RGB'), 'colis-alignes', [2880, 1440])


plate()
box = parcel()
for name, stem in [('sq_detect', 'detection'), ('sq_label', 'etiquette'), ('sq_caps', 'plafonds'), ('sq_journal', 'journal')]:
    square(name, stem)
lineup()
if box:
    (OUT / 'colis-heros.json').write_text(json.dumps(box))
