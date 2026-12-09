"""Textures imprimées du colis : logo (impression flexo sur le carton), ruban
adhésif bleu à la marque, étiquette d'expédition thermique.

python3 make_textures.py <dossier de sortie> <racine du projet>
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(sys.argv[1])
ROOT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)

BLUE = (0, 84, 249)
INK = (19, 19, 19)


def font(path, size, wght=None):
    f = ImageFont.truetype(str(path), size)
    if wght is not None:
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
    return f


INTER = ROOT / 'node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2'
MONO = ROOT / 'node_modules/geist/dist/fonts/geist-mono/GeistMono-Medium.ttf'
MONO_B = ROOT / 'node_modules/geist/dist/fonts/geist-mono/GeistMono-Bold.ttf'
try:
    font(INTER, 20)
except Exception:
    INTER = Path('/System/Library/Fonts/HelveticaNeue.ttc')


# --- Le R, d'après MARK_PATH (grille de 48) -------------------------------------
def arc_points(p1, p2, r, large, sweep, n=64):
    (x1, y1), (x2, y2) = p1, p2
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = x2 - x1, y2 - y1
    d = math.hypot(dx, dy)
    h = math.sqrt(max(r * r - (d / 2) ** 2, 0))
    ux, uy = -dy / d, dx / d
    sign = 1 if large != sweep else -1
    cx, cy = mx + sign * h * ux, my + sign * h * uy
    a1 = math.atan2(y1 - cy, x1 - cx)
    a2 = math.atan2(y2 - cy, x2 - cx)
    da = a2 - a1
    if sweep and da < 0:
        da += 2 * math.pi
    if not sweep and da > 0:
        da -= 2 * math.pi
    return [(cx + r * math.cos(a1 + da * t / n), cy + r * math.sin(a1 + da * t / n)) for t in range(1, n + 1)]


def r_outline():
    pts = [(11, 7), (26, 7)]
    pts += arc_points((26, 7), (30.4, 29.1), 11.5, 0, 1)
    pts += [(38.5, 41), (29.4, 41), (22.4, 30.1), (18.5, 30.1), (18.5, 41), (11, 41)]
    return pts


def draw_mark(img, x, y, size, color, dot, hole=None):
    """Dessine le R (taille = côté de la grille de 48) en (x, y)."""
    d = ImageDraw.Draw(img)
    s = size / 48
    d.polygon([(x + px * s, y + py * s) for px, py in r_outline()], fill=color)
    cx, cy = x + 26 * s, y + 18.5 * s
    d.ellipse([cx - 4.7 * s, cy - 4.7 * s, cx + 4.7 * s, cy + 4.7 * s], fill=hole)
    d.ellipse([cx - 2.6 * s, cy - 2.6 * s, cx + 2.6 * s, cy + 2.6 * s], fill=dot)


# --- 1. Impression sur le carton : RGBA, transparent hors encre -------------------
def print_logo():
    S = 2048
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    draw_mark(img, 0, 0, S, INK + (255,), BLUE + (255,), hole=(0, 0, 0, 0))
    img.save(OUT / 'print_logo.png')

    # Le nom, sous le symbole : une bande de texte séparée, plus large que haute.
    W, H = 4096, 768
    word = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(word)
    f = font(INTER, 560, 640)
    bbox = d.textbbox((0, 0), 'Resolvfy', font=f)
    d.text(((W - (bbox[2] - bbox[0])) / 2 - bbox[0], (H - (bbox[3] - bbox[1])) / 2 - bbox[1]), 'Resolvfy', font=f, fill=INK + (255,))
    word.save(OUT / 'print_word.png')

    # Logotype du 09/12 : le R fait la capitale de « Resolvfy » (brand/logo).
    lock = Image.open(OUT / 'logo_tex-encre.png').convert('RGBA')
    lock.save(OUT / 'print_lockup.png')


def lockup(color_file, height):
    """Le logotype à la hauteur voulue (px), depuis les rendus 4096 px de brand/logo."""
    im = Image.open(OUT / color_file).convert('RGBA')
    bbox = im.getbbox()
    im = im.crop(bbox)
    w = round(im.width * height / im.height)
    return im.resize((w, int(height)), Image.LANCZOS)


# --- 2. Ruban adhésif : 50 mm de large, motif répété tous les 250 mm --------------
def tape():
    PX = 16  # px par mm
    W, H = 50 * PX, 250 * PX
    img = Image.new('RGB', (W, H), BLUE)
    # Le texte court le long du ruban : on dessine à plat puis on tourne.
    strip = Image.new('RGBA', (H, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(strip)
    lock = lockup('logo_tex-blanc.png', 17 * PX)
    x0 = (H / 2 - lock.width) / 2
    for k in range(2):
        x = int(x0 + k * H / 2)
        strip.alpha_composite(lock, (x, int((W - lock.height) / 2)))
    # Deux filets fins près des bords, comme sur les rubans imprimés.
    for yy in (4 * PX, W - 4 * PX):
        d.rectangle([0, yy - PX // 2, H, yy + PX // 2], fill=(255, 255, 255, 120))
    strip = strip.rotate(90, expand=True)
    img.paste(strip, (0, 0), strip)
    img.save(OUT / 'tape.png')


# --- 3. Étiquette d'expédition 100 × 150 mm -------------------------------------
def code128ish(rng, n):
    bars = []
    for _ in range(n):
        bars += [rng.choice([1, 1, 1, 2, 2, 3, 4]) for _ in range(6)]
    return [2, 1, 1, 4, 1, 2] + bars + [2, 3, 3, 1, 1, 1, 2]


def label():
    PX = 12
    W, H = 100 * PX, 150 * PX
    img = Image.new('RGB', (W, H), (250, 250, 247))
    d = ImageDraw.Draw(img)
    ink = (24, 24, 26)
    m = 6 * PX

    def t(x, y, s, size, fnt=INTER, wght=500, fill=ink, anchor='la'):
        d.text((x, y), s, font=font(fnt, size, wght), fill=fill, anchor=anchor)

    # En-tête
    lock = lockup('logo_tex-encre-plein.png', 7.4 * PX)
    img.paste(lock, (m, int(m + 0.4 * PX)), lock)
    t(W - m, m + 1.2 * PX, 'COLIS SUIVI', int(3.4 * PX), fnt=MONO_B, anchor='ra')
    t(W - m, m + 5.6 * PX, '1,2 kg · 08/12/26', int(3.0 * PX), fnt=MONO, anchor='ra')
    y = m + 14 * PX
    d.rectangle([m, y, W - m, y + PX // 3], fill=ink)

    # Destinataire
    y += 5 * PX
    t(m, y, 'DESTINATAIRE', int(2.8 * PX), fnt=MONO_B)
    y += 5 * PX
    for line, size, w in [
        ('Camille Roux', 5.6, 640),
        ('14 rue des Tanneurs', 4.6, 480),
        ('69002 Lyon', 4.6, 480),
        ('France', 4.6, 480),
    ]:
        t(m, y, line, int(size * PX), wght=w)
        y += int(size * PX * 1.32)

    # Code de tri, en grand
    y += 4 * PX
    d.rectangle([m, y, W - m, y + 22 * PX], fill=ink)
    t(m + 4 * PX, y + 11 * PX, 'LYS 02', int(12 * PX), fnt=MONO_B, fill=(250, 250, 247), anchor='lm')
    t(W - m - 4 * PX, y + 11 * PX, 'J+1', int(9 * PX), fnt=MONO_B, fill=(250, 250, 247), anchor='rm')
    y += 27 * PX

    # Code-barres
    rng = random.Random(7)
    bars = code128ish(rng, 11)
    total = sum(bars)
    unit = (W - 2 * m) / total
    x = m
    for i, b in enumerate(bars):
        if i % 2 == 0:
            d.rectangle([round(x), y, round(x + b * unit) - 1, y + 26 * PX], fill=ink)
        x += b * unit
    y += 28 * PX
    t(W / 2, y, '7Q 4821 0937 5FR', int(5 * PX), fnt=MONO, anchor='ma')
    y += 8 * PX

    # Pied : matrice 2D + mentions
    cell = int(1.1 * PX)
    n = 22
    for i in range(n):
        for j in range(n):
            edge = i == 0 or j == 0 or (i == n - 1 and j % 2 == 0) or (j == n - 1 and i % 2 == 0)
            if edge or rng.random() < 0.48:
                d.rectangle([m + j * cell, y + i * cell, m + (j + 1) * cell - 1, y + (i + 1) * cell - 1], fill=ink)
    tx = m + n * cell + 5 * PX
    for line in ['Suivi par Resolvfy', 'resolvfy.com/suivi', 'Lot 2026-12-B']:
        t(tx, y + PX, line, int(3.4 * PX), fnt=MONO)
        y += int(5.2 * PX)
    img.save(OUT / 'label.png')


def receipt():
    """Ticket thermique 80 mm : le journal d'un dossier, ligne par ligne."""
    PX = 14
    W, H = 80 * PX, 320 * PX
    img = Image.new('RGB', (W, H), (247, 246, 242))
    d = ImageDraw.Draw(img)
    ink = (38, 38, 42)
    m = 7 * PX
    y = 14 * PX

    def t(s, size, fnt=MONO, x=None, anchor='la', fill=ink):
        d.text((m if x is None else x, y), s, font=font(fnt, int(size * PX)), fill=fill, anchor=anchor)

    draw_mark(img, W / 2 - 6 * PX, y, 12 * PX, ink, ink, hole=(247, 246, 242))
    y += 16 * PX
    t('RESOLVFY · JOURNAL', 3.6, MONO_B, x=W / 2, anchor='ma')
    y += 7 * PX
    t('Dossier #1042 · Colissimo', 3.2, x=W / 2, anchor='ma')
    y += 9 * PX
    for k in range(0, W - 2 * m, 2 * PX):
        d.rectangle([m + k, y, m + k + PX, y + PX // 4], fill=ink)
    y += 7 * PX
    rows = [
        ('09:00:00.014', 'case.detected'),
        ('09:00:00.031', 'rule.applied'),
        ('09:00:00.041', 'action.claimed'),
        ('09:00:00.118', 'discount.created'),
        ('09:00:00.162', 'action.succeeded'),
        ('09:00:01.003', 'email.sent'),
        ('09:00:01.004', 'case.notified'),
    ]
    for ts, ev in rows:
        t(ts, 3.3)
        t(ev, 3.3, MONO_B, x=W - m, anchor='ra')
        y += 7 * PX
    y += 3 * PX
    for k in range(0, W - 2 * m, 2 * PX):
        d.rectangle([m + k, y, m + k + PX, y + PX // 4], fill=ink)
    y += 7 * PX
    t('Plafond par commande', 3.1)
    t('15,00 €', 3.1, MONO_B, x=W - m, anchor='ra')
    y += 6 * PX
    t('Geste appliqué', 3.1)
    t('code 10 %', 3.1, MONO_B, x=W - m, anchor='ra')
    y += 10 * PX
    t('sha256 7f3a 19c2 … 4be0 c91e', 2.8, x=W / 2, anchor='ma')
    y += 6 * PX
    t('Entrée scellée · non modifiable', 2.8, x=W / 2, anchor='ma')
    img.save(OUT / 'receipt.png')


print_logo()
tape()
label()
receipt()
print('ok', sorted(p.name for p in OUT.iterdir()))
