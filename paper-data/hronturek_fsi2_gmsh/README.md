# Turek–Hron FSI2 on the Gmsh unstructured fluid family (levels 1–3)

These are the FSI2 results of the paper (Section 5.3.1, Table `tab:hronturek_fsi2`, Figure
`fig:fsi2_histories`, Appendix E Table `tab:refvals_fsi2`). They replace the two-level FSI2 study on
the uniform block-structured family (1x, 2x), of which the paper keeps only the coupling-tolerance
result (tolerance 1e-5 inflates the lift amplitude by 13 % on 1x and 30 % on 2x; solids4foam
`tutorials/fluidSolidInteraction/TurekHron2006/verification/README.md`). The set-up is that of the
FSI3 Gmsh family (`../hronturek_fsi3_gmsh/`) with only the FSI2 material, inflow and time step.

## Files

| File | Content |
|---|---|
| `g123.csv`, `g123.json` | Output of `scripts/ht_coupled_analysis.py` on the three levels: QoIs over the last five full periods before t = 12 s, per-period spreads, 4 ms-smoothed amplitudes, flag-only forces, sliding windows, coupling statistics. Lengths in m, forces in N/m. |
| `orders.csv` | Successive changes, observed orders, provisional GCIs and differences from the Featflow tables, from `compute_orders.py`. |
| `per_period.csv` | Per-period duration, (max+min)/2 and (max−min)/2 of u_y, u_x (mm), drag and lift (N/m) from t = 5 s to the end, per level (`scripts/per_period.py`). |
| `window_sensitivity.csv` | QoIs, level-to-level changes and orders for every window of 3–5 full periods inside t ≈ 9.05–11.64 s (`scripts/window_sensitivity.py`). |
| `audit.csv` | Per level: Slurm job, node, ranks, wall time, restarts, PETSc SNES outcomes, coupling limits, warnings, Courant numbers, initial mesh check. |
| `coupling/coupling.csv` | Coupling iterations per step and residuals at acceptance by phase (`scripts/coupling_stats.py`). |
| `coupling/steps_at_limit.csv` | Every step that reached nOuterCorr = 50: time, combined residual at acceptance, u_y and its rate. |
| `coupling/coupling_per_step_L{1,2,3}.csv.gz` | Time, iterations and combined residual at acceptance of every coupled step (`scripts/coupling_per_step.py`). |
| `figure/` | `extract_histories.py`, `fsi2_histories_figure.py` (paper Figure `fig:fsi2_histories`, `figures/fsi2_gmsh_histories.pdf`) and `data/fsi2_gmsh_L{1,2,3}_histories.csv` (t = 7.5–12 s at full time resolution: t, u_x, u_y, drag, lift per unit depth). |
| `histories/fsi2_gmsh_L{1,2,3}_overview_0-12s.csv` | The whole run, t = 0–12 s, subsampled every 2 ms (growth and saturation only; subsampling does not keep the extrema). |
| `settings/L{1,2,3}/` | Case dictionaries (`system/`, `constant/`, `0/`), generator records (`gmsh_setup.txt`, `ht_coupled_setup.txt`, `shared_setup.txt`), `run_provenance.txt`, the Slurm output and the initial `checkMesh`/`blockMesh` logs. `settings/L1/` also holds the full-deflection mesh check (job 1192519). |
| `sensitivity_L1/` | L1 checks (Section 5.3.1): coupling tolerance 1e-7, Δt halved, end time 16 s; QoI changes, coupling statistics, per-period values, audit, job records (own README). |
| `scripts/` | `ht_coupled_analysis.py` (copy, unchanged, of `~/claude-runs/fsi3ho/scripts/`, md5 `2b5f404f…`), the analysis scripts above, `audit_logs.sh` (log audit run on Sonic), and the case generator and job scripts (`mk_fsi2_case.py`, `apply_shared*.py`, `sonic_run.slurm`, `sonic_peakcheck.slurm`, `meshcheck.sh`; they read the FSI3 inputs in `~/claude-runs/fsi3gmsh`). |

No field data are kept. The full logs (0.6, 1.1 and 2.1 GB) and the last checkpoints (t = 11.5–12 s)
are on UCD Sonic in `/scratch/pcardiff/fsi2gmsh/cases/g{1_np24,2_np32,3_np48}/`.

## Commands

