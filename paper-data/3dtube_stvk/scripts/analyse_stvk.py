#!/usr/bin/env python3
"""3-D pressure-pulse tube, St Venant-Kirchhoff wall: the L1-L4 sequence.

Reads the driver rows (results/L<N>stvk_mesh_robin_backward.csv), the averaged
c_p (results/cp_averaged.csv, 0.4 ms window) and, for comparison, the
axisymmetric StVK sequence S1-S4 and the Hookean results of
../3dtube_axisymmetric/results/, and Amir's Kratos StVK L1 of
../kratos_3dtube/results/step2_bdf2_stvk/.

Writes results/qoi_3d_stvk.csv (one row per level) and prints
  * level-to-level changes (b - a)/|a| and the observed orders
    p = ln|d12/d23| / ln 2 for (L1, L2, L3) and (L2, L3, L4), given only for
    monotone triples with decreasing changes (paper Eq. observed_order);
  * Richardson values only where the order is compatible with the formal
    value two (here: 1.5 <= p <= 2.5), as in Section sec:convergence_method;
  * 3-D minus axisymmetric per level, Hookean minus StVK on the finest
    levels, and Kratos StVK L1 minus solids4foam StVK L1.
Only the Python standard library is used.
"""
import csv
import math
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
AXI = HERE.parent / "3dtube_axisymmetric" / "results"
KRATOS = HERE.parent / "kratos_3dtube" / "results" / "step2_bdf2_stvk"

QOIS = [  # key, scale, label
    ("ur_max_A_m", 1e3, "u_r,max (mm)"),
    ("t_ur_max_A_s", 1e3, "t(u_r,max) (ms)"),
    ("uz_min_A_m", 1e3, "u_z,min (mm)"),
    ("t_arrival_A_s", 1e3, "t_arr (ms)"),
    ("c_p_avg", 1.0, "c_p, 0.4 ms average (m/s)"),
    ("wave_speed_pressure_m_s", 1.0, "c_p, unaveraged (m/s)"),
    ("wave_speed_wall_m_s", 1.0, "c_wall (m/s)"),
    ("ur_min_late_A_m", 1e3, "u_r,min, t > 14 ms (mm)"),
]


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def averaged_cp(path, label):
    for r in rows(path):
        if r["label"] == label and float(r["window_s"]) == 4e-4:
            return float(r["c_p_m_s"])
    raise KeyError(label)


def change(a, b):
    return (b - a) / abs(a)


def order(f1, f2, f3):
    """Observed order of a coarse-to-fine triple, or None."""
    d1, d2 = f2 - f1, f3 - f2
    if d1 * d2 <= 0 or abs(d2) >= abs(d1):
        return None
    return math.log(abs(d1 / d2)) / math.log(2.0)


def main():
    s3d, sax = {}, {}
    for level in (1, 2, 3, 4):
        r = rows(HERE / "results" / f"L{level}stvk_mesh_robin_backward.csv")[0]
        r["c_p_avg"] = averaged_cp(HERE / "results" / "cp_averaged.csv",
                                   f"3d_stvk_L{level}stvk")
        s3d[level] = r
    for r in rows(AXI / "qoi_stvk_full.csv"):
        r["c_p_avg"] = averaged_cp(AXI / "cp_averaged.csv", f"axi_S{r['level']}")
        sax[int(r["level"])] = r
    hax = {int(r["level"]): r for r in rows(AXI / "qoi_hooke_full.csv")}
    for level, r in hax.items():
        r["c_p_avg"] = averaged_cp(AXI / "cp_averaged.csv", f"axi_L{level}")

    with open(HERE / "results" / "qoi_3d_stvk.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["level", "fluid_cells", "solid_cells", "delta_t_s", "ranks",
                    "clock_time_s", "mean_fsi_iterations", "maximum_fsi_iterations",
                    "unconverged_steps"] + [k for k, _, _ in QOIS])
        for level, r in s3d.items():
            w.writerow([level, r["fluid_cells"], r["solid_cells"], r["delta_t_s"],
                        r["cores"], r["clock_time_s"], r["mean_fsi_iterations"],
                        r["maximum_fsi_iterations"], r["unconverged_steps"]]
                       + [f"{float(r[k]):.9g}" for k, _, _ in QOIS])

    for name, seq in (("3-D StVK", s3d), ("axisymmetric StVK", sax)):
        print(f"== {name}: values, changes (%), orders (L1-L3, L2-L4)")
        for key, scale, label in QOIS:
            v = [float(seq[level][key]) for level in (1, 2, 3, 4)]
            ch = [100 * change(a, b) for a, b in zip(v, v[1:])]
            p123, p234 = order(*v[:3]), order(*v[1:])
            text = (f"{label:28s}" + " ".join(f"{x * scale:10.6g}" for x in v)
                    + " | " + " ".join(f"{c:+.3f}" for c in ch)
                    + f" | {p123 and round(p123, 2)} {p234 and round(p234, 2)}")
            if p234 is not None and 1.5 <= p234 <= 2.5:
                rich = v[3] + (v[3] - v[2]) / (2 ** p234 - 1)
                text += f" | Richardson {rich * scale:.6g}"
            print(text)

    print("== 3-D minus axisymmetric, StVK, (3-D - axi)/|axi| (%)")
    for key, _, label in QOIS:
        print(f"{label:28s}" + " ".join(
            f"{100 * change(float(sax[level][key]), float(s3d[level][key])):+.3f}"
            for level in (1, 2, 3, 4)))

    print("== Hookean minus StVK on the axisymmetric L4, (H - S)/|S| (%)")
    for key, _, label in QOIS:
        print(f"{label:28s}{100 * change(float(sax[4][key]), float(hax[4][key])):+.2f}")

    k = rows(KRATOS / "cp_averaged.csv")
    k_cp = [float(r["c_p_m_s"]) for r in k
            if r["label"] == "f1_dt2.5e-5_bdf2_amg_stvk" and float(r["window_s"]) == 4e-4][0]
    # Kratos StVK L1 point-A QoIs, from summary_level1_stvk.md (driver definitions)
    kr = {"ur_max_A_m": 0.15923e-3, "t_ur_max_A_s": 7.087e-3, "uz_min_A_m": -0.084028e-3,
          "t_arrival_A_s": 5.8647e-3, "c_p_avg": k_cp, "wave_speed_pressure_m_s": 4.6568,
          "wave_speed_wall_m_s": 5.0143, "ur_min_late_A_m": -0.10545e-3}
    print("== Kratos StVK L1 minus solids4foam StVK L1, (K - s4f)/|s4f| (%)")
    for key, scale, label in QOIS:
        print(f"{label:28s}{kr[key] * scale:10.6g} {float(s3d[1][key]) * scale:10.6g} "
              f"{100 * change(float(s3d[1][key]), kr[key]):+.2f}")


if __name__ == "__main__":
    main()
