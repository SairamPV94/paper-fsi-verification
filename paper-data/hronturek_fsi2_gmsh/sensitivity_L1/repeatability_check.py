#!/usr/bin/env python3
"""Compare g1_long16 with the baseline L1 run (job 1191707) over t <= 12 s: tip displacement,
forces and the per-iteration coupling record (fsiResiduals.dat), row by row.

    python3 repeatability_check.py LONG16_CASE BASELINE_CASE
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ht_coupled_analysis as A  # noqa: E402

a, b = Path(sys.argv[1]) / "postProcessing", Path(sys.argv[2]) / "postProcessing"
for f in ("0/solidPointDisplacement_pointDisp.dat", "fluid/forces/0/force.dat",
          "fluid/forcesPlate/0/force.dat"):
    x, y = A.rows(a / f), A.rows(b / f)
    x = x[x[:, 0] <= 12 + 1e-9]
    same = x.shape == y.shape and np.array_equal(x, y)
    print(f"{f}: rows {len(x)} / {len(y)}, identical: {same}")
rx = [l for l in (a / "fsiResiduals.dat").read_text().splitlines()[1:] if float(l.split()[0]) <= 12 + 1e-9]
ry = (b / "fsiResiduals.dat").read_text().splitlines()[1:]
print(f"fsiResiduals.dat: rows {len(rx)} / {len(ry)}, identical: {rx == ry}")
