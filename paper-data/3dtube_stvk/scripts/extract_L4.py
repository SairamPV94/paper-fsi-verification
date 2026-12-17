#!/usr/bin/env python3
"""Extract the L4 point-A QoIs with the 3dTube verification driver itself.

Run from a directory that holds
  scripts/tube_3d_verification.py and reference/  (copied from the case's
      3dTube/verification/ tree on Sonic: the driver of the L1-L3 runs),
  case/  (the L4 case without its processor directories: logs, system,
      constant/fsiProperties.robin, postProcessing/).
The driver's extract(), coupling_summary(), check_solver_log(),
published_checks() and history_differences() are applied unchanged, so the
QoIs are defined exactly as for L1-L3 (each a one-level driver pass). The run
had one segment, so postProcessing/0 holds every function-object file and no
concatenation is needed. The column order is taken from
L3stvk_mesh_robin_backward.csv (copy it from ../results/). Writes L4stvk_mesh_robin_backward.csv with the
columns of the L1-L3 rows and out/histories/robin_backward_mesh4.csv.
"""
from pathlib import Path
spec = importlib.util.spec_from_file_location("drv", "scripts/tube_3d_verification.py")
drv = importlib.util.module_from_spec(spec); spec.loader.exec_module(drv)
ref = json.load(open("reference/3dTube_verification_references.json"))
case = Path("case")
row = {"study": "mesh", "coupling": "robin", "time_scheme": "backward", "level": 4,
       "refinement": 8, "fluid_cells": drv.cell_count(drv.block_mesh_dict(case, "fluid")),
       "solid_cells": drv.cell_count(drv.block_mesh_dict(case, "solid")),
       "delta_t_s": 3.125e-6, "end_time_s": 0.02, "cores": drv.solver_ranks(case),
       "clock_time_s": drv.clock_time(case)}
row.update(drv.extract(case, ref, 0.02))
row.update(drv.coupling_summary(case, "robin", 0.02))
est = drv.wave_speed_estimates(ref)
for n, v in est.items(): row[f"{n}_wave_speed_m_s"] = v
row["wave_speed_pressure_vs_estimate"] = drv.relative_difference(row["wave_speed_pressure_m_s"], est[ref["wave_speed_reference"]])
for q in ["ur_max_A_m","uz_min_A_m","t_arrival_A_s","wave_speed_pressure_m_s"]:
    row[f"{q}_observed_order"] = math.nan
drv.published_checks([row], ref, "mesh")
drv.history_differences(row, ref, "mesh")
hist = row.pop("_histories")
hdr = next(csv.reader(open("L3stvk_mesh_robin_backward.csv")))
missing = [k for k in hdr if k not in row]; extra = [k for k in row if k not in hdr]
print("missing", missing, "extra", extra)
with open("L4stvk_mesh_robin_backward.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=hdr, extrasaction="ignore"); w.writeheader(); w.writerow(row)
with open("L4stvk_pointA_histories.csv", "w") as f:
    f.write("time_s,ur_A_m,uz_A_m,p_axis_z25mm_Pa\n")
    for (t, r), (_, a), (_, p) in zip(hist["radial_A"], hist["axial_A"], hist["pressure_A"]):
        f.write(f"{t:.9e},{r:.9e},{a:.9e},{p:.6e}\n")
print({k: row[k] for k in ["fluid_cells","solid_cells","cores","clock_time_s","ur_max_A_m_vs_tukovic2018","t_ur_max_A_s_vs_tukovic2018","radial_history_difference_vs_tukovic2018"]})
drv.check_solver_log(case, "L4")
drv.OUTPUT_ROOT = Path("out")
row = drv.extract(case, ref, 0.02)
print(drv.write_histories("robin_backward_mesh4", row["_histories"]))
