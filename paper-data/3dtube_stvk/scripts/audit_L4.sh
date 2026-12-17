#!/bin/bash
# Audit of the L4 run (job 1208326): segments, end, solver-log messages and the
# relative residual r1 at acceptance. Run in the case directory (read-only).
set -u
echo "== segments";     grep -E "segment (start|end)|starting from|SIGUSR1" log.environment
ls log.solids4Foam.seg* postProcessing/fsiResiduals.dat.seg* 2>/dev/null || echo "no .segN files"
ls -d postProcessing/*/ postProcessing/verificationAxisPressure/fluid/*/
echo "== end";          grep -c "^Time = [0-9.e+-]*$" log.solids4Foam; tail -8 log.solids4Foam
echo "== messages";     grep -E "FOAM FATAL|FOAM aborting|FOAM Warning|not converge" log.solids4Foam | sort | uniq -c
grep -c "passed by residual2 only" log.solids4Foam
echo "== r1 at acceptance (tolerance 1e-6): steps, steps above, largest"
awk '/^Time = [0-9.e+-]+$/{if (t != "") print t, r1; t = $3}
     /FSI relative residual1 norm/{r1 = $NF} END{print t, r1}' log.solids4Foam |
    awk '{n++} $2 > 1e-6 {m++} $2 > mx {mx = $2} END{print n, m + 0, mx}'
