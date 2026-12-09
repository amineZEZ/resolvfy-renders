"""Images du héros 3D : images de summit.py (atelier complet, opaques depuis le 09/12 ;
les anciennes, sur film transparent, sont posées sur la plaque de nuages), puis AVIF + WebP en 3840, 2560, 1600 et 960 px pour le lecteur au défilement.

  python3 compose_hero.py out/frames4k ../../../public/brand/3d/heros [--plate out/plate4k.png] [--only 1,60,120]

Rendu 4K (09/12) : images 3840 × 2160 sur GitHub Actions (workflow summit), plaque de
nuages rendue en 4K (workflow render, scène hero_plate, --scale 2).

Pendant le travelling (environ 4,7 m), les nuages, à des centaines de mètres,
ne bougent presque pas : la platine grossit de 1 % et se floute peu à peu,
comme la profondeur de champ de la caméra qui s'ouvre (f/8 -> f/2,8).
"""
import sys
from pathlib import Path

from PIL import Image, ImageFilter

PLATE = Path(__file__).resolve().parents[3] / 'public/brand/3d/nuages-2880.webp'
W, H = 3840, 2160
# largeur: (qualité AVIF, qualité WebP) des images en mouvement ; la première image sert d'affiche, plus nette.
SIZES = {3840: (50, 72), 2560: (48, 72), 1600: (46, 72), 960: (48, 74)}
FIRST = {3840: (66, 84), 2560: (66, 84), 1600: (66, 84), 960: (64, 82)}


def smooth(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def main():
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    only = None
    if '--only' in sys.argv:
        only = {int(x) for x in sys.argv[sys.argv.index('--only') + 1].split(',')}
    plate_path = Path(sys.argv[sys.argv.index('--plate') + 1]) if '--plate' in sys.argv else PLATE
    plate = None
    frames = sorted(src.glob('f_*.png'))
    n = 120
    for w in SIZES:
        (dst / str(w)).mkdir(parents=True, exist_ok=True)
    for path in frames:
        i = int(path.stem.split('_')[1])
        if only and i not in only:
            continue
        t = (i - 1) / (n - 1)
        fg = Image.open(path)
        if fg.mode == 'RGB':  # image opaque : le décor est déjà dans le rendu
            im = fg if fg.size == (W, H) else fg.resize((W, H), Image.LANCZOS)
            encode(im, i, dst)
            continue
        if plate is None:
            plate = Image.open(plate_path).convert('RGB')
            if plate.size != (W, H):
                plate = plate.resize((W, H), Image.LANCZOS)
        k = 1 + 0.012 * smooth(t)
        bw, bh = round(W * k), round(H * k)
        bg = plate.resize((bw, bh), Image.LANCZOS).crop(((bw - W) // 2, (bh - H) // 2, (bw - W) // 2 + W, (bh - H) // 2 + H))
        blur = 7.0 * (W / 1920) * smooth(t / 0.8)
        if blur > 0.3:
            bg = bg.filter(ImageFilter.GaussianBlur(blur))
        fg = fg.convert('RGBA')
        if fg.size != (W, H):
            fg = fg.resize((W, H), Image.LANCZOS)
        im = bg.convert('RGBA')
        im.alpha_composite(fg)
        encode(im.convert('RGB'), i, dst)


def encode(im, i, dst):
    for w, (qa, qw) in (FIRST if i == 1 else SIZES).items():
        cur = im if w == W else im.resize((w, round(w * H / W)), Image.LANCZOS)
        name = f'f-{i:03d}'
        cur.save(dst / str(w) / f'{name}.avif', 'AVIF', quality=qa, speed=6)
        cur.save(dst / str(w) / f'{name}.webp', 'WEBP', quality=qw, method=5)
    print(i, flush=True)


if __name__ == '__main__':
    main()
