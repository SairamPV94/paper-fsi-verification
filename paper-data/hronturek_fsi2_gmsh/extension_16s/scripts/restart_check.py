#!/usr/bin/env python3
"""Restart exactness: compare a restarted copy (postProcessing/<T0>/...) with the uninterrupted
run (postProcessing/0/...) over their common steps. Prints, per history and column, the first step
with a difference, and the largest absolute and relative (to the column's range) differences over
the first 1, 5, 20, 100 steps and the whole overlap; then the coupling iterations per step.

    python3 restart_check.py RESTART_CASE ORIGINAL_CASE T0 [T1]
"""
import sys
from pathlib import Path
import numpy as np


def rows(p):
    out = []
    for line in Path(p).read_text().splitlines():
        line = line.replace("(", " ").replace(")", " ")
        if not line.strip() or line.lstrip()[0] in "#T":
            continue
        try:
            out.append([float(v) for v in line.split()])
        except ValueError:
            pass
    n = min(len(r) for r in out)
    return np.array([r[:n] for r in out])


rc, oc, t0 = Path(sys.argv[1]) / "postProcessing", Path(sys.argv[2]) / "postProcessing", sys.argv[3]
t1 = float(sys.argv[4]) if len(sys.argv) > 4 else 1e30
files = {"disp": ("0/solidPointDisplacement_pointDisp.dat", ["ux", "uy"], [1, 2]),
         "forces": ("fluid/forces/0/force.dat", ["Fx", "Fy"], [1, 2]),
         "forcesPlate": ("fluid/forcesPlate/0/force.dat", ["Fx", "Fy"], [1, 2])}
print("history,column,steps,first_diff_step,t_first_diff,"
      "maxrel_1,maxrel_5,maxrel_20,maxrel_100,maxrel_all,maxabs_all,range")
for k, (f, names, cols) in files.items():
    a = rows(rc / f.replace("0/", t0 + "/", 1) if f.startswith("0/") else rc / f.replace("/0/", f"/{t0}/"))
    b = rows(oc / f)
    ta, tb = np.round(a[:, 0], 6), np.round(b[:, 0], 6)
    t = np.intersect1d(ta, tb)
    t = t[t <= t1]
    ia, ib = np.searchsorted(ta, t), np.searchsorted(tb, t)
    for name, c in zip(names, cols):
        x, y = a[ia, c], b[ib, c]
        rng = np.ptp(b[(tb > float(t0) - 1.0) & (tb <= float(t0)), c])
        d = np.abs(x - y)
        nz = np.nonzero(d)[0]
        fd = int(nz[0]) + 1 if len(nz) else 0
        m = [d[:n].max() / rng for n in (1, 5, 20, 100)] + [d.max() / rng]
        print(f"{k},{name},{len(t)},{fd},{t[nz[0]] if len(nz) else ''},"
              + ",".join(f"{v:.3e}" for v in m) + f",{d.max():.3e},{rng:.4e}")


def iters(p, t0f, t1f):
    it = {}
    for line in Path(p).read_text().splitlines()[1:]:
        s = line.split()
        tt = round(float(s[0]), 6)
        if t0f < tt <= t1f:
            it[tt] = int(s[1])
    return it


ia = iters(rc / "fsiResiduals.dat", float(t0), t1)
ib = iters(oc / "fsiResiduals.dat", float(t0), t1)
common = sorted(set(ia) & set(ib))
same = [ia[t] == ib[t] for t in common]
print(f"# coupling iterations: {len(common)} common steps; identical count in {sum(same)}; "
      f"first 10 restart/original: {[ia[t] for t in common[:10]]} / {[ib[t] for t in common[:10]]}; "
      f"total {sum(ia[t] for t in common)} / {sum(ib[t] for t in common)}")
