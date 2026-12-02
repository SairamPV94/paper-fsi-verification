# mokLidDrivenCavity: sensitivity to the PIMPLE outer-corrector limit (Section sec:mok)

The tutorial relaxes the non-final PIMPLE outer correctors (p 0.3, U 0.7) and
repeats them, up to `nOuterCorrectors 30`, until `residualControl` (initial
residuals p 1e-4, U 1e-6) is met. A fluid solve that reaches the limit is
accepted without meeting it. This package measures the effect of the limit
on three members of the tutorial verification study (group-B definition,
high-order solid with 8 cells through the thickness, IQN-ILS, tolerance 1e-5,
the tutorial's either-measure coupling test, 2 MPI ranks, t = 0-70 s):

| member | mesh | Δt (s) |
|---|---|---|
| mesh64 | 64² | 0.05 |
| mesh96 | 96² | 0.025 |
| dt0.1 | 64² | 0.1 |

Variants (`system/fluid/fvSolution.relaxed`, patched by
`scripts/patch_fvsolution.py`; diffs in `settings/`):

| variant | nOuterCorrectors | residualControl p / U | p, U linear tolerance |
|---|---|---|---|
| base30 | 30 (tutorial) | 1e-4 / 1e-6 | 1e-9 |
| it100 | 100 | 1e-4 / 1e-6 | 1e-9 |
| tight100 | 100 | 1e-5 / 1e-7 | 1e-10 |

Build: solids4foam development `3eefd2bb8` (PR #793 merged), OpenFOAM-v2512,
macOS (Mac Studio, arm64), isolated user build; run 2 Dec 2026 with
`scripts/laneA.sh` and `scripts/laneB.sh` (two members at a time, 2 ranks
each). Run records (host, commit, rc) are in `settings/run_logs.txt`.

## Files

- `outer_iterations/<variant>_<study>_<member>.csv`: per time step, from
  `scripts/parse_log.py` on `log.solids4Foam`: coupling iterations, number of
  fluid solves and of those that reached the limit, the largest number of
  outer correctors, those of the last (accepted) fluid solve, whether it met
  `residualControl` (`last_met`), and the residuals that `pimpleControl`
  checks (initial residuals of the last non-final corrector; U is the larger
  of Ux and Uy) and those of the final corrector.
- `histories/<variant>-<member>.csv`: membrane-midpoint u_y (m) and vertical
  interface force F_y (N) per time step.
- `summary.csv`: per member and variant, the peak, trough and mean of u_y and
  F_y over t = 20-70 s (computed by the tutorial driver's `periodic_stats`,
  lid period 5 s) and the outer-iteration statistics.
- `differences.csv`: it100 and tight100 against base30: relative changes of
  the statistics (%), and the largest history differences after t = 20 s and
  over the whole run.
- `scripts/compare.py OUT_DIR` writes `summary.csv`, `differences.csv` and
  `histories/` from the run directories; it imports the tutorial driver
  `mok_lid_driven_cavity_verification.py` of the build.

## Results

The last (accepted) fluid solve of a time step reaches the limit of 30, and
is accepted without confirmed convergence (`pimpleControl` does not check the
residuals at the last permitted corrector), in 3.6% (mesh64), 27% (mesh96)
and 0.1% (dt0.1) of the steps, with pre-final U residuals (corrector 29) up
to 8.6e-6 and 8.2e-6 (8.6 and 8.2 times the tolerance); overall
about one fluid solve per step reaches the limit on the 64² and 96² meshes.
With a limit of 100 no fluid solve reaches it (at most 43, 45 and 74 outer
correctors for it100, 53, 55 and 91 for tight100).

| member | variant | peak (m) | trough (m) | mean (m) | max \|Δu_y\| (m) |
|---|---|---|---|---|---|
| mesh64 | base30 | 0.286836 | 0.201907 | 0.243539 | - |
| mesh64 | it100 | 0.286838 | 0.201907 | 0.243540 | 1.4e-5 |
| mesh64 | tight100 | 0.286835 | 0.201906 | 0.243537 | 2.0e-5 |
| mesh96 | base30 | 0.285970 | 0.204119 | 0.244300 | - |
| mesh96 | it100 | 0.285975 | 0.204120 | 0.244301 | 2.0e-5 |
| mesh96 | tight100 | 0.285976 | 0.204123 | 0.244303 | 2.2e-5 |
| dt0.1 | base30 | 0.286861 | 0.202414 | 0.243781 | - |
| dt0.1 | it100 | 0.286859 | 0.202414 | 0.243780 | 8e-6 |
| dt0.1 | tight100 | 0.286860 | 0.202414 | 0.243779 | 8e-6 |

The peak, trough and mean change by at most 0.002% and the midpoint history
by at most 2.2e-5 m (0.008% of the peak), against changes of 0.42-1.61% of
the peak between mesh levels: the iteration error left by the limit of 30 is
negligible for the midpoint displacement. The periodic peak and trough of
F_y change by up to 0.25% and 0.43% (mesh96), against 2.5% and 1.5% between
64² and 96². On 96² the instantaneous F_y fluctuates from step to step by up
to 1.3e-3 N (7% of its peak); it100 and tight100 differ from each other in
this fluctuation (up to 1.1e-3 N) about as much as from base30 (1.4e-3 N),
so it is not an iteration error of the 30 limit.

The base30 midpoint statistics reproduce the values recorded for PR #793
(solids4foam `543e97a73` with the same fvSolution, UCD Sonic, v2512) to the
five digits recorded: 64² 0.28684 / 0.20191 / 0.24354, 96² 0.28597 / 0.20412
/ 0.24430. The recorded 96² logs show the accepted fluid solve missing the U
criterion in 28% of the steps, by up to 8 times, as here.
