# Non-rest variant of the manufactured solution (superseded in the paper)

This folder holds the results of the variant with the time factors r(t) = (1 − cos ωt)/2 and r₂(t) = sin²ωt (generator option `derive/mms_fsi.py --ramp cos`, the default; generated code in `../derive/generated/`, case library `libmmsFsi`, `makeCase.py --variant full`).

These factors vanish with their first derivatives at t = 0 but not with their second, so the motion starts from rest with a non-zero acceleration. With the normal solver start-up this variant is first order in time; it is second order only when the solid is given exact displacements at earlier time levels (`makeCase.py --exactOldTime`). The paper therefore uses the sin⁴ variant (`--ramp sin4`, `--variant sin4`), whose results are in `../study_2026-12/`. The December 2026 reruns of this variant (all-measure coupling test, separate space and time studies, normal start-up, settings) are also in `../study_2026-12/`, under the series names without `sin4`.

Everything below is the provenance of the November 2026 results of this variant, as written then. Paths such as `results/`, `errors_csv/` and `paper/` are relative to this folder. `paper/mms_construction.tex` describes the construction with the non-rest time factors; the paper's Appendix C is now the authoritative description.

### Build notes for `results/`

- **`main_*`:** solids4foam `feature-petsc-snes-quasi-monolithic` db3039b76, OpenFOAM v2512, PETSc 3.22.2, macOS arm64.
- **`openpr_*`:** a local test merge, 682acedb3. It is db3039b76 plus three open PRs:
  - #752 (298ec4852, `RhieChowTimeHistory`);
  - #754 (f4c31f621, corrected-BC recipe);
  - #756 (41fa464c3, `tractionPatchSurfaceGradient`);

  plus one line that makes #752's `storeRhieChowHistory` call #754's `updatePressureGradient()`.

  The case options are `--grad leastSquaresS4f --uCorrected --pCorrected --solidSurfGrad --rcHistory`.
- **`p750_*`:** db3039b76. These are diagnostics of the partitioned (`pimpleFluid`) fluid; see solids4foam#750.

### Results of the verification paper: provenance

The files below support Section "Manufactured solution for transient ALE FSI with a finite-strain solid" (`sec:mms_fsi`, Table `tab:mms_fsi`) and Appendix `app:mms` of the paper.

#### Problem and runs

- 2-D channel with a compressible neo-Hookean wall (plane strain), closed-form manufactured solution with exact kinematic and traction continuity; see Appendix `app:mms`.
- **Full variant:** tilting, travelling, tangentially stretching interface. **Flat variant:** the interface stays flat and moves only vertically.
- Meshes: fluid n × n/2, solid n × n/4, square cells, n = 16, 32, 64, 128 faces on the interface. Combined refinement Δt = 0.32/n (0.02 to 0.0025). Run to t = 0.4.
- Errors are logged every step by the case's error function object:
  - `U_L2`, `p_L2`: volume-weighted RMS of |U − U_exact| and |p − p_exact| at the fluid cell centres, on the moving mesh (pressure not mean-corrected; the outlet fixes the level).
  - `D_L2`, `Us_L2`: solid displacement and velocity on the reference mesh.
  - `intD_L2`, `intTrac_L2`: face-area-weighted RMS of the interface displacement and of the traction applied to the solid, against the exact traction, on the solid interface.
  - `intP_L2`: fluid interface pressure. `*_L1`, `*_Linf` as named.
- Codes: OpenFOAM-v2512, macOS (arm64), local solids4foam worktree (branch `mms-fsi/qm`, later `mms-fsi/item4`; the quasi-monolithic source-term support has since been merged into solids4foam).
  - The partitioned n16–n64 runs used commit 4071b431e and the n128 runs commit 677865f55. The source changes between the two touch only the quasi-monolithic fluid, solid and coupling (`newtonIcoFluid`, `nonLinGeomTotalLagVelocitySolid`, `newtonQuasiMonolithicCouplingInterface`), not `pimpleFluid`, the displacement solid or the partitioned couplings.
  - The case files of n128 differ from n64 only in the block divisions and Δt (checked with `diff -r`).
- Couplings:
  - `aitken_full`: Dirichlet–Neumann, Aitken, `newMovingWallVelocity` + `fixedFluxPressure` on the interface.
  - `robin_full`: Robin–Neumann (`fixedRelaxation`, factor 1; `elasticWallVelocity` + `elasticWallPressure`).
  - Both: tolerance 1e-6 with the legacy (min) test, at most 200 iterations. At acceptance r1 ≈ 1e-4 (Aitken) and ≈ 1e-6 (Robin–Neumann).
  - `qm_full`, `qm_flat`: quasi-monolithic coupling of the companion paper (same meshes, mesh motion and Δt).
- A/B on Aitken, full variant, n16–n64 (2026-11-21):
  - `aitken_full_ab_S`: `flux(HbyA) skewCorrected linear`.
  - `aitken_full_ab_SM`: S + `movingWallPressure` on the interface.
  - `aitken_full_ab_SW`: S + the exact pressure gradient on the bottom wall.
  - None changes the fluid U/p orders. S raises the interface traction order (n32 to n64) from 1.41 to 1.61.

#### Files

