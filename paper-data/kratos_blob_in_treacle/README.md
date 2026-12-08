# blobInTreacle with Kratos Multiphysics (mesh factors 0.5 to 8)

An independent-code solution of the blob in treacle of `sec:blob` for issue #50. Kratos shares no code
with solids4foam. This folder holds the input generator, the run driver, every run's history with its
coupling record, the linear-solver checks, the failed first attempt with the FSIApplication, the tables
and the figures, and since 8 December an outlet check and the order diagnostics. No `.tex` file is
changed. The runs were set up without the solids4foam or paper results for the neo-Hookean case, apart
from the slip described under Limitations, and this folder reports Kratos values only.

**Main results.**

- **u_x(A) at t = 1 s.** 0.0610324 m at factor 8 (u_y(A) = −0.0087770 m). The conditional Richardson
  value from factors 2, 4 and 8 is 0.0610772 m (observed order 1.26, GCI 0.09%).
- **Steady u_x(A).** 0.1400699 m at factor 8 (u_y(A) = −0.0136773 m). The conditional Richardson value
  from factors 2, 4 and 8 is 0.1404819 m (observed order 0.84, GCI 0.37%).
- **Force on the solid at the steady state.** At factor 8, (16.2564, −25.5100) N/m from the interface
  reactions (Fr) and (16.2279, −25.3485) N/m from the direct traction integral (Ff). The two estimates
  move towards each other with refinement, and their Richardson values of the x component agree to 0.01%
  (16.2492 and 16.2481 N/m).
- **Space order.** u_x(A) converges monotonically from below at both times, but at an observed order of
  0.6 to 1.3 rather than 2, so the sequence is not shown to be asymptotic and the Richardson values are
  conditional. The order diagnostics trace this to the clamped corners of the solid and to the pressure
  of the Q1/Q1 fluid (Order diagnostics).
- **Outlet.** With u_y = 0 added at the outlet, the nearest Kratos comes to a zero normal gradient of the
  velocity, the steady F_y at factor 4 changes by −0.34 N/m (−1.3%), u_y(A) by 1.4% and u_x(A) by −0.13%
  (Outlet check).
- **Time step.** At factor 4 the Δt study is second order (observed order 1.96 for u_x(A) at t = 1 s on
  the finest triple). The error of Δt = 0.01 s in u_x(A) at t = 1 s is about 2e-6 m, a thirtieth of the
  change from factor 4 to factor 8.
- **Coupling.** Every step of the eight runs converged to an RMS interface residual of 1e-10 m, with 2.6
  (factor 0.5) to 4.8 (factor 8) coupling iterations per step on average.

## Code and platform

- Kratos Multiphysics 10.3.0 from PyPI (KratosMultiphysics, KratosCoSimulationApplication,
  KratosFluidDynamicsApplication, KratosStructuralMechanicsApplication, KratosConstitutiveLawsApplication,
  KratosMeshMovingApplication and KratosLinearSolversApplication, all 10.3.0) with CPython 3.11.18, as for
  `../kratos_beam_richter/`. The FSIApplication was used only for the first attempt (see Checks).
- The same UCD workstation, an Intel i9-10900X (10 cores) with 62 GB and Ubuntu 18.04.6, running OpenMP
  with 2 threads (factor 8 with 4). Every run's `run_info.json` records the version string, host, CPU,
  thread count and wall time.
- The definition follows the paper (`sec:blob`, problem and numerical model) and the solids4foam tutorial
  `tutorials/fluidSolidInteraction/blobInTreacle` (commit `1b5ab0963`, the set-up part of its README and
  its `blockMeshDict`s). The use of the 3-D Simo–Taylor law on a solid one element thick with u_z = 0 was
  agreed on #50.

## Problem and discretisation

- **Geometry.** The channel [0, 6.5] × [−0.5, 1] m with an elastic half cylinder of radius 0.5 m centred
  at (1.5, −0.5) m and fixed at its base on the floor. Point A = (1.5, 0) m, the top of the half cylinder,
  is a solid node at every level.
