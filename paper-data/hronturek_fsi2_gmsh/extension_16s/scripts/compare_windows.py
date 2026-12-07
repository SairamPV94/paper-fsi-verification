#!/usr/bin/env python3
"""QoIs, level-to-level changes and observed orders over the window before t = 12 s (the
original runs, window_12s/g123.csv) and the window before t = 16 s (g123.csv).

    python3 compare_windows.py window_12s/g123.csv g123.csv > window_comparison.csv
"""
import csv
import math
import sys

R = (387219 / 96712) ** 0.25
Q = (("ux_midrange", 1e3), ("ux_amplitude", 1e3), ("uy_midrange", 1e3), ("uy_amplitude", 1e3),
     ("frequency", 1.0), ("drag_midrange", 1.0), ("drag_amplitude", 1.0), ("lift_amplitude", 1.0),
     ("drag_amplitude_smoothed", 1.0), ("lift_amplitude_smoothed", 1.0))
a, b = (list(csv.DictReader(open(f))) for f in sys.argv[1:3])
w = csv.writer(sys.stdout)
w.writerow(["qoi"] + [f"{l}_t{t}" for t in (12, 16) for l in ("L1", "L2", "L3")]
           + [f"change_16_vs_12_{l}_pct" for l in ("L1", "L2", "L3")]
           + ["d23_t12_pct", "d23_t16_pct", "p_t12", "p_t16"])


def order(f):
    d12, d23 = f[1] - f[0], f[2] - f[1]
    return f"{math.log(d12 / d23) / math.log(R):.2f}" if d12 * d23 > 0 and abs(d23) < abs(d12) else ""


for q, s in Q:
    fa = [float(r[q]) * s for r in a]
    fb = [float(r[q]) * s for r in b]
    w.writerow([q] + [f"{v:.6g}" for v in fa + fb]
               + [f"{100 * (y - x) / abs(x):+.3f}" for x, y in zip(fa, fb)]
               + [f"{100 * (fa[2] - fa[1]) / abs(fa[1]):+.3f}", f"{100 * (fb[2] - fb[1]) / abs(fb[1]):+.3f}",
                  order(fa), order(fb)])
