#!/usr/bin/env python3
"""Window sensitivity of the FSI2 QoIs and of the level-to-level changes.

Uses the per-period definition of ht_coupled_analysis.py (periods between upward
u_y crossings of the mean, (max+min)/2 and (max-min)/2 per period, averaged).
All windows of at least --min-periods full periods that start at or after
--t-start and end by --t-end (default 12 s) are evaluated on every level (same period indices,
the levels being in phase to within 0.02 s), and the successive changes and
observed orders (r = 1.415) are tabulated.

    python3 window_sensitivity.py g1=PATH g2=PATH g3=PATH > window_sensitivity.csv
"""
import argparse, math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))  # ht_coupled_analysis.py, copied unchanged
import ht_coupled_analysis as A

Q = [('ux_midrange', 1e3), ('ux_amplitude', 1e3), ('uy_midrange', 1e3), ('uy_amplitude', 1e3),
     ('frequency', 1), ('drag_midrange', 1), ('drag_amplitude', 1), ('lift_midrange', 1), ('lift_amplitude', 1)]
R = 1.415

ap = argparse.ArgumentParser()
ap.add_argument('cases', nargs=3)
ap.add_argument('--t-start', type=float, default=9.0)
ap.add_argument('--t-end', type=float, default=12.0)
ap.add_argument('--min-periods', type=int, default=3)
a = ap.parse_args()
H, C = [], []
for spec in a.cases:
    _, _, p = spec.partition('=')
    h = A.history(Path(p))
    m = h['t'] >= 5.0
    cr = A.crossings(h['t'][m], h['uy'][m])
    cr = cr[(cr >= a.t_start - 0.05) & (cr <= a.t_end)]
    H.append(h); C.append(cr)
n = min(len(c) for c in C)
print('n_periods,start_L3,end_L3,quantity,L1,L2,L3,d12_pct,d23_pct,p')
for i in range(n):
    for j in range(i + a.min_periods, n):
        vals = [A.window_values(h, c[i:j + 1]) for h, c in zip(H, C)]
        for q, s in Q:
            f = [v[q] * s for v in vals]
            d12, d23 = f[1] - f[0], f[2] - f[1]
            p = ''
            if d12 * d23 > 0 and abs(d23) < abs(d12):
                p = f'{math.log(d12 / d23) / math.log(R):.2f}'
            print(f'{j-i},{C[2][i]:.3f},{C[2][j]:.3f},{q},{f[0]:.5f},{f[1]:.5f},{f[2]:.5f},'
                  f'{100*d12/abs(f[0]):.3f},{100*d23/abs(f[1]):.3f},{p}')