- **Materials.** Fluid ρ_f = 1 kg/m³ and ν_f = 1 m²/s. Solid ρ_s = 1 kg/m³, compressible neo-Hookean
  with the Simo–Taylor volumetric term (the paper's law), λ = 500 Pa and μ = 50 Pa (E = 145.45 Pa,
  ν = 0.4545).
- **Boundary conditions.** Inlet u_x = g(t)(1 + 2y)(1 − y) with g = (1 − cos(πt/2 s))/2 for t ≤ 2 s and
  1 after (peak 1.125 m/s at y = 0.25 m). Outlet p = 0 with the velocity free, so the natural condition
  of the weak form, zero traction with the symmetric viscous stress, holds there (see Outlet check).
  Floor, top and interface no-slip. The fluid mesh is fixed on the whole outer boundary and moves inside by structural similarity.
- **Mesh.** The block topology, curved edges and gradings of the tutorial's `blockMeshDict`s, with every
  block count multiplied by the factor f. The block interiors are filled by transfinite interpolation,
  so interior nodes need not coincide with blockMesh's. Factors 0.5 to 4 have the cell counts of
  solids4foam's levels 1 to 4 for this case; factor 8 is an extra level. Fluid and solid nodes coincide on
  the interface. The area errors come from the polygonal arc and fall by 4 per level
  (`results/summary.md`).

  | Factor | Fluid quadrilaterals | Fluid nodes | Solid quadrilaterals | Interface edges | Smallest fluid edge (m) |
  |---|---|---|---|---|---|
  | 0.5 | 120 | 151 | 30 | 12 | 0.1 |
  | 1 | 480 | 541 | 120 | 24 | 0.05 |
  | 2 | 1 920 | 2 041 | 480 | 48 | 0.025 |
  | 4 | 7 680 | 7 921 | 1 920 | 96 | 0.0125 |
  | 8 | 30 720 | 31 201 | 7 680 | 192 | 0.00625 |

- **Fluid.** 2-D ALE, `QSVMS2D4N` (equal-order Q1/Q1 quadrilaterals with quasi-static subscales) with
  `dynamic_tau = 0`, `Newtonian2DLaw`. Monolithic Newton with relative tolerance 1e-8. AMGCL with
  tolerance 1e-10 for the fluid and the mesh, except at factor 8, which uses Eigen's sparse LU for both
  (see Checks).
- **Solid.** 3-D, one hexahedron thick (z ∈ [0, 1] m) with u_z = 0 at every node,
  `TotalLagrangianElement3D8N` and `HyperElasticSimoTaylorNeoHookean3DLaw`. With u_z = 0 the deformation
  gradient has F_33 = 1, so the 3-D law is the paper's plane-strain law exactly. Kratos's plane-strain
  version of the law uses a 2-D isochoric split and is not. A hexahedron with a z-independent field is the
  plane-strain Q1 quadrilateral. Newton with the residual criterion (relative 1e-9, absolute 1e-11),
  sparse LU.
- **Time stepping.** BDF2 in the fluid, the mesh velocity and the solid. `MainKratos_blob.py` uses BDF1
  in the fluid and the mesh velocity in the first step, as for the Mok, tube and beam runs. Δt = 0.01 s to
  t = 10 s. The Δt study at factor 4 adds 0.02, 0.005 and 0.0025 s to t = 2 s.
- **Coupling.** CoSimulationApplication, Gauss–Seidel strong (Dirichlet–Neumann) with the fluid first.
  The solid's in-plane displacement at the z = 0 interface nodes goes to the fluid mesh displacement. The
  fluid reaction (force per unit depth) goes back with its sign swapped, half to the z = 0 and half to the
  z = 1 interface nodes as point loads, which is the consistent nodal load of a z-uniform traction on the
  1 m deep face. Both transfers copy values node by node. The solid's interface nodes are numbered in the
  order of the fluid's, and `MainKratos_blob.py` checks their coordinates at start-up. MVQN with the
  default initial relaxation 0.125, which keeps the previous step's Jacobian. A step is converged when
  the RMS interface displacement residual is below 1e-10 m, with at most 50 iterations.
