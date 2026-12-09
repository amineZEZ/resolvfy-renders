"""Images du héros 3D : premier plan (summit.py, film transparent) posé sur la
mer de nuages, puis AVIF + WebP en 1600 et 960 px pour le lecteur au défilement.

  python3 compose_hero.py out/frames ../../../public/brand/3d/heros [--only 1,60,120]

Pendant le travelling (environ 4,7 m), les nuages, à des centaines de mètres,
ne bougent presque pas : la platine grossit de 1 % et se floute peu à peu,
comme la profondeur de champ de la caméra qui s'ouvre (f/8 -> f/2,8).
"""
import sys
from pathlib import Path

from PIL import Image, ImageFilter

PLATE = Path(__file__).resolve().parents[3] / 'public/brand/3d/nuages-2880.webp'
W, H = 1920, 1080
SIZES = {1600: (42, 70), 960: (46, 72)}  # largeur: (qualité AVIF, qualité WebP) des images en mouvement
FIRST = {1600: (64, 82), 960: (62, 80)}  # la première image sert d'affiche : plus nette


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def main():
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    only = None
    if '--only' in sys.argv:
        only = {int(x) for x in sys.argv[sys.argv.index('--only') + 1].split(',')}
    plate = Image.open(PLATE).convert('RGB').resize((W, H), Image.LANCZOS)
    frames = sorted(src.glob('f_*.png'))
    n = 120
    for w in SIZES:
        (dst / str(w)).mkdir(parents=True, exist_ok=True)
    for path in frames:
        i = int(path.stem.split('_')[1])
        if only and i not in only:
            continue
        t = (i - 1) / (n - 1)
        k = 1 + 0.012 * smooth(t)
        bw, bh = round(W * k), round(H * k)
        bg = plate.resize((bw, bh), Image.LANCZOS).crop(((bw - W) // 2, (bh - H) // 2, (bw - W) // 2 + W, (bh - H) // 2 + H))
        blur = 7.0 * smooth(t / 0.8)
        if blur > 0.3:
            bg = bg.filter(ImageFilter.GaussianBlur(blur))
        fg = Image.open(path).convert('RGBA')
        im = bg.convert('RGBA')
        im.alpha_composite(fg)
        im = im.convert('RGB')
        for w, (qa, qw) in (FIRST if i == 1 else SIZES).items():
            cur = im.resize((w, round(w * H / W)), Image.LANCZOS)
            name = f'f-{i:03d}'
            cur.save(dst / str(w) / f'{name}.avif', 'AVIF', quality=qa, speed=6)
            cur.save(dst / str(w) / f'{name}.webp', 'WEBP', quality=qw, method=5)
        print(i, flush=True)


if __name__ == '__main__':
    main()
