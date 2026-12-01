#!/usr/bin/env python3
"""Per-step coupling record of one run: time, coupling iterations and combined residual at
acceptance (the last row of each time in postProcessing/fsiResiduals.dat, which has one row
per coupling iteration). Coupled steps only (t > 2 s).

    python3 coupling_per_step.py CASE | gzip > coupling_per_step_L1.csv.gz
"""
import sys
from pathlib import Path
import numpy as np

d = np.loadtxt(Path(sys.argv[1]) / 'postProcessing/fsiResiduals.dat', skiprows=1)
last = np.r_[d[1:, 0] != d[:-1, 0], True]
d = d[last & (d[:, 0] > 2.0 + 1e-9)]
print('t_s,iterations,residual_at_acceptance')
for t, n, r in d:
    print(f'{t:.9g},{int(n)},{r:.4g}')