- **Forces on the solid per unit depth.** `Fr` is minus the sum of the fluid reaction over the interface
  nodes, the load the coupling applies. At the two interface nodes on the floor it also holds the share
  of the floor traction next to them, which goes into the fixed base. `Fs` is the sum of the point loads
  the solid received. `Ff` is the integral of p n − μ(∇u + ∇uᵀ) n over the interface edges from the Q1
  fields of each edge's fluid quadrilateral, a cross-check.
- **Histories.** At every step `history.csv` records the coupling iterations, the converged flag, the RMS
  residual at acceptance, the step wall time, g(t), u(A), the difference between A and its partner node
  at z = 1, and Fr, Fs and Ff.

## Checks

- **Plane strain.** The displacement of A at z = 1 differs from that at z = 0 by at most 7e-13 m in
  every run but factor 8, and by 9e-11 m there.
- **Load transfer.** |Fs − Fr| ≤ 1e-11 N/m in every step of every run.
- **Steady state.** u_x(A) changes by at most 1.8e-10 m from t = 9 to 10 s.
- **Linear solvers at factor 4** (`checks/f4_one_step_linear_solver/`). One step with the fluid in AMGCL
  and one with it in sparse LU take the same 9 coupling iterations and give u_x(A) = 1.999862328635e-7
  and 1.999862330056e-7 m.
- **Linear solvers at factor 8** (`checks/f8_two_steps_linear_solver/`, `runs/_crashed/`). With AMGCL
  (ILU0 smoother, aggregation, GMRES) the fluid solve stalls in the first step, with 17 warnings and
  relative residuals of 0.1 to 0.4 at the 1000-iteration limit, so `runs/_crashed/f8_dt0.01_bdf2_amgcl`
  completed no step. Block AMGCL (block size 3 for the fluid, 2 for the mesh) also stalls (37 warnings,
  residuals about 0.3). With the fluid in sparse LU and the solid in AMGCL BiCGStab, 8 solid warnings are
  followed by an inverted element (ID 1921). With direct solves for the fluid, the mesh and the solid the
  first two steps converge in 9 and 11 coupling iterations. The production run at factor 8 therefore
  uses `--fluid-solver lu`, at about 18 s per coupling iteration on 4 threads.
- **FSIApplication** (`attempts/fsiapplication/`). The first attempt used Kratos's FSIApplication with
  a 3-D fluid one hexahedron thick. It stops at start-up in `AssignNeighbourElementsToConditions` with
  "Found a condition without any corresponding element" (`log_f1_trial.txt.gz`). The 3-D coupling skin
  needs triangle conditions, which have no parent element on hexahedral faces, and the quadrilateral
  wall condition is not registered. The FSIApplication also needs the same `domain_size` for the fluid
  and the solid, so a 2-D fluid with the 3-D solid is not possible there. Hence the CoSimulationApplication.
- **Inputs.** On the workstation the current `blob_case.py` regenerates the meshes and input files of all
  nine runs with the same sha256 as their `inputs.sha256`. Only `case.json` differs, by the output path
  and, for the runs set up before the solver and outlet options existed, by the keys `fluid_solver`,
  `structure_solver` and `outlet`.

## Results

Kratos at Δt = 0.01 s. Forces on the solid per unit depth. Full tables, with the orders and Richardson
values of every quantity from each triple of levels and the Δt study at t = 1 and 2 s, are in
`results/summary.md`, and the values in `results/values.csv`.

