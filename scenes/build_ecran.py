"""Tableau de bord de l'écran : injecte le logotype dans tableau.tpl.html, puis capture en 4K.

  python3 build_ecran.py   ->  ecran/tableau.html, tex/ecran.png (3840 × 2577)
"""
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
svg = (ROOT / 'brand/logo/resolvfy-logo-blanc.svg').read_text()
svg = svg.replace('<svg ', '<svg height="25" ', 1)
html = (HERE / 'ecran/tableau.tpl.html').read_text().replace('%%LOGO%%', svg)
(HERE / 'ecran/tableau.html').write_text(html)
chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
subprocess.run([chrome, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
                '--force-device-scale-factor=2.577181', '--window-size=1490,1000', '--virtual-time-budget=3000',
                f'--screenshot={HERE / "tex/ecran.png"}', f'file://{HERE / "ecran/tableau.html"}'],
               check=True, capture_output=True)
print('ok')
