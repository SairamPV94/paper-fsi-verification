#!/bin/bash
# Log audit of the FSI2 Gmsh runs, as run read-only on UCD Sonic (30 Nov 2026).
# Usage: audit_logs.sh CASE_DIR   (each case has a single log.solids4Foam: no restarts)
c=${1:?case directory}
echo "== $c"
ls "$c"/log.solids4Foam* ; cat "$c"/run_provenance.txt          # one segment per run?
grep -a -c DIVERGED "$c"/log.solids4Foam                          # PETSc SNES/KSP failures
grep -a "Nonlinear solve" "$c"/log.solids4Foam | sed -E 's/iterations [0-9]+//' | sort | uniq -c
grep -a -E -i "warning|error|fatal|nan |not converged|unconverged|line search|maximum number|limit" \
    "$c"/log.solids4Foam | sed -E 's/[0-9.eE+-]+/N/g' | sort | uniq -c | sort -rn | head -20
grep -a "FSI coupling did not converge" "$c"/log.solids4Foam | wc -l
grep -a -A3 "Time::operator" "$c"/log.solids4Foam | grep -a Increased  # time-name precision notes
tail -30 "$c"/log.solids4Foam | grep -a -E "^Time|^End|Execution"
# reduced log for the r1/r2-at-acceptance and Courant statistics (copied to the Mac):
# grep -a -E '^Time = |^FSI relative residual1|^FSI residual2|^FSI combined|^Courant Number|FSI coupling did not|^ExecutionTime|Nonlinear solve|FOAM Warning' log.solids4Foam | gzip