| Factor | u_x(A), t = 1 s (m) | u_y(A), t = 1 s (m) | u_x(A), steady (m) | u_y(A), steady (m) | Fr, steady (N/m) | Ff, steady (N/m) |
|---|---|---|---|---|---|---|
| 0.5 | 0.0598879 | −0.0086151 | 0.1378713 | −0.0130847 | (16.3776, −27.0572) | (15.6898, −24.6813) |
| 1 | 0.0604905 | −0.0087364 | 0.1382838 | −0.0132228 | (16.2869, −26.3982) | (16.0050, −25.1539) |
| 2 | 0.0608189 | −0.0087599 | 0.1391693 | −0.0134152 | (16.2688, −25.9068) | (16.1430, −25.2712) |
| 4 | 0.0609696 | −0.0087706 | 0.1397466 | −0.0135717 | (16.2611, −25.6435) | (16.2020, −25.3221) |
| 8 | 0.0610324 | −0.0087770 | 0.1400699 | −0.0136773 | (16.2564, −25.5100) | (16.2279, −25.3485) |
| Conditional Richardson, factors 2–8 | 0.0610772 (p 1.26) | −0.0087860 (p 0.77) | 0.1404819 (p 0.84) | −0.0138962 (p 0.57) | (16.2492, −25.3729) | (16.2481, −25.3768) |

![u_x(A) and the vertical force against the mesh factor, and the change on halving Δt](figures/levels.png)

- **u_x(A).** The changes from level to level are 6.0e-4, 3.3e-4, 1.5e-4 and 6.3e-5 m at t = 1 s and
  4.1e-4, 8.9e-4, 5.8e-4 and 3.2e-4 m at the steady state. At the steady state the first change is
  smaller than the second, so factor 0.5 is outside the range of monotone convergence. The orders from
  the triples 1–4 and 2–8 are 1.12 and 1.26 at t = 1 s, and 0.62 and 0.84 at the steady state.
- **Forces.** With refinement |Fr_y| falls and |Ff_y| rises, and the gap between them falls from 2.4 to
  0.16 N/m (steady) between factors 0.5 and 8. Fr carries the floor
  share at the two corner nodes, a contribution that vanishes with the corner cells. The Richardson
  values of the two estimates agree to 0.01% in x and 0.02% in y at the steady state.
- **Time step.** At factor 4, halving Δt from 0.01 to 0.005 s changes u_x(A) at t = 1 s by 1.8e-6 m, and
  from 0.005 to 0.0025 s by 4.5e-7 m (order 1.96). At t = 2 s the changes are 2.4e-7 and 6.2e-8 m.

![u_x(A), u_y(A) and Fr against time for the five mesh factors](figures/histories.png)

The flow ramps up over the first 2 s. u_y(A) and Fr_y undershoot slightly at the end of the ramp. By
t = 4 s u(A) and Fr are within 2.5e-5 (relative) of their final values.

## Outlet check

Asked for on #50 after the comparison with solids4foam, whose outlet has p = 0 with a zero normal
gradient of the velocity. Kratos's QSVMS fluid has no such outlet, because its natural outlet condition
is zero traction with the symmetric viscous stress, which differs by μ(∇u)ᵀn. The run
`f4_dt0.01_bdf2_outlet_uy0` (`blob_case.py --factor 4 --outlet uy0`) therefore fixes u_y = 0 at the
outlet as well as p = 0, and is otherwise the packaged factor-4 run. Full tables are in
`diagnostics/summary.md`.

| Factor 4 | Traction-free outlet | u_y = 0 outlet | Change |
|---|---|---|---|
| u_x(A), t = 1 s (m) | 0.0609696 | 0.0609357 | −0.056% |
| u_x(A), steady (m) | 0.1397466 | 0.1395692 | −0.13% |
| u_y(A), steady (m) | −0.0135717 | −0.0137610 | +1.39% in magnitude |
| Fr, steady (N/m) | (16.2611, −25.6435) | (16.2494, −25.9799) | (−0.07%, +1.31% in magnitude) |
| Ff, steady (N/m) | (16.2020, −25.3221) | (16.1903, −25.6544) | (−0.07%, +1.31% in magnitude) |

- Every step converged (4.08 coupling iterations per step on average, at most 12), with the same
  plane-strain, load and steady-state checks as the other runs.
