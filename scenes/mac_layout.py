"""Plan du portable du héros : un 14 pouces façon MacBook Pro (cotes en mètres).

Module sans Blender, partagé par mac_textures.py (légendes, grilles, PIL) et
macbook.py (géométrie) pour que les légendes tombent exactement sur les touches.

Repère du clavier : x de gauche à droite, y de l'arrière (rangée de fonctions)
vers l'avant, origine au coin arrière gauche de la grille ; 1 u = PITCH.
Disposition française (AZERTY, ISO) d'un clavier Apple : touche Entrée en L,
flèches en T inversé avec haut et bas à mi-hauteur.
"""

# --- Socle et capot (14 pouces : 312,6 × 221,2 mm, 15,5 mm fermé) ---------------------
BASE_W, BASE_D = 0.3126, 0.2212
FEET_H = 0.0012              # patins sous le socle
BODY_H = 0.0106              # épaisseur du socle
BASE_H = FEET_H + BODY_H     # dessus du socle au-dessus du bureau
CORNER_R = 0.0098            # rayon des coins, vus de dessus
LID_H, LID_T = 0.2125, 0.0050

# Dalle (14,2 pouces, 3024 × 1964) : 302,5 × 196,4 mm, dont la bande de l'encoche en haut.
DISP_W, DISP_H = 0.3025, 0.1964
NOTCH_STRIP = 0.0074         # bande noire de l'encoche (plein écran)
DISP_TOP_MARGIN = 0.0035     # bordure noire au-dessus de la dalle
DISP_BOTTOM = LID_H - DISP_TOP_MARGIN - DISP_H   # bas de la dalle, depuis le bas du capot
APP_H = DISP_H - NOTCH_STRIP                     # zone de l'application : 302,5 × 189 mm (1,60)
APP_C = DISP_BOTTOM + APP_H / 2                  # centre de l'application, depuis le bas du capot
NOTCH_W = 0.0315

# --- Clavier --------------------------------------------------------------------------
PITCH = 0.0180
GAP = 0.0017                 # espace entre deux touches
KB_W, KB_D = 15 * PITCH, 6 * PITCH
KB_BACK = 0.0098             # du bord arrière du socle au haut de la grille
WELL_PAD = 0.0018            # marge du puits noir autour des touches
KEY_R = 0.0017               # rayon des coins d'une touche
KEY_H = 0.0010               # hauteur visible d'une touche au-dessus du puits

TRACK_W, TRACK_D, TRACK_R = 0.1400, 0.0860, 0.0058
TRACK_FRONT = 0.0062         # du bord avant du socle au bas du pavé

GRILLE_W = 0.0082            # grilles des haut-parleurs, de part et d'autre du clavier

# Légendes : (texte, position). Positions : c (centre), two (haut / bas centrés),
# bl / br (bas gauche / droite), tl / tr (haut), fn (icône + F1…F12), touch (Touch ID).
ROWS = [
    [(1.5, [('esc', 'bl')])]
    + [(1.0, [(f'F{i}', 'fn')]) for i in range(1, 13)]
    + [(1.5, [('', 'touch')])],
    [(1.0, [('#', 't'), ('@', 'b')]), (1.0, [('1', 't'), ('&', 'b')]), (1.0, [('2', 't'), ('é', 'b')]),
     (1.0, [('3', 't'), ('"', 'b')]), (1.0, [('4', 't'), ("'", 'b')]), (1.0, [('5', 't'), ('(', 'b')]),
     (1.0, [('6', 't'), ('§', 'b')]), (1.0, [('7', 't'), ('è', 'b')]), (1.0, [('8', 't'), ('!', 'b')]),
     (1.0, [('9', 't'), ('ç', 'b')]), (1.0, [('0', 't'), ('à', 'b')]), (1.0, [('°', 't'), (')', 'b')]),
     (1.0, [('_', 't'), ('-', 'b')]), (2.0, [('⌫', 'br')])],
    [(1.5, [('⇥', 'bl')])]
    + [(1.0, [(c, 'c')]) for c in 'AZERTYUIOP']
    + [(1.0, [('¨', 't'), ('^', 'b')]), (1.0, [('*', 't'), ('$', 'b')])],
    [(1.75, [('⇪', 'bl')])]
    + [(1.0, [(c, 'c')]) for c in 'QSDFGHJKLM']
    + [(1.0, [('%', 't'), ('ù', 'b')]), (1.0, [('£', 't'), ('`', 'b')])],
    [(1.25, [('⇧', 'bl')]), (1.0, [('>', 't'), ('<', 'b')])]
    + [(1.0, [(c, 'c')]) for c in 'WXCVBN']
    + [(1.0, [('?', 't'), (',', 'b')]), (1.0, [('.', 't'), (';', 'b')]), (1.0, [('/', 't'), (':', 'b')]),
       (1.0, [('+', 't'), ('=', 'b')]), (2.75, [('⇧', 'br')])],
    [(1.0, [('fn', 'tr'), ('globe', 'bl')]), (1.0, [('⌃', 'tr'), ('ctrl', 'bl')]), (1.0, [('⌥', 'tr'), ('alt', 'bl')]),
     (1.25, [('⌘', 'tr'), ('cmd', 'bl')]), (5.5, []), (1.25, [('⌘', 'tl'), ('cmd', 'br')]),
     (1.0, [('⌥', 'tl'), ('alt', 'br')]), (1.0, [('◀', 'arrow')]), (1.0, None), (1.0, [('▶', 'arrow')])],
]