```bash
# in a directory holding the three cases (postProcessing/, log.solids4Foam*)
python3 scripts/ht_coupled_analysis.py --case L1=g1_np24 --case L2=g2_np32 --case L3=g3_np48 \
    --t-end 12 --periods 5 --drift-from 8 --json g123.json --csv g123.csv
python3 compute_orders.py g123.csv > orders.csv
python3 scripts/per_period.py L1=g1_np24 L2=g2_np32 L3=g3_np48 > per_period.csv
python3 scripts/window_sensitivity.py L1=g1_np24 L2=g2_np32 L3=g3_np48 > window_sensitivity.csv
python3 scripts/coupling_stats.py L1=g1_np24 L2=g2_np32 L3=g3_np48 --limits-csv coupling/steps_at_limit.csv > coupling/coupling.csv
python3 figure/extract_histories.py --case L1=g1_np24 --case L2=g2_np32 --case L3=g3_np48 \
    --out-dir figure/data --check g123.csv --overview-dir histories     # largest difference from g123: 6e-6
cd figure && python3 fsi2_histories_figure.py --out ../../../figures/fsi2_gmsh_histories.pdf
```

The r1/r2-at-acceptance statistics of `g123.json` read the logs; they were computed from reduced
logs (`grep` of the `Time =`, residual, Courant, SNES and warning lines; see `scripts/audit_logs.sh`).

## Set-up (verified against the case files)

- **Build:** solids4foam `9e6d1bfb2` (`9e6d1bfb270345d08dfac2a2ecc65ae84e4b0a25` in every
  `run_provenance.txt`), branch `verification/fsi3-gmsh-partitioned`, the build of the FSI3 Gmsh
  L1–L2 runs (`/scratch/pcardiff/OpenFOAM/gmshpart-v2512`); OpenFOAM v2512
  (`_87ed40d256-20251219`), `linux64GccDPInt32Opt`, GCC 11.5 `-O3`, UCD Sonic.
- **Fluid meshes:** Gmsh levels 1–3 of the FSI3 family (96 712, 194 183, 387 219 cells; points md5
  checked by the generator). **Solid:** two-block plate 430 × 24, 608 × 34, 860 × 48 cells; St
  Venant–Kirchhoff, ρ_s = 10 000 kg/m³, E = 1.4 MPa (μ_s = 0.5 MPa), ν = 0.4, plane strain, total
  Lagrangian, PETSc SNES (newtonls, basic line search, rtol 1e-9, stol 1e-12, **atol 1e-11**).
- **Inflow:** parabolic, mean 1 m/s (`maxValue 1.5`), ramp 0.5(1 − cos(πt/2)) for t < 2 s. Flag
  rigid to t = 2 s (coupling start).
- **Time step:** 4e-4, 2.828e-4, 2e-4 s (= 4e-4/√2^(L−1)), constant from t = 0, BDF2, to t = 12 s:
  1 290, 1 830 and 2 590 steps per period. L2 ends at t = 11.999897 s (Δt does not divide 12).
- **Fluid, mesh motion, coupling:** as FSI3: `linearUpwind grad(U)` (unlimited least squares),
  PIMPLE 3/3/1, absolute tolerances 1e-9, `movingWallPressure` (acceleration only),
  `meshMotionTotalDisplacement` (diffusionElastic, inverseDistance 2(plate cylinder)), IQN-ILS,
  `outerCorrTolerance 1e-6`, `nOuterCorr 50`, `couplingReuse 5`, `requireAllResidualMeasures yes`,
  `allowUnconvergedCoupling yes`, predictor on, relaxation 0.05.
- **Deviation from FSI3:** only `snes_atol 1e-11` (see `~/claude-runs/fsi2gmsh/README.md`: the first
  L2 attempt, job 1191592, aborted in the first coupled step when rtol 1e-9 required a residual
  below its round-off floor; all three levels were then regenerated and run from t = 0).

## Runs and audit (`audit.csv`)

| Level | Job | Node | Ranks | Wall | Restarts | Coupled steps |
|---|---|---|---|---|---|---|
| L1 | 1191707 | sonic84 | 24 | 9.29 h | none | 25 000 |
| L2 | 1191708 | sonic79 | 32 | 27.91 h | none | 35 355 |
| L3 | 1192236 | sonic86 | 48 | 90.96 h | none | 50 000 |