- With the fluid alone (rigid half cylinder, steady state), the u_y = 0 outlet changes the velocity by
  at most 3e-8 m/s and raises the pressure upstream by a constant, 0.15 Pa at factor 0.5, 0.28 Pa at
  factor 1 and 0.33 to 0.34 Pa from factor 2 to 16. Ff_y changes by minus that times the 1 m base of
  the half cylinder, and F_x by less than 2e-6 N/m. The coupled change of F_y at factor 4 is within about
  2% of the fluid-alone one.
- Since the shift hardly depends on the mesh from factor 2 on, the Richardson F_y from factors 2 to 8
  with this outlet would be about −25.70 N/m, against −25.37 N/m with the traction-free outlet.

## Order diagnostics

To find the cause of the low space order, the solid and the fluid were run alone on the same mesh
family, with the same elements, law and fluid settings (`scripts/blob_diag.py`, tables in
`diagnostics/summary.md`).

- **Solid alone.** Static, total Lagrangian, a dead load on the arc applied in 10 load steps, factors
  0.5 to 32, in three cases. The clamped base under a uniform shear (10, 0) Pa, like the drag. The clamped
  base under a pressure 10 sin²θ Pa, θ measured about the centre from the floor, which vanishes at the
  corners. A roller base (u_y = 0, with u_x = 0 at its centre) under the same pressure, whose mirror image
  in the floor is a whole disc under a smooth load, so it has no corner.
- **Fluid alone.** The rigid half cylinder with the inflow at g = 1, to the steady state with BDF2 and
  Δt = 10 s, factors 0.5 to 16. With `dynamic_tau = 0` the steady state does not depend on Δt, and at
  factor 1 Δt = 1 s gives the same values to 3e-14. Point B = (1.5, 0.2) m is a fluid node at every level.
- **Theory.** Near a clamped–free right-angled corner in plane strain the displacement goes as r^λ, with
  λ = 0.6191 at ν = 0.4545 (Williams 1952), so a point displacement is expected to converge at about
  2λ = 1.24 under uniform refinement.

Observed orders, each from a value and the two coarser ones, coarse to fine:

| Case | Quantity | Factors (0.5, 1, 2) to (8, 16, 32) or (4, 8, 16) |
|---|---|---|
| Solid, roller base, pressure | u_y(A) | 1.61, 1.87, 1.96, 1.99, 2.00 |
| Solid, clamped base, pressure | u_y(A) | 1.48, 1.59, 1.55, 1.45, 1.35 |
| Solid, clamped base, shear | u_x(A) | 0.83, 0.89, 0.89, 0.84, 0.71 |
| Solid, clamped base, shear | u_y(A) | 0.65, 0.67, 0.69, 0.67, 0.59 |
| Fluid | u_x(B), u_y(B) | 1.57, 1.74, 1.87, 1.94 and 2.23, 2.07, 2.06, 2.04 |
| Fluid | p(A) | 2.26, 1.49, 1.06, 1.09 |
| Fluid | Ff_x, Ff_y | 1.18, 1.21, 1.15, 1.09 and 2.31, 1.55, 1.10, 1.12 |
| Fluid | Fr_y | 0.43, 0.90, 0.98, 0.99 |

- Without a corner singularity the solid is second order, so the elements, the law and the load
  transfer are not the cause.
- With the clamped base the order falls, towards 2λ = 1.24 when the load vanishes at the corners and to
  about 0.85, and 0.71 on the finest triple, under the shear, which does not. That is below the
  linear-elastic estimate. The coupled u_x(A) has order 0.84 on factors 2 to 8, as under the shear.
- In the fluid the velocity is second order, but the pressure and the interface forces are about first
  order. A likely cause is that on bilinear elements the residual in the QSVMS stabilisation lacks the
  viscous term, which matters at ν = 1. This was not tested further. Fr_y and Ff_y approach the same
  value from opposite sides (Richardson −24.247 N/m for both from factors 4 to 16).