def keys():
    """Touches : liste de dict(poly=[(x, y)…] en mètres, box=(x0, y0, x1, y1), labels=[…], kind)."""
    out = []
    g = GAP / 2
    P = PITCH

    def rect(x0, y0, x1, y1, labels, kind='key'):
        out.append({'poly': [(x0 + g, y0 + g), (x1 - g, y0 + g), (x1 - g, y1 - g), (x0 + g, y1 - g)],
                    'box': (x0 + g, y0 + g, x1 - g, y1 - g), 'labels': labels, 'kind': kind})

    for r, row in enumerate(ROWS):
        x = 0.0
        y0, y1 = r * P, (r + 1) * P
        for u, labels in row:
            x0, x1 = x * P, (x + u) * P
            if labels is None:  # flèches haut et bas, à mi-hauteur
                ym = (y0 + y1) / 2
                rect(x0, y0, x1, ym, [('▲', 'arrow')])
                rect(x0, ym, x1, y1, [('▼', 'arrow')])
            elif r == 0 and labels[0][1] == 'touch':
                rect(x0, y0, x1, y1, labels, kind='touch')
            else:
                rect(x0, y0, x1, y1, labels)
            x += u
    # Entrée ISO en L : 1,5 u sur la rangée A, 1,25 u sur la rangée Q.
    a, b = 13.5 * P, 13.75 * P
    out.append({'poly': [(a + g, 2 * P + g), (15 * P - g, 2 * P + g), (15 * P - g, 4 * P - g),
                         (b + g, 4 * P - g), (b + g, 3 * P - g), (a + g, 3 * P - g)],
                'box': (a + g, 2 * P + g, 15 * P - g, 4 * P - g), 'labels': [('↩', 'br')], 'kind': 'key'})
    return out


def fillet(points, r, seg=6):
    """Polygone aux coins arrondis (coins rentrants compris) : rayon r, seg segments par coin."""
    import math
    n = len(points)
    out = []
    for i in range(n):
        p = points[i]
        a, b = points[i - 1], points[(i + 1) % n]
        ux, uy = a[0] - p[0], a[1] - p[1]
        vx, vy = b[0] - p[0], b[1] - p[1]
        lu, lv = math.hypot(ux, uy), math.hypot(vx, vy)
        ux, uy, vx, vy = ux / lu, uy / lu, vx / lv, vy / lv
        cos_t = max(-1.0, min(1.0, ux * vx + uy * vy))
        theta = math.acos(cos_t)
        rr = min(r, 0.45 * min(lu, lv) * math.tan(theta / 2))
        d = rr / math.tan(theta / 2)
        s = (p[0] + ux * d, p[1] + uy * d)
        e = (p[0] + vx * d, p[1] + vy * d)
        bx, by = ux + vx, uy + vy
        lb = math.hypot(bx, by)
        h = rr / math.sin(theta / 2)
        c = (p[0] + bx / lb * h, p[1] + by / lb * h)
        a0 = math.atan2(s[1] - c[1], s[0] - c[0])
        a1 = math.atan2(e[1] - c[1], e[0] - c[0])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        for k in range(seg + 1):
            t = a0 + da * k / seg
            out.append((c[0] + rr * math.cos(t), c[1] + rr * math.sin(t)))
    return out


def rounded_rect(w, h, r, seg=8, cx=0.0, cy=0.0, r_top=None, r_bottom=None):
    """Rectangle centré sur (cx, cy), y vers le haut ; rayons distincts en haut et en bas si besoin."""
    rt = r if r_top is None else r_top
    rb = r if r_bottom is None else r_bottom
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    pts = []
    for (px, py), rr in (((x0, y0), rb), ((x1, y0), rb), ((x1, y1), rt), ((x0, y1), rt)):
        if rr <= 0:
            pts.append((px, py))
        else:
            pts.extend(fillet_corner(px, py, x0, x1, y0, y1, rr, seg))
    return pts


def fillet_corner(px, py, x0, x1, y0, y1, r, seg):
    import math
    cx = px + (r if px == x0 else -r)
    cy = py + (r if py == y0 else -r)
    start = {(x0, y0): math.pi, (x1, y0): 1.5 * math.pi, (x1, y1): 0.0, (x0, y1): 0.5 * math.pi}[(px, py)]
    return [(cx + r * math.cos(start + 0.5 * math.pi * k / seg), cy + r * math.sin(start + 0.5 * math.pi * k / seg))
            for k in range(seg + 1)]
