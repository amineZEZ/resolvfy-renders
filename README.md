# Rendus Resolvfy

Scènes Blender (Cycles) des visuels du site, rendues sur GitHub Actions :
chaque serveur calcule une tranche d'échantillons (`--offset`), puis le job
`merge` fait la moyenne des EXR, débruite (OpenImageDenoise) et sort un PNG 16 bits.

```bash
gh workflow run render -f scene=sq_detect -f samples=512 -f chunks=4 -f view="Khronos PBR Neutral" -f exposure=0.3
```

Ressources : textures ambientCG (CC0), HDRI Poly Haven (CC0), Blender 5.2.2.