So the order of about 1 comes from the clamped corners of the solid and from the pressure in the fluid,
not from the coupling.

## Runs

| Run | Factor | Δt (s) | Steps | Last t (s) | Coupling iterations, mean / max | Fluid and mesh solver | Threads | Wall time (h) |
|---|---|---|---|---|---|---|---|---|
| `f0.5_dt0.01_bdf2` | 0.5 | 0.01 | 1001 | 10.01 | 2.59 / 11 | AMGCL | 2 | 0.01 |
| `f1_dt0.01_bdf2` | 1 | 0.01 | 1001 | 10.01 | 2.98 / 10 | AMGCL | 2 | 0.05 |
| `f2_dt0.01_bdf2` | 2 | 0.01 | 1001 | 10.01 | 3.44 / 11 | AMGCL | 2 | 0.28 |
| `f4_dt0.01_bdf2` | 4 | 0.01 | 1001 | 10.01 | 4.12 / 12 | AMGCL | 2 | 2.40 |
| `f8_dt0.01_bdf2` | 8 | 0.01 | 1001 | 10.01 | 4.77 / 12 | sparse LU | 4 | 23.49 |
| `f4_dt0.02_bdf2_t2` | 4 | 0.02 | 100 | 2 | 7.15 / 12 | AMGCL | 2 | 0.57 |
| `f4_dt0.005_bdf2_t2` | 4 | 0.005 | 401 | 2.005 | 4.54 / 9 | AMGCL | 2 | 0.97 |
| `f4_dt0.0025_bdf2_t2` | 4 | 0.0025 | 801 | 2.0025 | 3.45 / 8 | AMGCL | 2 | 1.15 |
| `f4_dt0.01_bdf2_outlet_uy0` | 4 | 0.01 | 1001 | 10.01 | 4.08 / 12 | AMGCL | 2 | 1.99 |
| `_crashed/f8_dt0.01_bdf2_amgcl` | 8 | 0.01 | 0 | – | stalled in the first step | AMGCL | 4 | – |

The runs ran on 29 and 30 November 2026, mostly at the same time (12 or more threads on the 10 cores),
so their wall times overstate the cost. The outlet run ran on 7 December next to the fluid-alone outlet
runs (2 threads), and the 35 diagnostic runs in `diagnostics/` on 7 December (two 2-thread chains). No run reported a fluid, solid or coupling non-convergence, and only the
stalled factor-8 attempts reported AMGCL warnings. Smoke tests and short trials are not included; their
notes stay on the workstation and are available on request.

## Files

| Path | Contents |
|---|---|
| `scripts/blob_case.py` | Writes an input set (for example `blob_case.py runs/f2_dt0.01_bdf2 --factor 2`) and records its options and mesh sizes in `case.json` |
| `scripts/MainKratos_blob.py` | Runs a case with the ramped inlet and the BDF1 first step, checks the interface numbering, and writes `history.csv` and `run_info.json` |
| `scripts/blob_qoi.py` | `results/summary.md` and `results/values.csv` |
| `scripts/plot_blob.py` | The figures (needs matplotlib) |
| `scripts/blob_diag.py` | The solid-alone and fluid-alone runs of the order diagnostics (needs `blob_case.py` and `MainKratos_blob.py` beside it) |
| `scripts/diag_summary.py` | `diagnostics/summary.md` |
| `runs/<name>/` | `history.csv`, `case.json`, the `ProjectParameters*.json`, materials files and `force_faces.json` that ran, `inputs.sha256` (including the meshes and `MainKratos_blob.py`), `run_info.json`, `log.txt.gz` |
| `diagnostics/runs/`, `diagnostics/runs_outlet/`, `diagnostics/checks/` | The diagnostic runs: `case.json`, the `ProjectParameters*.json` and materials files, `history.csv`, `result.json`, `inputs.sha256` (including the meshes), `log.txt.gz` |
| `diagnostics/summary.md` | The order tables, the outlet tables and the Δt check of the fluid steady state |
| `runs/_crashed/` | The stalled AMGCL run at factor 8 (inputs without meshes, log, no steps) |
| `checks/` | The linear-solver checks at factors 4 and 8 (inputs without meshes, histories, logs) |
| `attempts/fsiapplication/` | The FSIApplication versions of the two scripts and the log of their failed start |
| `results/` | `summary.md`, `values.csv` |
| `figures/` | `levels.png`, `histories.png` |
| `SHA256SUMS` | Checksums of every file in this folder |

