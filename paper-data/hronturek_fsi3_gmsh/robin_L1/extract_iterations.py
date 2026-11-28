#!/usr/bin/env python3
"""Per-step coupling record of the Robin-Neumann run from postProcessing/fsiResiduals.dat: the
accepted (last) iteration of every coupled step.

fsiResiduals.dat columns: Time outerCorrector residual robinPressureResidual robinFluxResidual
robinConvergenceState (residual = r1; state 1 = all criteria met, 2 = stall acceptance,
0 = not converged). outerCorrector of the last line = coupling iterations of the step
(= residual1 lines in the log minus one).

Usage: python3 extract_iterations.py fsiResiduals.dat > iterations_per_step.csv
"""
import sys

last = {}
with open(sys.argv[1]) as f:
    for line in f:
        if line.startswith("Time"):
            continue
        p = line.split()
        last[p[0]] = p
print("t_s,iterations,r1,robin_pressure_residual,robin_flux_residual,robin_convergence_state")
for t in sorted(last, key=float):
    p = last[t]
    print(f"{float(t):.4f},{p[1]},{float(p[2]):.4e},{float(p[3]):.4e},{float(p[4]):.4e},{p[5]}")