All three: Slurm COMPLETED, exit 0, `End` in the log, one log segment, one `run_provenance.txt`
entry, `startFrom startTime`. Each level is therefore one uninterrupted run from t = 0 (no restart
question arises). All nodes are Xeon Gold 6542Y; on sonic86 a node_exporter process used one core,
which slowed L3 but does not affect results.

- **PETSc:** no `DIVERGED` reason in any log; every solid and mesh-motion SNES solve converged
  (CONVERGED_FNORM_ABS / FNORM_RELATIVE / SNORM_RELATIVE: 55 704 / 44 007 / 142 889 on L1,
  74 192 / 56 408 / 280 694 on L2, 107 429 / 71 095 / 634 202 on L3). No FATAL error, no NaN.
- **Coupling (all-measure test, 1e-6, limit 50):** iterations per step 4.25, 5.22, 7.53 (window
  4.9, 6.5, 10.4; maximum 38, 50, 50). L1: every step converged. L2: 7 steps at the limit, all
  accepted with residual above the tolerance (max 7.2e-5). L3: 298 steps (0.6 %) at the limit, 282
  accepted above the tolerance (median 4.7e-6; all 298: 4.25e-6; max 7.6e-4 at t ≈ 6–8 s; in the window 168 at the
  limit, max 1.6e-4), 98 % of them at |u_y| > 0.8 of the amplitude. Residual at acceptance of the
  other steps: median 6.3–6.4e-7.
- **Effect of the unconverged steps:** high-pass (4 ms) lift residual near them up to 4.5 N/m on L3
  (1.4 N/m elsewhere; L2 2.1 against 0.7); the 4 ms moving average lowers the lift amplitude by
  0.18 % on L3 against 0.07–0.08 % on L1–L2 (`lift_amplitude_smoothed`), i.e. about 0.1 % on L3.
- **Other warnings:** L2 has three `Increased the timePrecision` notes (time names, harmless).
- **Courant number (log maximum):** rigid phase 1.25, 1.41, 1.92; coupled phase 4.40 (L1, at
  t = 10.38 s), 2.87, 2.06. The coupled-phase maximum falls with refinement, unlike a scaled Courant
  number, so it is a local value; where it occurs was not recorded.
- **Mesh:** initial `checkMesh` OK (max non-orthogonality 28.5°, 38.8°, 44.6°). At full deflection
  (L1 copy restarted from t = 8, job 1192519, `settings/L1/peak_checkMesh_t8.07-8.16.log`): max
  non-orthogonality 43.7–57.9°, skewness ≤ 0.85, Mesh OK, against 31–39° at the checkpoints up to t = 7.25 s (between the
  peaks). (Job 1192519 ended with Slurm state FAILED, exit 1, although its solver run reports
  `run exit=0`; the cause was not investigated. It is an auxiliary copy, not a result.) L2 and L3 were not checked at
  full deflection.

## Results (window: last five full u_y periods before t = 12 s; L3: 9.049–11.638 s)

| QoI | L1 | L2 | L3 | L1→L2 | L2→L3 | p | GCI (prov.) | Featflow L4 | L3 vs FF | FF L3→L4 |
|---|---|---|---|---|---|---|---|---|---|---|
| u_x (max+min)/2 (mm) | −15.188 | −15.215 | −15.226 | −0.18 % | −0.07 % | 2.55 | 0.06 % | −14.85 | −2.5 % | −2.6 % |
| u_x amplitude (mm) | 12.979 | 12.998 | 13.001 | +0.15 % | +0.02 % | 5.9 | 0.004 % | 12.70 | +2.4 % | +2.0 % |
| u_y (max+min)/2 (mm) | 1.281 | 1.288 | 1.241 | +0.5 % | −3.7 % | – | – | 1.30 | −4.5 % | +4.8 % |
| u_y amplitude (mm) | 82.618 | 82.650 | 82.706 | +0.04 % | +0.07 % | – | – | 81.6 | +1.4 % | +1.1 % |
| frequency (Hz) | 1.9356 | 1.9319 | 1.9306 | −0.19 % | −0.07 % | 3.00 | 0.05 % | 1.93 | +0.03 % | 0 |
| drag (max+min)/2 (N/m) | 218.09 | 217.65 | 217.54 | −0.20 % | −0.05 % | 3.95 | 0.02 % | 215.06 | +1.2 % | +0.9 % |
| drag amplitude (N/m) | 80.76 | 80.32 | 80.12 | −0.54 % | −0.26 % | 2.14 | 0.30 % | 77.65 | +3.2 % | +2.5 % |
| lift amplitude (N/m) | 244.33 | 242.84 | 242.60 | −0.61 % | −0.10 % | 5.2 | 0.02 % | 237.8 | +2.0 % | +1.3 % |
| lift amplitude, 4 ms average | 244.14 | 242.66 | 242.16 | −0.61 % | −0.21 % | 3.1 | 0.13 % | 237.8 | +1.8 % | |