## Reproducing

From this folder, with Kratos 10.3.0 and its CoSimulation and ConstitutiveLaws applications installed:

```bash
python scripts/blob_case.py myruns/f2_dt0.01_bdf2 --factor 2
cd myruns/f2_dt0.01_bdf2 && OMP_NUM_THREADS=2 python ../../scripts/MainKratos_blob.py
```

The other levels take `--factor 0.5`, `1`, `4` or `8`, and factor 8 also `--fluid-solver lu`. The Δt runs
take `--factor 4 --dt 0.02 --end-time 2` (and 0.005, 0.0025). The remaining options are the defaults,
and on the workstation the files listed in each run's `inputs.sha256` come out with the same
checksums (see Checks).

The outlet run takes `--factor 4 --outlet uy0`. A diagnostic run, for example:

```bash
python scripts/blob_diag.py solid myruns/solid_clamped_shear_f4 --factor 4 --base clamped --load shear
python scripts/blob_diag.py fluid myruns/fluid_f4 --factor 4
```

The solid cases also take `--base roller` and `--load pressure`, and the fluid case `--outlet uy0`.
Each case.json records the options.

The tables and figures:

```bash
python scripts/blob_qoi.py --runs runs --out results/summary.md --csv results/values.csv
python scripts/plot_blob.py --runs runs --out figures
python scripts/diag_summary.py --diag diagnostics --runs runs --out diagnostics/summary.md
```

## Limitations

- **Space order.** The observed order of u_x(A) is about 1 (0.6 to 1.3), not the 2 expected of Q1
  elements, and it differs between the triples. The sequence is therefore not shown to be asymptotic and
  the Richardson values are conditional. The order diagnostics trace it to the clamped corners of the
  solid and to the first-order pressure of the fluid, so a finer mesh family would not by itself recover
  order 2.
- **Outlet.** The packaged runs use Kratos's traction-free outlet, which is not solids4foam's zero
  normal gradient. The outlet check quantifies the difference at factor 4 only.
- **Force estimates.** Fr and Ff differ by 0.6% in y at factor 8 (steady), so the force is a spread
  rather than a value at that level.
- **End time.** The CoSimulation loop runs while `time < end_time`, and floating-point drift adds one
  step past the end time (10.01 s, 2.005 s, 2.0025 s). The tables use the step nearest to the given time.
- **Linear solver at factor 8.** Factor 8 uses direct solves for the fluid and the mesh and the other
  levels AMGCL. At factor 4 the two give the same first step to 1.4e-16 m in u_x(A).
- **Fields.** The VTK fields (written every 1 s) and the meshes are not included. The meshes are
  regenerated by `blob_case.py` and the fields are available on request.
- **Blindness.** At the set-up stage on 29 November, before any run, two text searches printed result
  lines that were meant to stay unread. They were the literature value quoted in the solids4foam
  tutorial's README, (0.1297, −0.0117) m, and the steady u_x(A) of `appendixReferenceValues.tex`,
  0.139948 m (level 4) and 0.14024 m (extrapolated). After that only set-up text was read, with
  searches that print no content. The definition, the meshes and the solver settings come from the
  paper, the tutorial's set-up and Kratos's defaults, and the only change after a run started was the
  direct solver at factor 8, forced by the stalls above. The order diagnostics were run on 7 December
  before any further results were seen. Later that day the solids4foam values were posted on #50 with a
  comparison, and the outlet check was made after that, at that request. Neither changed a packaged run.
