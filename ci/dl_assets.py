import json, sys, urllib.request
from pathlib import Path
A = Path(sys.argv[1])
UA = {'User-Agent': 'resolvfy-render'}
def get(u): return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA)))
def fetch(url, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_size > 0: return 0
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r, open(dst, 'wb') as f:
        f.write(r.read())
    return dst.stat().st_size
tot = 0
MODELS = ['steel_frame_shelves_03', 'steel_frame_shelves_01', 'potted_plant_01', 'potted_plant_02', 'potted_plant_04',
          'hanging_industrial_lamp', 'modern_arm_chair_01', 'desk_lamp_arm_01', 'cardboard_box_01', 'industrial_storage_cart',
          'plastic_crate_01', 'office_notepads', 'stationery_supplies', 'ceramic_vase_01']
for m in MODELS:
    g = get(f'https://api.polyhaven.com/files/{m}')['gltf']['2k']['gltf']
    d = A / 'ph_models' / m
    tot += fetch(g['url'], d / Path(g['url']).name)
    for rel, v in g.get('include', {}).items():
        tot += fetch(v['url'], d / rel)
    print('modèle', m, flush=True)
for t in ['smooth_concrete_floor', 'concrete_floor_02', 'white_bricks', 'painted_brick', 'white_plaster_02']:
    f = get(f'https://api.polyhaven.com/files/{t}')
    for key in ('Diffuse', 'nor_gl', 'Rough', 'AO'):
        if key in f: tot += fetch(f[key]['2k']['jpg']['url'], A / 'ph' / t / f'{t}_{key}.jpg')
    if 'Displacement' in f:
        tot += fetch(f['Displacement']['2k']['png']['url'], A / 'ph' / t / f'{t}_Displacement.png')
    print('texture', t, flush=True)
h = get('https://api.polyhaven.com/files/bethnal_green_entrance')['hdri']['4k']['exr']
tot += fetch(h['url'], A / 'bethnal_green_entrance_4k.exr')
print('TOTAL', round(tot / 1e6), 'Mo')
