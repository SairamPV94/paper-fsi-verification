#!/usr/bin/env python3
"""Coupling statistics per level of the runs to t = 16 s (copy of ../../scripts/coupling_stats.py with the phases extended to 16 s and the window taken as the common interval 13.19-15.78 s, the L3 QoI window) from postProcessing/fsiResiduals.dat (one row per coupling
iteration: time, iteration, combined residual; the last row of a step is its acceptance) and the tip history: iterations per step by phase of the run,
steps at the iteration limit, their times, residuals at acceptance and the flag state.

    python3 coupling_stats.py g1=PATH g2=PATH g3=PATH [--limits-csv out.csv]
"""
import argparse, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))  # ht_coupled_analysis.py
import ht_coupled_analysis as A

ap = argparse.ArgumentParser()
ap.add_argument('cases', nargs='+')
ap.add_argument('--n-outer', type=int, default=50)
ap.add_argument('--tol', type=float, default=1e-6)
ap.add_argument('--limits-csv', type=Path)
a = ap.parse_args()
rows_out = []
print('level,phase,t0,t1,steps,iter_mean,iter_p95,iter_max,steps_at_limit,accepted_above_tol,r_accept_median,r_accept_max')
for spec in a.cases:
    name, _, p = spec.partition('=')
    d = np.loadtxt(Path(p) / 'postProcessing/fsiResiduals.dat', skiprows=1)
    # one row per coupling iteration: keep the last row of each time step
    last = np.r_[d[1:, 0] != d[:-1, 0], True]
    d = d[last]
    t, it, r = d[:, 0], d[:, 1], d[:, 2]
    h = A.history(Path(p))
    for lab, t0, t1 in (('coupled', 2.0, 16.0), ('growth', 2.0, 7.5), ('saturated', 7.5, 16.0),
                        ('window', 13.19, 15.78), ('2-4', 2, 4), ('4-6', 4, 6), ('6-8', 6, 8), ('8-10', 8, 10), ('10-12', 10, 12), ('12-14', 12, 14), ('14-16', 14, 16)):
        m = (t > t0 + 1e-9) & (t <= t1 + 1e-9)
        if not m.any():
            continue
        print(f'{name},{lab},{t0},{t1},{m.sum()},{it[m].mean():.3f},{np.percentile(it[m],95):.0f},{it[m].max():.0f},'
              f'{(it[m] >= a.n_outer).sum()},{(r[m] > a.tol).sum()},{np.median(r[m]):.3g},{r[m].max():.3g}')
    lim = it >= a.n_outer
    uy = np.interp(t[lim], h['t'], h['uy'])
    vy = np.interp(t[lim], h['t'][1:], np.diff(h['uy']) / np.diff(h['t']))
    for ti, ri, u, v in zip(t[lim], r[lim], uy, vy):
        rows_out.append((name, ti, ri, u, v))
    if lim.any():
        amp = 0.0827
        frac_ext = np.mean(np.abs(uy) > 0.8 * amp)
        print(f'# {name}: {lim.sum()} steps at limit, first {t[lim].min():.4f} s, residual at acceptance '
              f'median {np.median(r[lim]):.3g} max {r[lim].max():.3g}; above tol: {(r[lim]>a.tol).sum()}; '
              f'fraction with |u_y| > 0.8 amplitude: {frac_ext:.2f}; with |u_y| < 0.2 amplitude: {np.mean(np.abs(uy) < 0.2*amp):.2f}')
if a.limits_csv:
    with a.limits_csv.open('w') as fh:
        fh.write('level,t,residual_at_acceptance,uy_m,vy_m_per_s\n')
        for row in rows_out:
            fh.write('%s,%.9f,%.4g,%.6g,%.6g\n' % row)