- r = (387 219/96 712)^(1/4) = 1.415; Δt reduced by √2 per level (scaled).
- Orders only where the changes are monotone and decreasing. The u_x mean (2.6) and the drag
  amplitude (2.1) have orders near the formal 2; the paper nevertheless gives no Richardson value
  (temporal and iterative errors measured on L1 only, `sensitivity_L1/`; L3 has steps at the
  iteration limit; u_y amplitude without order), so the GCIs are provisional indicators. Orders far above 2 make the
  GCI small by construction.
- Featflow (FeatflowFSI tables, Δt = 0.0005 s): level 4 is the reference (category C); level 3:
  u_x −14.48 ± 12.45 mm, u_y 1.24 ± 80.7 mm, drag 213.05 ± 75.74, lift 0.84 ± 234.8 N/m, 1.93 Hz.
  Except for the frequency and the near-zero u_y mean, every L3 difference from level 4 has the sign of the Featflow
  level 3→4 change and is 1.0–1.6 times as large: the Featflow levels approach our values.
  Summary values of Turek and Hron (2006) (for information): u_x −14.58 ± 12.44, u_y 1.23 ± 80.6,
  drag 208.83 ± 73.75, lift 0.88 ± 234.2, 2.0 Hz.
- Earlier uniform family, 2x (21 344 fluid cells, Δt = 5e-4): differences from Featflow 0.5–3.1 %,
  lift amplitude +7.8 % (1x +7.9 %), frequency +1.8 %; Gmsh L1 differs by 0.3–4.0 % (lift +2.7 %,
  frequency +0.29 %).

## Periodicity (`per_period.csv`, `window_sensitivity.csv`)

The amplitude saturates at t ≈ 7.5 s. The per-period amplitudes are then modulated slowly, alike on
all levels: lift amplitude on L3 252.2 (period from 7.49 s), 251.9, 245.1, 240.9, 240.9, 243.1,
244.1, 244.0 N/m; on L1 254.9, 255.3, 248.4, 243.4, 242.7, 244.2, 245.5, 245.9 N/m. Within the window
the L3 per-period values span 1.3 % (lift amplitude), 0.7 % (drag amplitude), 0.27 % (u_x
amplitude), 0.2 % (drag mean), 0.13 % (u_x mean), 0.04 % (u_y amplitude); the period is constant
to 0.02 %.

Over the 6 windows of 3–5 full periods inside the QoI window:
- the L3 values vary by up to 0.87 % (lift amplitude), 0.20 % (drag amplitude), 0.09 % (u_x
  amplitude), 0.08 % (drag mean), 0.03 % (u_x mean), 0.01 % (u_y amplitude, frequency);
- the L2→L3 changes vary by at most 0.08 percentage points (lift amplitude −0.035 to −0.108 %,
  drag amplitude −0.22 to −0.29 %, u_x amplitude −0.006 to +0.037 %); the L1→L2 changes by less;
- the orders: u_x mean 2.4–2.75, drag amplitude 1.9–2.5, frequency 3.0, drag mean 3.6–4.6, lift
  amplitude 5.1–8.0, u_x amplitude 4.4–9.7 or none; u_y amplitude never monotone-decreasing.

So the level-to-level changes are insensitive to the window, while the lift amplitude itself has
not settled to better than about 0.5 % by t = 12 s (L1 still rising by 0.1–0.5 % per period).
The L1 run to t = 16 s (`sensitivity_L1/`) shows the modulation decaying: from t ≈ 12.6 s the
per-period lift amplitude stays within 245.1–245.3 N/m, and over the five periods before 16 s the L1
lift amplitude is 0.37 % above its value over the window before 12 s.

## Cost

L1 9.3 h on 24 ranks (223 core-h), L2 27.9 h on 32 ranks (893 core-h), L3 91.0 h on 48 ranks
(4 366 core-h). Rigid phase 816, 1 672, 3 418 s; coupled phase after saturation (t = 7.5–12 s)
1.57, 3.69 and 9.07 s per step.
