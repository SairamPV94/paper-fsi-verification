# Manufactured solution for transient ALE FSI with a finite-strain solid

The case is a 2-D channel flow coupled to a compliant neo-Hookean wall (Section "Manufactured solution for transient ALE FSI with a finite-strain solid", `sec:mms_fsi`, and Appendix C, `app:mms`, of the paper).

- The solution is closed form, and both interface conditions hold exactly, so the interface needs no source term.
- **Time factor (the paper's variant, `sin4`):** r(t) = sin⁴(ωt/2) for the normal motion and r₂(t) = sin⁴(ωt) for the tangential stretch. Both vanish with their first three derivatives at t = 0, so the solution starts from rest with zero velocity and acceleration, and the solvers use their normal start-up from zero fields.
- **Non-rest variant (`--ramp cos`, superseded):** r(t) = (1 − cos ωt)/2 and r₂(t) = sin²ωt. It starts with a non-zero acceleration and is second order in time only with exact earlier-time levels of the solid displacement. Its data are in `nonrest_variant/`.
- **Diagnostic variants:** `flat` (the interface moves only vertically, so the ALE mesh stays orthogonal at the interface; non-rest time factor), `mu10` (ten times the fluid viscosity).

Appendix C of the paper is the authoritative description of the construction.

## Contents

```
derive/   mms_fsi.py          sympy/symengine construction, 12 exactness checks at 40 digits, C++ generation
                              (--ramp sin4: the paper's time factor; --ramp cos: the non-rest variant, default)
          codegen.py          common-subexpression elimination -> mmsFsiExact.H
          check_generated.C   checks of the generated header, independent of the symbolic pipeline
          run_checks.sh       derive + generate + check: run_checks.sh <outdir> <rho_f> <rho_s> <full|flat> [mu_f] [cos|sin4]
          generated_sin4/     the paper's variant (mmsFsiExact.H, reference_values.txt), logs generated_sin4.*.log
          generated/          non-rest variant
          generated_flat/     flat variant (non-rest time factor)
          generated_rho/      non-rest variant with rho_F = 2, rho_S = 3 (density-scaling check only)
          generated_mu10/     non-rest variant with mu_F = 1/10 (diagnostic: stronger viscous traction)
case/     src/                case libraries libmmsFsiSin4, libmmsFsi, libmmsFsiFlat, libmmsFsiMu10:
                                source fvOption, exact boundary conditions, error function object;
                              evalExact.C (exact values at given points)
          makeCase.py         writes a case: coupling, variant, mesh level, time step, options
          orders.py           observed orders from the error files of a set of runs
          timeOrders.py       temporal orders from differences of successive time-step solutions
          foamio.py           minimal field reader
figure/   mms_fsi_case_figure.py   Fig. fig:mms_fsi_case (exact solution; no run data)
study_2026-12/                the runs of the paper (December 2026): scripts, results, README
nonrest_variant/              November 2026 results of the non-rest variant (superseded), with their README
```

## Requirements

- **Derivation:** Python 3 with sympy and symengine (used: Python 3.14.3, sympy 1.14.0, symengine 0.15.0), and a C++17 compiler. Each variant takes about 6 minutes.
- **Cases:** OpenFOAM v2512 and solids4foam built with PETSc. The paper's runs used solids4foam `development` 0fcb7307c (see `study_2026-12/README.md`).

## Running

```bash
# 1. Optional: regenerate and check the exact solution (the generated headers are included)
derive/run_checks.sh generated_sin4 1 1 full 1/100 sin4

# 2. Environment file: loads OpenFOAM and sets WM_PROJECT_USER_DIR to the solids4foam build.
#    The case libraries go to its FOAM_USER_LIBBIN.
export MMS_FSI_ENV=/path/to/env.sh
case/src/Allwmake $MMS_FSI_ENV
(cd case && c++ -O1 -std=c++17 -I ../derive/generated_sin4 src/evalExact.C -o evalExactSin4)

# 3. One run of the paper's final configuration (Aitken, n = 64, dt = 0.005)
cd case
python3 makeCase.py runs/aitken-n64 --coupling aitken --variant sin4 --nx 64 --dt 0.005 --end 0.4 \
    --pimpleExtra "fluxConsistentPatches (outlet);" --nOuter 2 --ddtCorr no --solidSurfGrad \
    --solidSnesAtol 1e-13 --nOuterCorr 1000 --outerTol 1e-6 --fsiExtra "requireAllResidualMeasures yes;"
runs/aitken-n64/Allrun
```

The exact arguments of every run of the paper are listed by `study_2026-12/scripts/series.py list`, and the studies are post-processed by the scripts in `study_2026-12/scripts/` (see its README).

## Main options of `makeCase.py`

| Option | Effect |
|---|---|
| `--coupling` | `qm`, `aitken`, `robin`, `iqnils`. `fluid`: fluid alone with the exact interface motion. `solid`: solid alone with the exact interface traction |
| `--variant` | `sin4` (the paper's), `full` (non-rest), `flat`, `mu10` |
| `--fluidModel` | fluid-only mode: `newtonIcoFluid` (default) or `pimpleFluid` |
| `--outlet` | `neumannU`: exact velocity gradient and exact pressure (default). `dirichletU`: exact velocity and exact pressure |
| `--ddtCorr`, `--nOuter`, `--pimpleExtra`, `--fluidTol` | `pimpleFluid` settings (`--pimpleExtra "fluxConsistentPatches (outlet);"`: flux-consistent outlet) |
| `--solidSurfGrad` | `tractionPatchSurfaceGradient yes` (surface-gradient deformed traction area) |
| `--solidSnesAtol`, `--solidSnesRtol`, `--solidKspRtol` | displacement-solid Newton and Krylov tolerances (paper: `--solidSnesAtol 1e-13`, the round-off floor) |
| `--outerTol`, `--nOuterCorr`, `--fsiExtra` | partitioned coupling tolerance, maximum iterations and extra entries, e.g. `"requireAllResidualMeasures yes;"` |
| `--robinPTol`, `--robinFTol` | Robin–Neumann pressure and flux tolerances |
| `--exactOldTime` | solid displacements at −Δt, −2Δt, −3Δt from the exact solution (needed only by the non-rest variant) |
| `--rcHistory`, `--grad`, `--uCorrected`, `--pCorrected`, `--pOracle` | quasi-monolithic options (companion paper) |
| `--np` | MPI ranks (simple decomposition in x) |

## Error output

`postProcessing/mmsFsiErrors/errors.dat` is written every time step. It holds the volume-weighted L1, L2 and L∞ errors of:

- the fluid U and p (on the current mesh; p not mean-corrected, the outlet fixes the level);
- the solid D and U (on the initial mesh);
- the interface displacement and the traction applied to the solid (face-area weighted on the initial solid interface);
- the fluid interface pressure.

## Figure of the case

```bash
cd case
python3 ../figure/mms_fsi_case_figure.py ./evalExactSin4 mms_fsi_case.pdf [--png preview.png]
```

Python 3 with numpy and matplotlib; the paper style is `../../figstyle`. At t = 0.4 the script prints max |v_F| = 2.27, max ‖E‖ = 0.241, 0.719 ≤ J ≤ 1.012 and η ≤ 0.112; over one period, η ≤ 0.122.
