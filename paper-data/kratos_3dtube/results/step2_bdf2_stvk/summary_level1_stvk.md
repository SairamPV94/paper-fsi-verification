# Kratos 3dTube QoIs (definitions of the solids4foam driver)

| run | level factor | scheme | dt (s) | to t (ms) | fluid tets (hex equiv.) | wall hexes | coupling solves mean/max | steps over tol | max residual (m) | wall (min) | threads |
|---|---|---|---|---|---|---|---|---|---|---|---|
| f1_dt2.5e-5_bdf2_amg_stvk | 1 | bdf2 | 2.5e-05 | 20 | 96000 (16000) | 6400 | 4.59/15 | 0 | 1.0e-09 | 334.6 | 2 |
| f1_dt2.5e-5_bdf2_amg | 1 | bdf2 | 2.5e-05 | 20 | 96000 (16000) | 6400 | 4.62/14 | 0 | 1.0e-09 | 155.9 | 6 |

| quantity | f1_dt2.5e-5_bdf2_amg_stvk | f1_dt2.5e-5_bdf2_amg | Lozovskiy et al. (2019), Euler 1e-4 | Eken (2016), Euler 1e-4 | Tuković et al. (2018), backward 2.5e-5 | solids4foam Euler L1, dt 1e-4 (after the fixes; only u_r,max re-checked) | solids4foam Euler L1, dt 1e-4 (before the fixes, Section 6) | solids4foam Euler L2, dt 1e-4 (before the fixes) | solids4foam Backward L1, dt 2.5e-5 (corrected meshes) | solids4foam Backward L2, dt 1.25e-5 (corrected meshes) | solids4foam Backward L3, dt 6.25e-6 (corrected meshes) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| u_r,max(A) (mm) | 0.15923 | 0.16035 | 0.1194 | 0.1242 | 0.15694 | 0.12241 | 0.12233 | 0.12107 | 0.15958 | 0.15924 | 0.15831 |
| t(u_r,max) (ms) | 7.087 | 7.1753 | 7 | 6.69 | 7.23 | – | 7.005 | 7.037 | – | – | 7.251 |
| u_z,min(A) (mm) | -0.084028 | -0.081983 | -0.074 | -0.0794 | – | – | -0.07601 | -0.07515 | -0.08817 | -0.08657 | -0.0857 |
| u_r,min(A), t > 14 ms (mm) | -0.10545 | -0.10234 | -0.0755 | -0.0763 | – | – | -0.07756 | -0.07611 | – | – | – |
| t_arr(A) (ms) | 5.8647 | 5.9536 | – | – | – | – | – | – | 5.872 | 5.841 | 5.823 |
| c_wall (m/s) | 5.0143 | 5.1261 | – | – | – | – | – | – | – | – | – |
| c_p (m/s) | 4.6568 | 4.5783 | – | – | – | – | – | – | 4.664 | 4.651 | 4.625 |

Differences of the first run from the references:

| quantity | Lozovskiy et al. (2019), Euler 1e-4 | Eken (2016), Euler 1e-4 | Tuković et al. (2018), backward 2.5e-5 | solids4foam Euler L1 |
|---|---|---|---|---|
| u_r,max(A) | +33.4% | +28.2% | +1.5% | +30.1% |
| t(u_r,max) | +1.2% | +5.9% | -2.0% | +1.2% |
| u_z,min(A) | -13.6% | -5.8% | – | -10.5% |
| u_r,min(A), t > 14 ms | -39.7% | -38.2% | – | -36.0% |
| t_arr(A) | – | – | – | – |
| c_wall | – | – | – | – |
| c_p | – | – | – | – |
