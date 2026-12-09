"""Scènes du site Resolvfy.

blender -b -P scenes.py -- --scene NOM --out fichier.png [--res L H] [--samples N]
        [--device GPU|CPU] [--seed S] [--exr] [--nodenoise]
"""
import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib  # noqa: E402

ASSETS = lib.ASSETS


def studio_parcel(args):
    """Un colis seul, en studio clair : l'objet du quotidien, traité comme un produit."""
    lib.reset()
    lib.cyclorama(color='#f3f2ef', rough=0.7)
    lib.make_parcel(seed=3, label=(0.07, 0.072, 90), rotation=-18)
    lib.world_hdri(ASSETS / 'studio_small_08_2k.exr', strength=0.25, rotation=40, visible=False, bg_color='#ecebe8')
    lib.area_light('key', (-2.0, -0.7, 2.3), (0, 0, 0.15), 1.6, 75, color='#fff4e8')
    lib.area_light('fill', (1.8, -1.2, 0.8), (0, 0, 0.15), 2.5, 4, color='#eef3ff')
    lib.area_light('rim', (0.9, 1.6, 1.4), (0, 0, 0.2), 1.0, 30, color='#ffffff')
    lib.camera((1.05, -1.55, 0.82), (0.0, 0.0, 0.13), lens=100, fstop=11)
    return dict(res=(1600, 1600), samples=512, exposure=0.3)


HERO_ELEV, HERO_ROT, HERO_CAM_Z = 5.0, -68.0, 380.0


def _hero_base():
    lib.reset()
    lib.sky_world(sun_elev=HERO_ELEV, sun_rot=HERO_ROT, strength=1.0)
    lib.sun_light(HERO_ELEV, HERO_ROT, strength=14.0, color='#ffc68f')
    pitch = math.radians(8.0)
    z = HERO_CAM_Z
    lib.camera((0, 0, z), (0, 10, z - 10 * math.tan(pitch)), lens=32)


def _hero_parcel():
    lib.make_parcel(seed=5, label=(0.07, 0.072, 90), location=(0.0, 7.0, HERO_CAM_Z - 1.78), rotation=24)


def _hero_clouds():
    lib.cloud_sea(size=16000, height=300, seed=4, density=0.06, coverage=0.62, puff=260.0, step_rate=4.0, aniso=0.6)


def hero_clouds(args):
    """Héros (aperçu local) : un colis suspendu au-dessus d'une mer de nuages, à l'aube."""
    _hero_base()
    _hero_clouds()
    _hero_parcel()
    return dict(res=(2880, 1620), samples=512, exposure=-1.6, volume_bounces=6)


def hero_plate(args):
    """Héros, plaque de fond : la mer de nuages seule (rendue à 1920 × 1080, agrandie au montage)."""
    _hero_base()
    _hero_clouds()
    return dict(res=(1920, 1080), samples=256, exposure=-1.6, volume_bounces=6)


def hero_parcel(args):
    """Héros, le colis seul sur fond transparent, éclairé comme au-dessus des nuages."""
    _hero_base()
    _hero_parcel()
    # Le rebond des nuages : un grand plan blanc invisible pour la caméra.
    lib.bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, 240))
    plane = lib.bpy.context.active_object
    plane.data.materials.append(lib.simple_material('bounce', '#f2f4f8', rough=1.0))
    plane.visible_camera = False
    lib.bpy.context.scene.render.film_transparent = True
    return dict(res=(2880, 1620), samples=512, exposure=-1.6, transparent=True)


def _studio(bg='#f3f2ef', key=(-2.0, -0.7, 2.3), key_power=75, rim=30, hdri_strength=0.25, target=(0, 0, 0.15)):
    lib.cyclorama(color=bg, rough=0.7)
    lib.world_hdri(ASSETS / 'studio_small_08_2k.exr', strength=hdri_strength, rotation=40, visible=False, bg_color=bg)
    lib.area_light('key', key, target, 1.6, key_power, color='#fffaf4')
    lib.area_light('fill', (1.8, -1.2, 0.8), target, 2.5, 4, color='#f4f7ff')
    lib.area_light('rim', (0.9, 1.6, 1.4), target, 1.0, rim, color='#ffffff')


def sq_detect(args):
    """Détection : le point bleu du logo, suspendu au-dessus du colis repéré."""
    lib.reset()
    _studio()
    lib.make_parcel(seed=11, label=(0.07, 0.072, 90), rotation=-24)
    mat = lib.simple_material('dot', '#0054f9', rough=0.08, coat=1.0)
    lib.bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=0.045, location=(0.0, 0.0, 0.26 + 0.13))
    s = lib.bpy.context.active_object
    lib.bpy.ops.object.shade_smooth()
    s.data.materials.append(mat)
    lib.camera((1.2, -1.78, 1.0), (0.0, 0.0, 0.17), lens=85, fstop=11)
    return dict(res=(1600, 1600), samples=512, exposure=0.3, view='Khronos PBR Neutral')


