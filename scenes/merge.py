"""Fusionne les tranches EXR (bpy.ops.cycles.merge_images), débruite, puis écrit un PNG 16 bits
avec la gestion des couleurs de la scène.

blender -b -P merge.py -- --scene NOM --out final.png tranche1.exr tranche2.exr ...
"""
import argparse
import sys
from pathlib import Path

import bpy

argv = sys.argv[sys.argv.index('--') + 1 :]
p = argparse.ArgumentParser()
p.add_argument('--out', required=True)
p.add_argument('--view', default='AgX')
p.add_argument('--look', default='AgX - Base Contrast')
p.add_argument('--exposure', type=float, default=0.0)
p.add_argument('--rgba', action='store_true')
p.add_argument('inputs', nargs='+')
a = p.parse_args(argv)

out = Path(a.out).resolve()
merged = out.with_suffix('.merged.exr')
den = out.with_suffix('.denoised.exr')
inputs = [str(Path(i).resolve()) for i in a.inputs]
import numpy as np
import OpenImageIO as oiio


def read_parts(path):
    """Toutes les parties d'un EXR multicouche Blender : {canal: tableau}, plus la spec de la 1re partie."""
    inp = oiio.ImageInput.open(path)
    first, chans, n = None, {}, 0
    while inp.seek_subimage(n, 0):
        spec = inp.spec()
        first = first or oiio.ImageSpec(spec)
        px = inp.read_image(0, 0, 0, spec.nchannels, 'float')
        for k, name in enumerate(spec.channelnames):
            chans[name] = px[:, :, k]
        n += 1
    inp.close()
    return first, chans


# Moyenne des tranches : chacune a le même nombre d'échantillons (pas d'échantillonnage adaptatif).
spec0, acc = read_parts(inputs[0])
for path in inputs[1:]:
    _, ch = read_parts(path)
    for name in acc:
        acc[name] = acc[name] + ch[name]
names = list(acc)
stack = np.stack([acc[n] / len(inputs) for n in names], axis=-1).astype(np.float32)
spec = oiio.ImageSpec(stack.shape[1], stack.shape[0], len(names), 'float')
spec.channelnames = tuple(names)
for attr in spec0.extra_attribs:
    if attr.name.startswith('openexr:') or attr.name in ('name', 'compression'):
        continue
    if isinstance(attr.value, (int, float, str)):
        spec.attribute(attr.name, attr.value)
spec.attribute('compression', 'zip')
outp = oiio.ImageOutput.create(str(merged))
outp.open(str(merged), spec)
outp.write_image(stack)
outp.close()
print('AVERAGED', len(inputs), 'tranches,', len(names), 'canaux')
bpy.ops.cycles.denoise_animation(input_filepath=str(merged), output_filepath=str(den))

scene = bpy.context.scene
vs = scene.view_settings
vs.view_transform = a.view
if a.view == 'AgX':
    vs.look = a.look
vs.exposure = a.exposure
s = scene.render.image_settings
s.file_format = 'PNG'
s.color_depth = '16'
s.color_mode = 'RGBA' if a.rgba else 'RGB'
img = bpy.data.images.load(str(den))
img.save_render(str(out), scene=scene)
print('MERGED', out)
