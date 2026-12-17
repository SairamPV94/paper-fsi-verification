#!/usr/bin/env python3
"""Per-period statistics of the FSI2 runs from t = 5 s to the end (periodicity check).

Periods are delimited by upward crossings of the u_y mean (crossings() of
ht_coupled_analysis.py, applied to t >= 5 s); per period: duration and
(max+min)/2 and (max-min)/2 of u_y, u_x (mm), drag and lift (N/m, cylinder + flag).

    python3 per_period.py L1=PATH L2=PATH L3=PATH > per_period.csv
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))  # ht_coupled_analysis.py, copied unchanged
import ht_coupled_analysis as A

print('level,t_start_s,period_s,uy_mid_mm,uy_amp_mm,ux_mid_mm,ux_amp_mm,drag_mid,drag_amp,lift_mid,lift_amp')
for spec in sys.argv[1:]:
    name, _, p = spec.partition('=')
    h = A.history(Path(p))
    m = h['t'] >= 5.0
    cr = A.crossings(h['t'][m], h['uy'][m])
    for a, b in zip(cr[:-1], cr[1:]):
        out = [a, b - a]
        for q, s in (('uy', 1e3), ('ux', 1e3), ('drag', 1), ('lift', 1)):
            t = h['t'] if q in ('ux', 'uy') else h['tf']
            k = (t >= a) & (t <= b)
            y = h[q][k] * s
            out += [0.5 * (y.max() + y.min()), 0.5 * (y.max() - y.min())]
        print(name + ',' + ','.join(f'{v:.6f}' for v in out))