| File | Content | Origin |
|---|---|---|
| `summary_errors_t0.2_t0.4.csv` | L2 (and U, p L∞) errors at t = 0.2 and 0.4 for every series and level; the partitioned series are those before the fixes (superseded by `results/partitioned_final/`) | `make_csv.py` |
| `coupling_iterations.csv` | coupling iterations per step (mean, max) for the partitioned runs | `make_csv.py`, from `postProcessing/fsiResiduals.dat` |
| `errors_csv/<series>_n<n>.csv` | the full error history (every time step) of each run | `make_csv.py`, from `postProcessing/mmsFsiErrors/errors.dat` |
| `order_tables/{aitken,robin}_full_n16-n128.md` | four-level order tables of the partitioned runs, t = 0.2 and 0.4 | `case/orders.py <n16> <n32> <n64> <n128> --times 0.2 0.4` |
| `order_tables/aitken_full_ab_*.md` | the A/B order tables, n16–n64 | `case/orders.py` |
| `source_tables/*.md` | the order tables of the original study, copied unchanged from `case/results/` | |
| `derive/generated*.derive.log` | output of the derivation: the 11 symbolic and 40-digit checks (full, flat, ρ_F = 2 and ρ_S = 3, μ_F × 10) | `derive/run_checks.sh` |
| `derive/generated*.check.log` | output of the independent checks of the generated C++ | `derive/check_generated.C` |
| `results/` | the final order tables of 24 Nov 2026 (QM main build and corrections under review, partitioned-fluid diagnostics `p750_*`); see the build notes above | `case/orders.py`, `case/timeOrders.py` |
| `results/partitioned_final/` | the final partitioned results of 26 Nov 2026 (outlet flux from the boundary velocity, two outer correctors, no face-flux time-derivative correction, exact old-time solid displacements, surface-gradient traction area): the source of Table `tab:mms_fsi`, superseding the partitioned series above; see its README | `case/orders.py` |
| `make_csv.py` | the script that wrote the CSV files (absolute paths of the run directories inside) | |
| `figure/mms_fsi_case_figure.py` | Fig. `fig:mms_fsi_case` (`figures/mms_fsi_case.pdf`): the exact solution of the full variant at t = 0.1, 0.2, 0.3, 0.4 (fluid speed and streamlines, solid strain and deformed material lines, current configuration, to scale), the interface displacement η(x, t) over one period, and the full and flat interfaces at t = 0.2 and 0.4. See "Figure of the case" below | the exact evaluators only; no run data |
| `figure/mms_fsi_figure.py` | Fig. `fig:mms_fsi` (`figures/mms_fsi_pressure_error.pdf`): the pressure error p − p_exact at t = 0.4 on n128 for Aitken and QM. Run with Python 3 (numpy, matplotlib): `mms_fsi_figure.py mms-pfv/base/aitken-n128 mms-fsi/case/runs/qm-full/n128 OUT.pdf`. The runs wrote fields only at t = 0.4 | reads the `pError` field of the error function object and the deformed fluid mesh |

**Figure of the case** (`figure/mms_fsi_case_figure.py`). Python 3 with numpy and matplotlib; the fields come from the exact evaluators of `case/src/evalExact.C`:

```bash
cd case
clang++ -O2 -std=c++17 -I ../derive/generated      src/evalExact.C -o evalExact
clang++ -O2 -std=c++17 -I ../derive/generated_flat src/evalExact.C -o evalExactFlat
python3 ../figure/mms_fsi_case_figure.py ./evalExact ./evalExactFlat mms_fsi_case.pdf \
        [--times 0.1 0.2 0.3 0.4] [--compare 0.2 0.4] [--tmax 1] [--trun 0.4] \
        [--dpsi 0.06] [--width 5.17] [--png preview.png]
```

- Fluid: |v_F| on a grid (x, s) with y = s h(x, t), where h is interpolated from the exact interface curve. The streamlines are contours of the stream function ψ = ∫₀ʸ v_F,x dy′ (ψ = 0 on the wall), integrated by the trapezoidal rule (difference from a grid four times finer: 2e-4, against a contour spacing of 0.06), plus one closed contour around the recirculation centre.
- Solid: the Frobenius norm of the Green–Lagrange strain, E = (FᵀF − I)/2 with F_zz = 1, where F = I + (∇₀D_S)ᵀ comes from central differences (step 1e-6) of the exact displacement; the deformed material lines are the exact images of X = const and Y = const.
- Style: the shared paper style (`../figstyle`); the field layers are rasterised at 400 dpi (`DPI` in the script), the rest is vector.
- The script prints, per snapshot, max |v_F|, max ‖E‖, the range of J and the interface height; at t = 0.4: 2.15, 0.263, 0.690 ≤ J ≤ 1.035, η ≤ 0.124.

**`source_tables/`:**

- `qm_combined_{full,flat}.md`: QM, Δt ∝ h (QM rows of Table `tab:mms_fsi`).
- `qm_space_{full,flat}.md`: QM, fixed Δt = 6.25e-4.
- `qm_time_*.md`: QM temporal differences on n32.
- `{aitken,robin}_combined_full.md`: partitioned n16–n64. Superseded by the four-level tables in `order_tables/`.

**Run directories:**

- partitioned n16–n64 and all QM runs: `claude-runs/mms-fsi/case/runs/{aitken-full,robin-full,qm-full,qm-flat}/n*`;
- partitioned n128: `claude-runs/mms-pfv/base/{aitken,robin}-n128`;
- A/B: `claude-runs/mms-pfv/{S,SM,SW}/n*`.

These directories are not archived here.

**Checks.** The earlier `checks/` folder is superseded by the logs in `derive/`. The ρ_F = 2, ρ_S = 3 set was regenerated on 24 Nov 2026 after the outlet-flux redesign (its velocity is now density-independent, as it should be); all 11 + 10 checks pass for every set.

**IQN-ILS runs** (Section `sec:mms_fsi`, paragraph IQN-ILS): `claude-runs/mms-fsi/final/iqn/` on the Mac (not archived here); full variant, Δt = 0.32/n, tolerance 1e-6, `couplingReuse 0`.
