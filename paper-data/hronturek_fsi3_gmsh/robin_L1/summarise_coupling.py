#!/usr/bin/env python3
"""Coupling statistics of the Robin-Neumann run from iterations_per_step.csv.

Usage: python3 summarise_coupling.py iterations_per_step.csv   (standard library only)
"""
import csv
import statistics
import sys

with open(sys.argv[1], newline="") as f:
    rows = list(csv.DictReader(f))
win = (4.926, 5.840)  # QoI window of both runs (g1_robin.json)


def stats(sel):
    n = [int(r["iterations"]) for r in sel]
    return f"{len(n)} steps, mean {sum(n)/len(n):.4f}, max {max(n)}"


cp = [r for r in rows if 2 < float(r["t_s"]) <= 6.0000001]
print("t = 2-6 s:", stats(cp))
print("QoI window:", stats([r for r in cp if win[0] <= float(r["t_s"]) <= win[1]]))
print("t = 2-2.5 s:", stats([r for r in cp if float(r["t_s"]) <= 2.5000001]))
print("t = 3-6 s:", stats([r for r in cp if float(r["t_s"]) > 3.0000001]))
print("t = 2-6.2 s:", stats(rows))
r1 = [float(r["r1"]) for r in cp]
print(f"r1 at acceptance (t = 2-6 s): median {statistics.median(r1):.3e}, max {max(r1):.5e}")
print("max Robin pressure residual at acceptance:",
      f"{max(float(r['robin_pressure_residual']) for r in rows):.5e}")
print("max Robin flux residual at acceptance:",
      f"{max(float(r['robin_flux_residual']) for r in rows):.3e}")
states = {}
for r in rows:
    states[r["robin_convergence_state"]] = states.get(r["robin_convergence_state"], 0) + 1
print("robinConvergenceState counts:", dict(sorted(states.items())))
