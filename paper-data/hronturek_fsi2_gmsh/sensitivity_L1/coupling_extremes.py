#!/usr/bin/env python3
"""Coupling iterations per step of the FSI2 L1 sensitivity runs, by phase of the run and by the
position of the flag in its stroke (|u_y - mean| / amplitude at the accepted step).

Per-step record: the last row of every time in postProcessing/fsiResiduals.dat (one row per
coupling iteration). A restarted run keeps its earlier file as fsiResiduals.dat.upto_<time>; those
are read first, in time order, so a step repeated after the restart takes its latest value (the
rule of ht_coupled_analysis.py). Coupled steps only (t > 2 s).

    python3 coupling_extremes.py NAME=CASE:NOUTER:TOL ... > coupling.csv
"""
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ht_coupled_analysis as A  # noqa: E402  (copied unchanged)

PHASES = (("coupled_to_12", 2.0, 12.0), ("coupled_to_end", 2.0, 16.0), ("growth", 2.0, 7.5), ("saturated_to_12", 7.5, 12.0),
          ("window_to_12", 9.04, 11.64), ("12-16", 12.0, 16.0))
BINS = (("near_mean_lt0.2", 0.0, 0.2), ("mid_0.2-0.8", 0.2, 0.8), ("extreme_gt0.8", 0.8, 1.01),
        ("extreme_gt0.95", 0.95, 1.01))


def steps(case: Path):
    pp = case / "postProcessing"
    files = sorted(pp.glob("fsiResiduals.dat.upto_*"), key=lambda f: float(f.name.split("upto_")[1]))
    last = {}
    for f in files + [pp / "fsiResiduals.dat"]:
        for line in f.read_text().splitlines()[1:]:
            p = line.split()
            if len(p) >= 3:
                last[float(p[0])] = (int(p[1]), float(p[2]))
    t = np.array(sorted(k for k in last if k > 2.0 + 1e-9))
    return t, np.array([last[k][0] for k in t]), np.array([last[k][1] for k in t])


print("run,subset,t0,t1,steps,iter_mean,iter_median,iter_p95,iter_max,steps_at_limit,"
      "accepted_above_tol,residual_accept_median,residual_accept_max")
for spec in sys.argv[1:]:
    name, _, rest = spec.partition("=")
    path, nouter, tol = rest.split(":")
    nouter, tol = int(nouter), float(tol)
    t, it, r = steps(Path(path))
    h = A.history(Path(path))
    uy = np.interp(t, h["t"], h["uy"])

    def row(label, t0, t1, m):
        if not m.any():
            return
        print(f"{name},{label},{t0},{t1},{m.sum()},{it[m].mean():.3f},{np.median(it[m]):.0f},"
              f"{np.percentile(it[m], 95):.0f},{it[m].max()},{(it[m] >= nouter).sum()},"
              f"{(r[m] > tol).sum()},{np.median(r[m]):.3g},{r[m].max():.3g}")

    for lab, t0, t1 in PHASES:
        row(lab, t0, t1, (t > t0 + 1e-9) & (t <= t1 + 1e-9))
    # stroke position in the saturated phase to t = 12 s, against the mean and amplitude of
    # u_y over that phase
    sat = (t > 7.5) & (t <= 12.0 + 1e-9)
    k = (h["t"] > 7.5) & (h["t"] <= 12.0 + 1e-9)
    mid = 0.5 * (h["uy"][k].max() + h["uy"][k].min())
    amp = 0.5 * (h["uy"][k].max() - h["uy"][k].min())
    pos = np.abs(uy - mid) / amp
    for lab, a, b in BINS:
        row("saturated_to_12_" + lab, 7.5, 12.0, sat & (pos >= a) & (pos < b))
