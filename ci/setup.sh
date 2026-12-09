#!/usr/bin/env bash
# Blender 5.2.2 (Linux) et ressources CC0 : ambientCG Cardboard002, Poly Haven studio_small_08.
set -euo pipefail
C="$HOME/cache"
mkdir -p "$C"
sudo apt-get update -qq
sudo apt-get install -y -qq libegl1 libgl1 libxkbcommon0 libxi6 libxrender1 libxxf86vm1 libsm6 libice6 libxfixes3 libxext6 libx11-6 unzip > /dev/null
if [ ! -x "$C/blender/blender" ]; then
  curl -sSL -o /tmp/blender.tar.xz https://download.blender.org/release/Blender5.2/blender-5.2.2-linux-x64.tar.xz
  mkdir -p "$C/blender"
  tar -xJf /tmp/blender.tar.xz -C "$C/blender" --strip-components=1
  rm /tmp/blender.tar.xz
fi
A="$C/assets"
if [ ! -f "$A/acg/Cardboard002/Cardboard002_2K-JPG_Color.jpg" ]; then
  mkdir -p "$A/acg/Cardboard002"
  curl -sSL -o /tmp/cb.zip "https://ambientcg.com/get?file=Cardboard002_2K-JPG.zip"
  unzip -oq /tmp/cb.zip -d "$A/acg/Cardboard002"
  rm /tmp/cb.zip
fi
if [ ! -f "$A/studio_small_08_2k.exr" ]; then
  curl -sSL -o "$A/studio_small_08_2k.exr" https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/2k/studio_small_08_2k.exr
fi
"$C/blender/blender" --version | head -1
# Herbe, sol et bois du héros (Poly Haven, CC0), versionnés dans assets/ph.
mkdir -p "$A/ph"
cp -Rn "$GITHUB_WORKSPACE/assets/ph/." "$A/ph/" 2>/dev/null || true
# Atelier du héros : modèles, matières et HDRI scannés (Poly Haven, CC0) et vue de Manhattan
# (Pexels n° 27100687, licence Pexels), téléchargés à la source plutôt que versionnés ici.
if [ ! -f "$A/vue/nyc_27100687.jpg" ]; then
  python3 -I "$GITHUB_WORKSPACE/ci/dl_assets.py" "$A"
  mkdir -p "$A/vue"
  curl -sSL -o "$A/vue/nyc_27100687.jpg" "https://images.pexels.com/photos/27100687/pexels-photo-27100687.jpeg"
fi
ls "$A/ph_models" | wc -l
