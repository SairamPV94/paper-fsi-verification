"""Numbers quoted in sectionRotationalBenchmark.tex from the review of 17 Dec 2026 (PR #25), recomputed from the derived
CSVs only (no run directories needed):
 1. sensitivity of the observed orders to an additive max-norm perturbation d of each run's error (E -> E +- d), for
    d = run-to-run variation of the torque-type quantities found with the earlier solids4foam version (torsion 2.4e-4,
    combined 1.3e-3 of the peak; solids4foam PR #637 README at 96b468e5c) and d = the dt/2 change of the present combined
    M2 run (rotational_timestep.csv), which is an indicator only;
 2. the torsion-member viscous normal stress error against mu_F * w_max * dtheta / b.
Usage: python3 rotational_review_checks.py            (reads ../rotational_*.csv)"""
import csv, math, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
rd = lambda n: list(csv.DictReader(open(os.path.join(D, f"rotational_{n}.csv"))))  # noqa: E731
conv = {(r["family"], r["window"], r["qoi"]): r for r in rd("convergence")}
dthalf = {r["qoi"]: float(r["max_difference_over_peak"]) for r in rd("timestep")}
EARLIER = {"T_n2": 2.4e-4, "C_n2": 1.3e-3}


def bounds(a, b, d):
    lo = math.log2((a - d) / (b + d)) if a > d else -math.inf
    hi = math.log2((a + d) / (b - d)) if b > d else math.inf
    return lo, hi


print("1. M2-M3 order under E -> E +- d (worst case), window 0-2 s")
for fam in ("T_n2", "C_n2"):
    for q in ("alpha_B", "w_wall", "H_f", "H_s", "T_B", "sig_rt", "T_A"):
        r = conv[(fam, "0-2", q)]
        E2, E3 = float(r["Emax_M2"]), float(r["Emax_M3"])
        out = [f"{fam} {q:8s} E3 {E3:.2e} p23 {r['p23_max']}"]
        for name, d in (("earlier", EARLIER[fam]), ("dt/2", dthalf[q] if fam == "C_n2" else None)):
            if d is not None:
                lo, hi = bounds(E2, E3, d)
                out.append(f"{name} d={d:.1e}: E3/d {E3 / d:5.1f}, p23 in [{lo:5.2f}, {hi:5.2f}]")
        print("   " + "; ".join(out))

print("2. torsion sigma_nv: max error / (mu_F w_max dtheta / b), mu_F = 300 Pa s, b = 1 m")
w = float(conv[("T_n2", "0-2", "w_wall")]["peak_ref_M3"])
ns = {(r["member"], r["mesh"]): r for r in rd("normal_stress")}
for m, n in (("M1", 64), ("M2", 128), ("M3", 256)):
    e = float(ns[("torsion", m)]["max_sig_nv_Pa"])
    print(f"   {m}: max error {e:.3g} Pa, ratio {e / (300.0 * w * 2 * math.pi / n):.3f}")
