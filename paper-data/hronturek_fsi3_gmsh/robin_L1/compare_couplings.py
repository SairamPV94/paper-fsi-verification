#!/usr/bin/env python3
"""QoIs of the level-1 Robin-Neumann run against the IQN-ILS baseline, relative changes (to the
magnitude of the baseline, as in the paper tables) next to the tolerance-1e-7 and L1->L2 changes.

Usage: python3 compare_couplings.py g1_robin.csv ../g123.csv ../sensitivity_L1/changes.csv \
           > qoi_comparison.csv   (standard library only)
"""
import csv
import sys

QOIS = [
    ("ux_midrange", "u_x (max+min)/2", "m"),
    ("ux_amplitude", "u_x amplitude", "m"),
    ("uy_amplitude", "u_y amplitude", "m"),
    ("frequency", "frequency", "Hz"),
    ("drag_midrange", "drag (max+min)/2", "N/m"),
    ("drag_amplitude", "drag amplitude", "N/m"),
    ("lift_amplitude", "lift amplitude", "N/m"),
    ("lift_midrange", "lift (max+min)/2", "N/m"),
]


def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


runs = {r["name"]: r for r in rows(sys.argv[1])}
lev = rows(sys.argv[2])
tol = {r["qoi"]: r["change_tol_pct"] for r in rows(sys.argv[3])}
base, rob, l1, l2 = runs["g1"], runs["g1_robin"], lev[0], lev[1]
w = csv.writer(sys.stdout, lineterminator="\n")
w.writerow(["qoi", "unit", "iqnils_L1", "robin_neumann_L1", "change_pct", "change_abs",
            "change_tol1e-7_pct", "change_L1_L2_pct"])
for key, name, unit in QOIS:
    b, r, v2 = float(base[key]), float(rob[key]), float(l2[key])
    if abs(b - float(l1[key])) > 1e-12 * abs(b):
        sys.exit(f"baseline {key} differs from the L1 row of {sys.argv[2]}")
    w.writerow([name, unit, f"{b:.9g}", f"{r:.9g}", f"{100*(r-b)/abs(b):+.4f}", f"{r-b:+.3e}",
                tol.get(name, ""), f"{100*(v2-b)/abs(b):+.3f}"])