def sq_caps(args):
    """Gestes plafonnés : trois colis empilés, du plus grand au plus petit, parfaitement d'aplomb."""
    lib.reset()
    _studio(target=(0, 0, 0.3))
    lib.make_parcel(0.46, 0.34, 0.24, name='p1', seed=21, label=None, rotation=-20)
    lib.make_parcel(0.36, 0.28, 0.20, name='p2', seed=22, label=None, rotation=-14, location=(0.0, 0.0, 0.24))
    lib.make_parcel(0.26, 0.20, 0.15, name='p3', seed=23, label=(0.0, 0.05, 0), rotation=-24, location=(0.0, 0.0, 0.44), logo=False)
    lib.camera((1.4, -2.1, 1.0), (0.0, 0.0, 0.28), lens=80, fstop=11)
    return dict(res=(1600, 1600), samples=512, exposure=0.3, view='Khronos PBR Neutral')


def sq_journal(args):
    """Journal immuable : le rouleau du journal se déroule devant le colis."""
    lib.reset()
    _studio(target=(0, -0.2, 0.08))
    lib.make_parcel(seed=31, label=None, rotation=-12, location=(0.05, 0.12, 0))
    lib.receipt_roll(location=(-0.06, -0.1, 0), rotation=122, run=0.26, curl=0.05)
    lib.camera((0.42, -1.05, 0.30), (0.03, -0.3, 0.05), lens=85, fstop=5.6)
    return dict(res=(1600, 1600), samples=512, exposure=0.3, view='Khronos PBR Neutral')


def sq_label(args):
    """Rédaction contrôlée : l'étiquette, en gros plan, chaque information à sa place."""
    lib.reset()
    _studio(key=(-1.6, -0.4, 2.0), target=(0.07, 0.07, 0.26))
    lib.make_parcel(seed=41, label=(0.07, 0.085, 90), rotation=0)
    lib.camera((0.5, 0.3, 0.6), (0.07, 0.085, 0.26), lens=90, fstop=4.0)
    return dict(res=(1600, 1600), samples=512, exposure=0.3, view='Khronos PBR Neutral')


def wide_lineup(args):
    """Tous les colis de la boutique, alignés : grands, petits, chacun suivi."""
    lib.reset()
    _studio(target=(0, 0, 0.15), key=(-2.6, -1.0, 2.6), key_power=110)
    specs = [
        ((0.30, 0.22, 0.16), -1.05, -14, 51),
        ((0.46, 0.34, 0.30), -0.55, -20, 52),
        ((0.40, 0.30, 0.26), 0.02, -16, 53),
        ((0.24, 0.24, 0.24), 0.50, -22, 54),
        ((0.34, 0.26, 0.20), 0.98, -12, 55),
    ]
    for k, ((w, d, h), x, rot, seed) in enumerate(specs):
        lib.make_parcel(w, d, h, name=f'l{k}', seed=seed, label=(0.04, 0.04, 90) if k == 2 else None,
                        rotation=rot, location=(x, 0.02 * (k % 2), 0), logo=k in (1, 2, 4))
    lib.camera((1.1, -5.4, 0.95), (0.0, 0.0, 0.2), lens=75, fstop=11)
    return dict(res=(2880, 1440), samples=512, exposure=0.3, view='Khronos PBR Neutral')


SCENES = {f.__name__: f for f in [studio_parcel, hero_clouds, hero_plate, hero_parcel, sq_detect, sq_caps, sq_journal, sq_label, wide_lineup]}


def main():
    argv = sys.argv[sys.argv.index('--') + 1 :] if '--' in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument('--scene', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--res', nargs=2, type=int)
    p.add_argument('--scale', type=float, default=1.0)
    p.add_argument('--samples', type=int)
    p.add_argument('--device', default='GPU')
    p.add_argument('--seed', type=int, default=0)
    p.add_argument('--offset', type=int, default=0, help='premier échantillon (rendu découpé par tranches)')
    p.add_argument('--exr', action='store_true', help='EXR multicouche bruité (pour fusion des passes)')
    p.add_argument('--nodenoise', action='store_true')
    p.add_argument('--save-blend')
    p.add_argument('--view')
    p.add_argument('--border', nargs=4, type=float, help='recadrage x0 x1 y0 y1 (fractions, y depuis le bas)')
    a = p.parse_args(argv)
    cfg = SCENES[a.scene](a)
    res = tuple(a.res) if a.res else cfg['res']
    res = (round(res[0] * a.scale), round(res[1] * a.scale))
    scene = lib.render_settings(
        res=res,
        samples=a.samples or cfg['samples'],
        device=a.device,
        denoise=not (a.nodenoise or a.exr),
        exposure=cfg.get('exposure', 0.0),
        look=cfg.get('look', 'AgX - Base Contrast'),
        seed=a.seed,
        volume_bounces=cfg.get('volume_bounces', 0),
        adaptive=not a.exr,
        view=a.view or cfg.get('view', 'AgX'),
    )
    scene.cycles.sample_offset = a.offset
    if a.exr:
        vl = scene.view_layers[0]
        vl.cycles.denoising_store_passes = True
        vl.use_pass_vector = True  # exigé par l'opérateur de débruitage
        s = scene.render.image_settings
        s.media_type = 'MULTI_LAYER_IMAGE'
        s.file_format = 'OPEN_EXR_MULTILAYER'
        s.color_depth = '32'
        s.exr_codec = 'ZIP'
    if cfg.get('transparent'):
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = 'RGBA'
    if a.border:
        r = scene.render
        r.use_border, r.use_crop_to_border = True, True
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = a.border
    if a.save_blend:
        lib.bpy.ops.wm.save_as_mainfile(filepath=a.save_blend)
    lib.render(a.out)


main()
