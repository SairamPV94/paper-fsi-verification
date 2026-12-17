#!/usr/bin/env python3
"""Relative changes (to the magnitude of the baseline, as in the paper tables) of the FSI2 L1
sensitivity runs from the L1 baseline, next to the L1->L2 and L2->L3 changes of ../window_12s/g123.csv.

    python3 compute_changes.py g1_sens.csv long16_t16.csv ../window_12s/g123.csv > changes.csv

g1_sens.csv: ht_coupled_analysis.py on the baseline (row g1), g1_tol1e-7 and g1_dthalf, window
= last five full periods before t = 12 s; long16_t16.csv: the same on g1_long16 with the window
before t = 16 s. Standard library only.
"""
import csv
import sys

QOIS = [
    ("ux_midrange", "u_x (max+min)/2", "m"),
    ("ux_amplitude", "u_x amplitude", "m"),
    ("uy_midrange", "u_y (max+min)/2", "m"),
    ("uy_amplitude", "u_y amplitude", "m"),
    ("frequency", "frequency", "Hz"),
    ("drag_midrange", "drag (max+min)/2", "N/m"),
    ("drag_amplitude", "drag amplitude", "N/m"),
    ("lift_amplitude", "lift amplitude", "N/m"),
    ("lift_amplitude_smoothed", "lift amplitude, 4 ms average", "N/m"),
]


def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


sens = {r["name"]: r for r in rows(sys.argv[1])}
long16 = rows(sys.argv[2])[0]
lev = rows(sys.argv[3])
base, tol, dt = sens["g1"], sens["g1_tol1e-7"], sens["g1_dthalf"]
l1, l2, l3 = lev


def pct(a, b):
    return 100 * (a - b) / abs(b)


w = csv.writer(sys.stdout, lineterminator="\n")
w.writerow(["qoi", "unit", "baseline_L1_t12", "tol1e-7", "change_tol_pct", "dthalf",
            "change_dt_pct", "long16_t16", "change_long_pct", "L2", "change_L1_L2_pct", "L3",
            "change_L2_L3_pct", "ratio_dt_to_L2_L3"])
for key, name, unit in QOIS:
    b = float(base[key])
    if abs(b - float(l1[key])) > 1e-12 * abs(b):
        sys.exit(f"baseline {key} differs from the L1 row of {sys.argv[3]}")
    t, d, g = float(tol[key]), float(dt[key]), float(long16[key])
    v2, v3 = float(l2[key]), float(l3[key])
    c23 = pct(v3, v2)
    w.writerow([name, unit, f"{b:.8g}", f"{t:.8g}", f"{pct(t, b):+.4f}", f"{d:.8g}",
                f"{pct(d, b):+.4f}", f"{g:.8g}", f"{pct(g, b):+.4f}", f"{v2:.8g}",
                f"{pct(v2, b):+.3f}", f"{v3:.8g}", f"{c23:+.3f}", f"{pct(d, b) / c23:+.2f}"])
