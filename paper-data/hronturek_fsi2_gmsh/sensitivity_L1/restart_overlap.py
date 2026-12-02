#!/usr/bin/env python3
"""Effect of the restart of g1_tol1e-7 at t = 11.5 s: largest differences between the restarted
segment (postProcessing/*/11.5) and the first run (postProcessing/*/0, which ran to 11.7148 s)
over their common steps, next to the differences between the first run and the baseline
(tolerance 1e-6) over the same steps.

    python3 restart_overlap.py TOL_CASE BASELINE_CASE > restart_overlap.csv
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ht_coupled_analysis as A  # noqa: E402

tol, base = Path(sys.argv[1]) / "postProcessing", Path(sys.argv[2]) / "postProcessing"


def ld(p):
    return A.unique_time(A.rows(p))


def maxdiff(x, y, cols, scale, t0=11.5, t1=11.7144):
    tx, ty = np.round(x[:, 0], 7), np.round(y[:, 0], 7)
    t = np.intersect1d(tx, ty)
    t = t[(t > t0) & (t <= t1)]
    ix, iy = np.searchsorted(tx, t), np.searchsorted(ty, t)
    return len(t), [float(np.abs(x[ix, c] - y[iy, c]).max() * scale) for c in cols]


d0 = ld(tol / "0/solidPointDisplacement_pointDisp.dat")
d1 = ld(tol / "11.5/solidPointDisplacement_pointDisp.dat")
db = ld(base / "0/solidPointDisplacement_pointDisp.dat")
f0 = ld(tol / "fluid/forces/0/force.dat")
f1 = ld(tol / "fluid/forces/11.5/force.dat")
fb = ld(base / "fluid/forces/0/force.dat")
print("comparison,steps,ux_m,uy_m,drag_N_per_m,lift_N_per_m")
for lab, a, b, fa, fbb in (("restart_vs_first_run", d1, d0, f1, f0),
                           ("first_run_vs_baseline_tol1e-6", d0, db, f0, fb)):
    n, (ux, uy) = maxdiff(a, b, [1, 2], 1.0)
    _, (dr, li) = maxdiff(fa, fbb, [1, 2], 1 / A.DEPTH)
    print(f"{lab},{n},{ux:.3g},{uy:.3g},{dr:.3g},{li:.3g}")
